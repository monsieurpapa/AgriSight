"""
Promote existing accounts to administrator.

    python manage.py grant_admin someone@example.org [...]
    ADMIN_EMAILS="a@x.org,b@y.org" python manage.py grant_admin

Hosted deployments run this on every start (scripts/start-web.sh), so adding an
address to the ADMIN_EMAILS variable promotes that account on the next deploy.

Only accounts that already exist are changed: the person signs up (or already
has an account) with their own password, and this never creates users or sets
or resets a password. An account without an organisation joins the one the
demo admin belongs to, so it can see the demo data.
"""
import os

from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Promote existing accounts (by email) to administrator."

    def add_arguments(self, parser):
        parser.add_argument("emails", nargs="*", help="Emails to promote (default: $ADMIN_EMAILS)")

    def handle(self, *args, **options):
        from apps.users.models import User

        emails = options["emails"] or [
            e.strip() for e in os.environ.get("ADMIN_EMAILS", "").split(",") if e.strip()
        ]
        if not emails:
            return

        demo_admin = User.objects.filter(
            email__iexact=os.environ.get("DEMO_ADMIN_EMAIL", "admin@agrisight.example")
        ).first()
        default_org = demo_admin.organization if demo_admin else None

        for email in emails:
            user = User.objects.filter(email__iexact=email).first()
            if user is None:
                self.stdout.write(
                    f"grant_admin: no account for {email} yet. Sign up with that address, "
                    "then redeploy (or run this command) to make it an administrator."
                )
                continue
            if user.user_type == "admin" and user.is_staff and user.is_superuser and user.organization_id:
                self.stdout.write(f"grant_admin: {email} is already an administrator.")
                continue
            user.user_type = "admin"
            user.is_staff = True
            user.is_superuser = True
            if user.organization_id is None and default_org is not None:
                user.organization = default_org
            user.save(update_fields=["user_type", "is_staff", "is_superuser", "organization"])
            self.stdout.write(
                f"grant_admin: {email} is now an administrator "
                f"(account created {user.date_joined:%Y-%m-%d})."
            )
