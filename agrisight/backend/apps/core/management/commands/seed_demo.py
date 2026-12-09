"""
Seed a pilot/demo environment for Eastern DRC (North Kivu, Sud-Kivu, Ituri).

    python manage.py seed_demo

Idempotent: safe to run on every deploy (the Railway start script does when
DEMO_SEED=true).

What it creates
- Regions: real OCHA COD-AB admin-2 territories via `load_ocha_boundaries`
  when they can be downloaded; otherwise approximate circles around the real
  territory centres, named "(approx.)" so nobody mistakes them for borders.
- A demo organization with access to every region.
- Demo users (admin + field officer) from DEMO_ADMIN_EMAIL / DEMO_FIELD_EMAIL
  and DEMO_PASSWORD; skipped when DEMO_PASSWORD is unset.
- SIMULATED indicators: 6 months of Sentinel-2-style NDVI/EVI/NDWI/SAVI,
  stress events, conflict events and alerts. Every simulated record says so
  (satellite "Sentinel-2 (simulated)", image_path "demo://...", descriptions
  start with "[Simulated]"), and the web app shows a demo banner when
  DEMO_MODE=true. Real ingestion replaces these once Sentinel Hub
  credentials are configured.
"""
import datetime as dt
import math
import os
import random

from django.contrib.gis.geos import MultiPolygon, Point
from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

DEMO_ORG_NAME = "AgriSight Demo — Eastern DRC"
COUNTRY = "Democratic Republic of Congo"

# Real territory centres (lon, lat) used only when boundaries can't be downloaded.
FALLBACK_TERRITORIES = [
    ("Beni", "North Kivu", 29.47, 0.49), ("Lubero", "North Kivu", 29.24, -0.16),
    ("Rutshuru", "North Kivu", 29.45, -1.18), ("Masisi", "North Kivu", 28.82, -1.40),
    ("Walikale", "North Kivu", 28.05, -1.42), ("Nyiragongo", "North Kivu", 29.25, -1.52),
    ("Kalehe", "Sud-Kivu", 28.92, -2.10), ("Kabare", "Sud-Kivu", 28.80, -2.45),
    ("Walungu", "Sud-Kivu", 28.65, -2.63), ("Uvira", "Sud-Kivu", 29.14, -3.40),
    ("Fizi", "Sud-Kivu", 28.95, -4.30), ("Mwenga", "Sud-Kivu", 28.43, -3.03),
    ("Djugu", "Ituri", 30.45, 1.95), ("Irumu", "Ituri", 29.85, 1.45),
    ("Mambasa", "Ituri", 29.05, 1.35), ("Mahagi", "Ituri", 30.98, 2.30),
]

# Territories with heavy displacement in recent years: the simulation gives
# them a late-season NDVI decline so the demo shows stress detection.
STRESSED = {"Rutshuru", "Masisi", "Djugu", "Kalehe", "Beni", "Fizi"}

BOUNDARY_URLS = [u for u in [os.environ.get("DEMO_BOUNDARIES_URL")] if u]


