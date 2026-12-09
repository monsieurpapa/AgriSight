"""
Recompute Region.area_hectares stored by the old Region.save(), which divided
an area in square degrees by 10,000 (giving values far below 1 ha for whole
territories). Only clearly broken values (< 1 ha) are recomputed.
"""
from django.db import migrations


def recompute(apps, schema_editor):
    Region = apps.get_model('geospatial', 'Region')
    for region in Region.objects.filter(area_hectares__lt=1).exclude(geometry=None):
        geom = region.geometry.transform(6933, clone=True)
        Region.objects.filter(pk=region.pk).update(area_hectares=round(geom.area / 10_000, 1))


class Migration(migrations.Migration):

    dependencies = [
        ('geospatial', '0004_region_deleted_at_historicalregion'),
    ]

    operations = [migrations.RunPython(recompute, migrations.RunPython.noop)]
