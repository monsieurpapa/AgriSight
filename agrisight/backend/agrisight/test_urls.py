"""The single-page app and Django admin share /admin/: check who answers what."""
import importlib
import tempfile
from pathlib import Path

from django.test import SimpleTestCase, override_settings
from django.urls import clear_url_caches, resolve

from agrisight import urls


class SpaAdminRouteTests(SimpleTestCase):
    def setUp(self):
        dist = tempfile.TemporaryDirectory()
        self.addCleanup(dist.cleanup)
        (Path(dist.name) / 'index.html').write_text('<div id="root"></div>')
        with override_settings(SPA_DIST_DIR=Path(dist.name)):
            importlib.reload(urls)
        clear_url_caches()
        self.addCleanup(clear_url_caches)
        self.addCleanup(importlib.reload, urls)

    def test_reloading_the_apps_admin_pages_serves_the_app(self):
        for path in ('/admin/users', '/admin/api-keys', '/admin/settings', '/admin/performance'):
            with self.subTest(path=path):
                self.assertEqual(resolve(path, urls).func.__name__, 'spa_index')

    def test_django_admin_keeps_its_own_paths(self):
        for path in ('/admin/', '/admin/login/', '/admin/users/', '/admin/users/user/'):
            with self.subTest(path=path):
                self.assertNotEqual(resolve(path, urls).func.__name__, 'spa_index')
