"""Test runner that keeps the suite off the network.

A test that reaches a real service passes or fails (and waits) with that
service. Anything but a local connection raises at once here, naming the host.
"""
import os
import socket
from unittest import mock

from django.test.runner import DiscoverRunner

LOCAL_HOSTS = {'localhost', '127.0.0.1', '::1', '0.0.0.0', '', None}


class NetworkBlocked(OSError):
    """Raised when a test tries to leave the machine: mock the call instead."""


def _allowed_hosts():
    """Local hosts, plus the database and Redis hosts used by the test settings."""
    from urllib.parse import urlparse

    from django.conf import settings

    hosts = set(LOCAL_HOSTS)
    hosts.update(db.get('HOST') for db in settings.DATABASES.values())
    for layer in settings.CHANNEL_LAYERS.values():
        for url in layer.get('CONFIG', {}).get('hosts', []):
            hosts.add(urlparse(url).hostname if isinstance(url, str) else url[0])
    return hosts


class OfflineTestRunner(DiscoverRunner):
    def setup_test_environment(self, **kwargs):
        super().setup_test_environment(**kwargs)
        allowed = _allowed_hosts()
        real_getaddrinfo = socket.getaddrinfo

        def getaddrinfo(host, *args, **kw):
            name = host.decode() if isinstance(host, bytes) else host
            if name not in allowed:
                raise NetworkBlocked(f'Test tried to reach {name}. Mock the call.')
            return real_getaddrinfo(host, *args, **kw)

        no_proxies = {k: v for k, v in os.environ.items() if not k.lower().endswith('_proxy')}
        self._patches = [
            mock.patch.object(socket, 'getaddrinfo', getaddrinfo),
            # A proxy would make every external call look like a local one.
            mock.patch.dict(os.environ, no_proxies, clear=True),
        ]
        for patch in self._patches:
            patch.start()

    def teardown_test_environment(self, **kwargs):
        for patch in reversed(self._patches):
            patch.stop()
        super().teardown_test_environment(**kwargs)
