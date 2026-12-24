#!/usr/bin/env python
"""Fuzz every API endpoint and report the ones that crash (HTTP 5xx).

Runs in-process against a throwaway test database, never the configured one:
requests are generated from the OpenAPI schema, sent as an administrator, a
field officer and an anonymous visitor, and each one is rolled back. Outbound
network access is blocked, so nothing leaves the machine.

    pip install schemathesis
    cd agrisight/backend && python ../scripts/fuzz_api.py [--examples 25] [--only regions] [--seed 1]

Exits 1 if anything crashed. Prints one block per distinct crash.
"""
import argparse
import collections
import inspect
import os
import re
import sys
import traceback
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent / 'backend'
sys.path.insert(0, str(BACKEND))
sys.argv.insert(1, 'test')  # settings.py switches to its test configuration
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'agrisight.settings')
os.environ['CELERY_BROKER_URL'] = 'memory://'
os.environ['CELERY_RESULT_BACKEND'] = 'cache+memory://'

import django  # noqa: E402

django.setup()
sys.argv.pop(1)

import logging  # noqa: E402

import hypothesis  # noqa: E402
import schemathesis  # noqa: E402
from django.conf import settings  # noqa: E402
from django.contrib.auth import get_user_model  # noqa: E402
from django.core import signals  # noqa: E402
from django.core.cache import cache  # noqa: E402
from django.core.management import call_command  # noqa: E402
from django.db import close_old_connections, connection, transaction  # noqa: E402
from django.test import Client  # noqa: E402
from django.test.utils import get_runner  # noqa: E402
from django.urls import Resolver404, resolve  # noqa: E402
from hypothesis import strategies as st  # noqa: E402
from rest_framework.authentication import SessionAuthentication  # noqa: E402


class CrashLog(logging.Handler):
    """Remember the last traceback logged while a request was handled."""

    last = None

    def emit(self, record):
        if getattr(record, 'traceback', None):  # ErrorHandlingMiddleware
            self.last = record.traceback
        elif record.exc_info and record.exc_info[0]:
            self.last = ''.join(traceback.format_exception(*record.exc_info))


def where(tb):
    """(where it broke and with which exception, the message)."""
    if not tb:
        return '(no traceback logged)', ''
    frames = re.findall(r'File "[^"]*?backend/(apps/[^"]+)", line (\d+), in (\w+)', tb)
    own = [f for f in frames if 'middleware' not in f[0]]
    if not own:
        own = [(f.split('site-packages/')[-1], n, fn)
               for f, n, fn in re.findall(r'File "([^"]+)", line (\d+), in (\w+)', tb)]
    place = '{0}:{1} in {2}'.format(*own[-1]) if own else '(unknown)'
    last_line = next(line for line in reversed(tb.strip().splitlines())
                     if re.match(r'^[\w.]+(:|$)', line) and not line.startswith(('CONTEXT', 'DETAIL', 'HINT', 'LINE')))
    return f'{place}: {last_line.split(":")[0]}', last_line[:200]


def known_ids(client, path):
    """Primary keys that exist, so detail routes are not only fuzzed with 404s."""
    response = client.get(path.split('{')[0])
    if response.status_code != 200 or 'json' not in response.get('Content-Type', ''):
        return []
    data = response.json()
    rows = data.get('results', data) if isinstance(data, dict) else data
    if isinstance(rows, dict):
        rows = rows.get('features', [])
    return [r['id'] for r in rows if isinstance(r, dict) and 'id' in r][:5]


JUNK = st.recursive(
    st.none() | st.booleans() | st.integers() | st.floats(allow_nan=False, allow_infinity=False) | st.text(max_size=20)
    | st.sampled_from(['', '0', '-1', 'abc', '2024-01-01', '2024-13-45', '00000000-0000-0000-0000-000000000000']),
    lambda inner: st.lists(inner, max_size=3) | st.dictionaries(st.text(max_size=8), inner, max_size=3),
    max_leaves=6)


def names_read(path, method, container):
    """Names a view reads by hand (request.data / query_params), which its schema omits."""
    try:
        view = resolve(re.sub(r'{(\w*id|pk)}', '1', path)).func
    except Resolver404:
        try:
            view = resolve(re.sub(r'{[^}]+}', '00000000-0000-0000-0000-000000000000', path)).func
        except Resolver404:
            return []
    cls = getattr(view, 'cls', None) or getattr(view, 'view_class', None)
    handler = getattr(cls, method.lower(), None) if cls else view
    sources = []
    for target in (handler, getattr(cls, 'get_queryset', None)):
        # @api_view keeps the real function in the closure of a generic handler.
        for cell in getattr(target, '__closure__', None) or ():
            if inspect.isfunction(cell.cell_contents):
                target = cell.cell_contents
        try:
            sources.append(inspect.getsource(inspect.unwrap(target)))
        except (TypeError, OSError):
            pass
    names = re.findall(container + r'''(?:\.get\(|\[)\s*['"](\w+)['"]''', '\n'.join(sources))
    return sorted(set(names))