class Command(BaseCommand):
    help = "Seed demo regions, users and clearly-labelled simulated indicators (idempotent)."

    def add_arguments(self, parser):
        parser.add_argument("--skip-boundaries", action="store_true",
                            help="Don't try to download OCHA boundaries; use approximate shapes.")

    def handle(self, *args, **opts):
        from apps.geospatial.models import Region

        approx = Region.all_objects.filter(name__endswith="(approx.)")
        if not Region.objects.exists():
            self._load_regions(skip_download=opts["skip_boundaries"])
        elif approx.exists() and not opts["skip_boundaries"]:
            # An earlier run couldn't download real boundaries. Try again and,
            # if it works, replace the placeholder shapes and their simulated
            # data (deleted with the regions) by the real territories.
            self._try_download_boundaries()
            if Region.all_objects.exclude(name__endswith="(approx.)").exists():
                from apps.reports_alerts.models import Alert
                approx.hard_delete()
                Alert.objects.filter(regions__isnull=True, message__startswith="[Simulated]").delete()
                self.stdout.write("Replaced approximate shapes with OCHA territory boundaries.")
        regions = list(Region.objects.all().order_by("province", "name"))
        self._fill_areas(regions)

        with transaction.atomic():
            org = self._organization(regions)
            self._users(org)
            created = sum(self._simulate_region(org, r) for r in regions)
        self.stdout.write(self.style.SUCCESS(
            f"Demo ready: {len(regions)} regions, simulated indicators added for {created} regions."))

    # --- regions -----------------------------------------------------------
    def _try_download_boundaries(self):
        from apps.geospatial.models import Region
        attempts = [[]] + [["--url", u] for u in BOUNDARY_URLS]
        for extra in attempts:
            try:
                call_command("load_ocha_boundaries", *extra, stdout=self.stdout, stderr=self.stderr)
            except Exception as exc:  # network / format problems
                self.stderr.write(f"Boundary download failed: {exc}")
            if Region.objects.exclude(name__endswith="(approx.)").exists():
                self.stdout.write("Loaded OCHA COD-AB territory boundaries.")
                return True
        return False

    def _load_regions(self, skip_download):
        from apps.geospatial.models import Region
        if not skip_download and self._try_download_boundaries():
            return
        self.stdout.write("Using approximate territory shapes (boundaries not downloaded).")
        for name, province, lon, lat in FALLBACK_TERRITORIES:
            circle = Point(lon, lat, srid=4326).buffer(0.22, quadsegs=12)
            Region.objects.update_or_create(
                name=f"{name} (approx.)", province=province, country=COUNTRY,
                defaults={"geometry": MultiPolygon(circle, srid=4326), "code": ""},
            )

    def _fill_areas(self, regions):
        for r in regions:
            if not r.area_hectares or r.area_hectares < 1:
                # EPSG:6933 is an equal-area projection (m²).
                r.area_hectares = round(r.geometry.transform(6933, clone=True).area / 10_000, 1)
                r.save(update_fields=["area_hectares"])

    # --- org & users -------------------------------------------------------
    def _organization(self, regions):
        from apps.geospatial.models import RegionAccess
        from apps.organizations.models import Organization
        org, _ = Organization.objects.get_or_create(name=DEMO_ORG_NAME, defaults={
            "organization_type": "humanitarian",
            "contact_email": os.environ.get("DEMO_ADMIN_EMAIL", "demo@agrisight.example"),
        })
        for r in regions:
            RegionAccess.objects.get_or_create(organization=org, region=r, defaults={"access_level": "full"})
        return org

    def _users(self, org):
        from allauth.account.models import EmailAddress
        from apps.users.models import User
        password = os.environ.get("DEMO_PASSWORD")
        if not password:
            self.stdout.write("DEMO_PASSWORD not set: skipping demo users.")
            return
        specs = [
            (os.environ.get("DEMO_ADMIN_EMAIL", "admin@agrisight.example"), "admin", True, "Demo", "Admin"),
            (os.environ.get("DEMO_FIELD_EMAIL", "field@agrisight.example"), "humanitarian", False, "Field", "Officer"),
        ]
        for email, user_type, staff, first, last in specs:
            user = User.objects.filter(email__iexact=email).first()
            if not user:
                user = User(username=email.split("@")[0][:140], email=email, user_type=user_type,
                            is_staff=staff, is_superuser=staff, first_name=first, last_name=last)
            user.organization = org
            user.set_password(password)  # keeps demo credentials in sync with the env
            user.save()
            EmailAddress.objects.update_or_create(user=user, email=email,
                                                  defaults={"verified": True, "primary": True})

    # --- simulated indicators ---------------------------------------------
    def _simulate_region(self, org, region):
        from apps.analytics.models import AgriculturalStressEvent, ConflictEvent
        from apps.geospatial.models import SatelliteImage, VegetationIndex
        from apps.reports_alerts.models import Alert

        if SatelliteImage.objects.filter(region=region, image_path__startswith="demo://").exists():
            return 0
        base_name = region.name.replace(" (approx.)", "")
        rng = random.Random(base_name)  # deterministic per region
        stressed = base_name in STRESSED
        today = timezone.now()
        baseline = rng.uniform(0.58, 0.74)

        latest_ndvi = None
        for step in range(18):  # every 10 days, ~6 months
            days_ago = 175 - step * 10
            when = today - dt.timedelta(days=days_ago)
            seasonal = 0.06 * math.sin((when.timetuple().tm_yday / 365.0) * 2 * math.pi)
            decline = 0.0
            if stressed and days_ago < 50:
                decline = (50 - days_ago) / 50 * rng.uniform(0.16, 0.24)
            ndvi = max(0.12, min(0.88, baseline + seasonal - decline + rng.uniform(-0.02, 0.02)))
            latest_ndvi = ndvi
            image = SatelliteImage.objects.create(
                region=region, acquisition_date=when, satellite_name="Sentinel-2 (simulated)",
                cloud_cover_percentage=round(rng.uniform(4, 35), 1), resolution_meters=10,
                bands_available=["B02", "B03", "B04", "B08", "B11"],
                image_path=f"demo://{region.pk}/{when:%Y%m%d}", is_processed=True,
                processing_notes="[Simulated] Demo data — not derived from real imagery.",
            )
            for index_type, value in (
                ("NDVI", ndvi), ("EVI", ndvi * 0.72), ("SAVI", ndvi * 0.81), ("NDWI", ndvi * 0.45 - 0.05),
            ):
                VegetationIndex.objects.create(
                    satellite_image=image, index_type=index_type, mean_value=round(value, 4),
                    min_value=round(value - 0.22, 4), max_value=round(value + 0.15, 4),
                    std_deviation=round(rng.uniform(0.05, 0.11), 4), raster_path=f"demo://{index_type.lower()}",
                )

        if stressed:
            severity = 5 if latest_ndvi < 0.42 else 4 if latest_ndvi < 0.5 else 3
            event = AgriculturalStressEvent.objects.create(
                region=region, detection_date=(today - dt.timedelta(days=rng.randint(2, 12))).date(),
                stress_type=rng.choice(["water", "conflict", "disease"]), severity=severity,
                affected_area_hectares=round((region.area_hectares or 10000) * rng.uniform(0.03, 0.12), 1),
                description=f"[Simulated] NDVI fell to {latest_ndvi:.2f} in {base_name} over the last 6 weeks.",
                geometry=region.geometry,
            )
            centre = region.geometry.centroid
            conflict = ConflictEvent.objects.create(
                region=region, event_date=(today - dt.timedelta(days=rng.randint(5, 30))).date(),
                event_type=rng.choice(["Violence against civilians", "Battles", "Displacement"]),
                description=f"[Simulated] Reported insecurity affecting farm access near {base_name}.",
                source="Simulated (demo)", intensity=rng.randint(2, 5),
                location=Point(centre.x, centre.y, srid=4326), affected_radius_km=rng.choice([10, 15, 25]),
            )
            alert = Alert.objects.create(
                organization=org, alert_type="stress", severity="critical" if severity >= 4 else "warning",
                title=f"Crop stress detected in {base_name}",
                message=f"[Simulated] Vegetation index dropped to {latest_ndvi:.2f}; "
                        f"possible drivers include insecurity limiting field access.",
                related_stress_event=event, related_conflict_event=conflict,
            )
            alert.regions.add(region)
        return 1
