from django.apps import AppConfig
from django.db.models.signals import post_migrate


def sync_site(sender, **kwargs):
    """
    Keep the django.contrib.sites row in line with settings.SITE_DOMAIN /
    SITE_NAME. Without this the Site stays "example.com", which allauth puts
    in every e-mail subject and body ("[example.com] Please Confirm...").
    """
    from django.conf import settings
    from django.contrib.sites.models import Site

    domain = getattr(settings, 'SITE_DOMAIN', None)
    name = getattr(settings, 'SITE_NAME', None)
    if not domain:
        return
    Site.objects.update_or_create(
        id=getattr(settings, 'SITE_ID', 1),
        defaults={'domain': domain, 'name': name or domain},
    )


class AuthenticationConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.authentication'
    verbose_name = 'Authentication'

    def ready(self):
        from django.contrib.auth.signals import user_logged_in, user_login_failed

        from . import login_limits

        user_login_failed.connect(login_limits.count_failed_login, dispatch_uid='authentication.count_failed_login')
        user_logged_in.connect(login_limits.clear_failures, dispatch_uid='authentication.clear_failures')
        post_migrate.connect(sync_site, dispatch_uid='authentication.sync_site')