def some_of(names):
    return st.fixed_dictionaries({}, optional={n: JUNK for n in names}) if names else st.none()


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--examples', type=int, default=25, help='requests per endpoint and role')
    parser.add_argument('--only', default='', help='only paths containing this text')
    parser.add_argument('--seed', type=int, default=None, help='replay a run')
    parser.add_argument('--trace', action='store_true', help='print full tracebacks')
    args = parser.parse_args()
    seed = args.seed if args.seed is not None else int.from_bytes(os.urandom(3), 'big')

    from agrisight.wsgi import application  # sets up logging again, so import it first
    # Without this every signed-in write stops at the CSRF check.
    SessionAuthentication.enforce_csrf = lambda self, request: None

    def app(environ, start_response):
        environ['REMOTE_ADDR'] = '127.0.0.1'  # a real server always sets it
        return application(environ, start_response)

    crash_log = CrashLog()
    for name in (None, *logging.root.manager.loggerDict):
        logger = logging.getLogger(name)
        logger.handlers = []
        logger.propagate = True
    logging.getLogger().addHandler(crash_log)

    runner = get_runner(settings)(verbosity=0, interactive=False)
    runner.setup_test_environment()
    databases = runner.setup_databases()
    crashes, sent = collections.OrderedDict(), collections.Counter()
    try:
        os.environ.setdefault('DEMO_PASSWORD', 'fuzz-only-not-a-secret-1')
        with open(os.devnull, 'w') as quiet:
            call_command('seed_demo', stdout=quiet, stderr=quiet)
        users = get_user_model().objects
        roles = {
            'admin': users.filter(user_type='admin').first(),
            'field': users.exclude(user_type='admin').first(),
            'anonymous': None,
        }
        schema = schemathesis.openapi.from_wsgi('/api/schema/', app)
        operations = [r.ok() for r in schema.get_all_operations()]

        for role, user in roles.items():
            client = Client()
            if user:
                client.force_login(user)
            for operation in operations:
                label = f'{operation.method.upper()} {operation.path}'
                if args.only not in operation.path:
                    continue
                ids = known_ids(client, operation.path) if '{' in operation.path else []

                body_names = names_read(operation.path, operation.method, r'request\.data')
                query_names = names_read(operation.path, operation.method, r'(?:query_params|request\.GET)')

                @hypothesis.seed(seed)
                @hypothesis.settings(
                    max_examples=args.examples, database=None, deadline=None,
                    phases=[hypothesis.Phase.generate],
                    suppress_health_check=list(hypothesis.HealthCheck))
                @hypothesis.given(case=operation.as_strategy(), pick=st.none() | st.sampled_from(ids or [None]),
                                  body=some_of(body_names), query=some_of(query_names))
                def attack(case, pick, body, query):
                    if pick is not None:
                        case.path_parameters = {k: pick for k in (case.path_parameters or {})}
                    if body is not None and not operation.body:
                        case.body, case.media_type = body, 'application/json'
                    if query:
                        case.query = {**(case.query or {}), **{k: str(v) for k, v in query.items()}}
                    cache.clear()  # or the rate limiter answers instead of the view
                    crash_log.last = None
                    # Keep the connection (and the transaction to roll back) open
                    # between requests. django.test.Client reconnects these.
                    signals.request_started.disconnect(close_old_connections)
                    signals.request_finished.disconnect(close_old_connections)
                    with transaction.atomic():
                        cookies = {k: v.value for k, v in client.cookies.items()}
                        response = case.call(cookies=cookies, headers={'Host': 'localhost'})
                        transaction.set_rollback(True)
                    sent[response.status_code // 100] += 1
                    if response.status_code >= 500 and response.status_code != 503:
                        place, message = where(crash_log.last)
                        if not message:
                            place = f'{label} {place}'
                        crashes.setdefault(place, (message, label, role, response.status_code, case.as_curl_command()[:600], crash_log.last))

                try:
                    attack()
                except Exception as exc:  # an unhandled exception is a crash too
                    tb = ''.join(traceback.format_exception(exc))
                    place, message = where(tb)
                    crashes.setdefault(place, (message, label, role, 'raised', '', tb))
                    if connection.needs_rollback:
                        connection.rollback()
    finally:
        runner.teardown_databases(databases)
        runner.teardown_test_environment()

    print(f'seed {seed}: {sum(sent.values())} requests, ' + ', '.join(f'{v} x {k}xx' for k, v in sorted(sent.items())))
    for place, (message, label, role, status, curl, tb) in crashes.items():
        print(f'\nCRASH {status} {label} as {role}\n  {place}\n  {message}\n  {curl}')
        if args.trace:
            print(tb)
    print(f'\n{len(crashes)} distinct crash(es)')
    return 1 if crashes else 0


if __name__ == '__main__':
    sys.exit(main())
