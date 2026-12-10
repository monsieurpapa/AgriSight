"""
Comprehensive tests for core middleware and utilities.
"""

from django.test import TestCase, TransactionTestCase, RequestFactory, Client, override_settings
from django.contrib.auth import get_user_model
from django.http import HttpResponse
from django.core.exceptions import ValidationError, PermissionDenied
from django.db import DatabaseError
from unittest.mock import patch, MagicMock
import json

from channels.testing import WebsocketCommunicator
from channels.routing import URLRouter
from channels.auth import AuthMiddlewareStack
from channels.db import database_sync_to_async
from .routing import websocket_urlpatterns

from .middleware import (
    ErrorHandlingMiddleware,
    RequestLoggingMiddleware,
    SecurityHeadersMiddleware,
    RateLimitMiddleware,
    APIVersionMiddleware,
    HealthCheckMiddleware
)

User = get_user_model()


class ErrorHandlingMiddlewareTest(TestCase):
    """Test error handling middleware."""
    
    def setUp(self):
        self.factory = RequestFactory()
        self.middleware = ErrorHandlingMiddleware(get_response=lambda req: HttpResponse())
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
    
    def test_validation_error_handling(self):
        """Test handling of validation errors."""
        request = self.factory.get('/api/test/')
        request.user = self.user
        
        exception = ValidationError('Test validation error')
        
        response = self.middleware.process_exception(request, exception)
        
        self.assertIsNotNone(response)
        self.assertEqual(response.status_code, 400)
        data = json.loads(response.content)
        self.assertEqual(data['error'], 'Validation Error')
    
    def test_database_error_handling(self):
        """Test handling of database errors."""
        request = self.factory.get('/api/test/')
        request.user = self.user
        
        exception = DatabaseError('Test database error')
        
        with self.settings(DEBUG=True):
            response = self.middleware.process_exception(request, exception)
            
            self.assertIsNotNone(response)
            self.assertEqual(response.status_code, 500)
            data = json.loads(response.content)
            self.assertEqual(data['error'], 'Database Error')
    
    def test_permission_error_handling(self):
        """Test handling of permission errors."""
        request = self.factory.get('/api/test/')
        request.user = self.user
        
        exception = PermissionDenied('Test permission error')
        
        response = self.middleware.process_exception(request, exception)
        
        self.assertIsNotNone(response)
        self.assertEqual(response.status_code, 403)
        data = json.loads(response.content)
        self.assertEqual(data['error'], 'Permission Denied')
    
    def test_generic_error_handling(self):
        """Test handling of generic errors."""
        request = self.factory.get('/api/test/')
        request.user = self.user
        
        exception = ValueError('Test generic error')
        
        with self.settings(DEBUG=True):
            response = self.middleware.process_exception(request, exception)
            
            self.assertIsNotNone(response)
            self.assertEqual(response.status_code, 500)
            data = json.loads(response.content)
            self.assertEqual(data['error'], 'Internal Server Error')
    
    def test_non_api_error_handling(self):
        """Test that non-API errors are not handled by middleware."""
        request = self.factory.get('/non-api/test/')
        request.user = self.user
        
        exception = ValueError('Test error')
        
        response = self.middleware.process_exception(request, exception)
        
        self.assertIsNone(response)


class SecurityHeadersMiddlewareTest(TestCase):
    """Test security headers middleware."""
    
    def setUp(self):
        self.factory = RequestFactory()
        self.middleware = SecurityHeadersMiddleware(get_response=lambda req: HttpResponse())
    
    def test_security_headers_added(self):
        """Test that security headers are added to responses."""
        request = self.factory.get('/')
        response = HttpResponse()
        
        processed_response = self.middleware.process_response(request, response)
        
        # Check security headers
        self.assertEqual(processed_response['X-Frame-Options'], 'DENY')
        self.assertEqual(processed_response['X-Content-Type-Options'], 'nosniff')
        self.assertEqual(processed_response['X-XSS-Protection'], '1; mode=block')
        self.assertEqual(processed_response['Referrer-Policy'], 'strict-origin-when-cross-origin')
        
        # Check CSP header exists
        self.assertIn('Content-Security-Policy', processed_response)
    
    def test_https_security_headers(self):
        """Test security headers for HTTPS requests."""
        request = self.factory.get('/', secure=True)
        response = HttpResponse()
        
        processed_response = self.middleware.process_response(request, response)
        
        # Check HSTS header for HTTPS
        self.assertIn('Strict-Transport-Security', processed_response)


@override_settings(
    CACHES={'default': {'BACKEND': 'django.core.cache.backends.locmem.LocMemCache', 'LOCATION': 'ratelimit-tests'}},
    API_RATE_LIMIT_REQUESTS=5,
    API_RATE_LIMIT_WINDOW_SECONDS=3600,
    API_RATE_LIMIT_TRUSTED_PROXIES=0,
)
class RateLimitMiddlewareTest(TestCase):
    """Test rate limiting middleware."""

    def setUp(self):
        from django.core.cache import cache
        cache.clear()
        self.factory = RequestFactory()
        self.middleware = RateLimitMiddleware(get_response=lambda req: HttpResponse())

    def _hit(self, path='/api/v1/geospatial/regions/', **extra):
        return self.middleware.process_request(self.factory.get(path, **extra))

    def test_rate_limit_normal_requests(self):
        """Requests under the limit pass through."""
        self.assertIsNone(self._hit())

    def test_rate_limit_exceeded(self):
        """The request after the configured limit gets a 429 with Retry-After."""
        for _ in range(5):
            self.assertIsNone(self._hit())
        response = self._hit()
        self.assertIsNotNone(response)
        self.assertEqual(response.status_code, 429)
        self.assertIn('Retry-After', response)

    def test_counter_is_shared_across_middleware_instances(self):
        """Regression: counts lived in a per-process dict, so each gunicorn worker had its own budget."""
        other = RateLimitMiddleware(get_response=lambda req: HttpResponse())
        for _ in range(5):
            other.process_request(self.factory.get('/api/v1/organizations/'))
        self.assertEqual(self._hit().status_code, 429)

    def test_auth_bootstrap_endpoints_are_exempt(self):
        """Regression: a 429 on /api/auth/user/ made the SPA log the user out."""
        for _ in range(5):
            self._hit()
        for path in ('/api/auth/user/', '/api/auth/config/', '/api/auth/csrf/'):
            self.assertIsNone(self._hit(path))

    def test_non_api_paths_are_not_limited(self):
        for _ in range(10):
            self.assertIsNone(self._hit('/admin/login/'))

    def test_spoofed_forwarded_for_is_ignored_without_trusted_proxies(self):
        """Regression: rotating X-Forwarded-For used to give every request a fresh budget."""
        for i in range(5):
            self._hit(HTTP_X_FORWARDED_FOR=f'10.0.0.{i}')
        self.assertEqual(self._hit(HTTP_X_FORWARDED_FOR='10.9.9.9').status_code, 429)

    @override_settings(API_RATE_LIMIT_TRUSTED_PROXIES=1)
    def test_forwarded_for_used_behind_trusted_proxy(self):
        """With one trusted proxy, the right-most X-Forwarded-For entry identifies the client."""
        for _ in range(5):
            self._hit(HTTP_X_FORWARDED_FOR='6.6.6.6, 203.0.113.7')
        self.assertEqual(self._hit(HTTP_X_FORWARDED_FOR='1.1.1.1, 203.0.113.7').status_code, 429)
        self.assertIsNone(self._hit(HTTP_X_FORWARDED_FOR='203.0.113.8'))


class HealthCheckMiddlewareTest(TestCase):
    """Test health check middleware."""
    
    def setUp(self):
        self.factory = RequestFactory()
        self.middleware = HealthCheckMiddleware(get_response=lambda req: HttpResponse())
    
    def test_basic_health_check(self):
        """Test basic health check endpoint."""
        request = self.factory.get('/health/')
        
        response = self.middleware.process_request(request)
        
        self.assertIsNotNone(response)
        data = json.loads(response.content)
        self.assertEqual(data['status'], 'healthy')
        self.assertIn('timestamp', data)
    
    @patch('apps.core.middleware.cache')
    @patch('apps.core.middleware.connection')
    @patch('apps.core.middleware.current_app')
    def test_detailed_health_check(self, mock_celery, mock_db, mock_cache):
        """Test detailed health check endpoint."""
        # Mock all services as healthy
        mock_db.ensure_connection.return_value = None
        mock_cache.set.return_value = True
        mock_cache.get.return_value = 'ok'
        mock_celery.control.inspect.return_value.stats.return_value = {'celery@worker1': {'pid': 1}}
        
        request = self.factory.get('/health/detailed/')
        
        response = self.middleware.process_request(request)
        
        self.assertIsNotNone(response)
        data = json.loads(response.content)
        self.assertEqual(data['status'], 'healthy')
        self.assertIn('services', data)
        self.assertEqual(data['services']['database'], 'healthy')
        self.assertEqual(data['services']['redis'], 'healthy')
        self.assertEqual(data['services']['celery'], 'healthy')
    
    @patch('apps.core.middleware.cache')
    @patch('apps.core.middleware.connection')
    @patch('apps.core.middleware.current_app')
    def test_unhealthy_services(self, mock_celery, mock_db, mock_cache):
        """Test health check with unhealthy services."""
        # Mock database as unhealthy
        mock_db.ensure_connection.side_effect = Exception('Database error')
        mock_cache.set.return_value = True
        mock_cache.get.return_value = 'ok'
        mock_celery.control.inspect.return_value.stats.return_value = {'celery@worker1': {'pid': 1}}
        
        request = self.factory.get('/health/detailed/')
        
        response = self.middleware.process_request(request)
        
        self.assertIsNotNone(response)
        data = json.loads(response.content)
        self.assertEqual(data['status'], 'unhealthy')
        self.assertEqual(data['services']['database'], 'unhealthy')


class CeleryHealthRegressionTests(TestCase):
    """
    Regression: inspect().stats() returns None (or {}) when no Celery worker
    replies, and the health checks reported that as 'healthy'. The Alerts >
    System Monitoring tab showed Celery healthy with no worker running.
    Report: docs/qa/qa-report-2026-10-26.md (P1 #10)
    """

    def setUp(self):
        self.client = Client()
        self.admin = User.objects.create_user(
            username='celery-admin', email='celery-admin@example.com', password='x', user_type='admin')

    @patch('apps.core.views.cache')
    @patch('apps.core.views.connection')
    @patch('apps.core.views.current_app')
    def test_no_workers_is_unhealthy(self, mock_celery, mock_connection, mock_cache):
        mock_cache.get.return_value = 'ok'
        for no_reply in (None, {}):
            mock_celery.control.inspect.return_value.stats.return_value = no_reply
            self.client.force_login(self.admin)
            response = self.client.get('/api/health/detailed/')
            self.assertEqual(response.status_code, 503)
            self.assertEqual(response.json()['services']['celery'], 'unhealthy')

    @patch('apps.core.middleware.current_app')
    def test_middleware_no_workers_is_unhealthy(self, mock_celery):
        mock_celery.control.inspect.return_value.stats.return_value = None
        middleware = HealthCheckMiddleware(get_response=lambda req: HttpResponse())
        self.assertEqual(middleware._check_celery(), 'unhealthy')


class HealthCheckViewTest(TestCase):
    """Test health check API views with admin gating."""

    def setUp(self):
        self.client = Client()
        self.admin = User.objects.create_user(
            username='adminuser',
            email='admin@example.com',
            password='testpass123',
            user_type='admin'
        )
        self.user = User.objects.create_user(
            username='regularuser',
            email='user@example.com',
            password='testpass123',
            user_type='humanitarian'
        )

    @patch('apps.core.views.cache')
    @patch('apps.core.views.connection')
    def test_health_check_admin_only(self, mock_connection, mock_cache):
        mock_connection.cursor.return_value.__enter__.return_value.execute.return_value = None
        mock_cache.set.return_value = True
        mock_cache.get.return_value = 'ok'

        self.client.force_login(self.user)
        forbidden = self.client.get('/api/health/')
        self.assertEqual(forbidden.status_code, 403)

        self.client.force_login(self.admin)
        response = self.client.get('/api/health/')
        self.assertEqual(response.status_code, 200)

    @patch('apps.core.views.cache')
    @patch('apps.core.views.connection')
    @patch('apps.core.views.current_app')
    def test_health_check_detailed_admin_only(self, mock_celery, mock_connection, mock_cache):
        mock_connection.cursor.return_value.__enter__.return_value.execute.return_value = None
        mock_cache.set.return_value = True
        mock_cache.get.return_value = 'ok'
        mock_celery.control.inspect.return_value.stats.return_value = {'celery@worker1': {'pid': 1}}

        self.client.force_login(self.user)
        forbidden = self.client.get('/api/health/detailed/')
        self.assertEqual(forbidden.status_code, 403)

        self.client.force_login(self.admin)
        response = self.client.get('/api/health/detailed/')
        self.assertEqual(response.status_code, 200)


class APIVersionMiddlewareTest(TestCase):
    """Test API versioning middleware."""
    
    def setUp(self):
        self.factory = RequestFactory()
        self.middleware = APIVersionMiddleware(get_response=lambda req: HttpResponse())
    
    def test_api_version_from_header(self):
        """Test API version extraction from Accept header."""
        request = self.factory.get('/api/test/')
        request.META['HTTP_ACCEPT'] = 'application/vnd.agrisight.v1+json'
        
        response = self.middleware.process_request(request)
        
        self.assertIsNone(response)  # Middleware doesn't return response
        self.assertEqual(request.api_version, 'v1')
    
    def test_api_version_from_url(self):
        """Test API version extraction from URL."""
        request = self.factory.get('/api/v1/test/')
        
        response = self.middleware.process_request(request)
        
        self.assertIsNone(response)
        self.assertEqual(request.api_version, 'v1')
    
    def test_default_api_version(self):
        """Test default API version."""
        request = self.factory.get('/api/test/')
        
        response = self.middleware.process_request(request)
        
        self.assertIsNone(response)
        self.assertEqual(request.api_version, 'v1')


class RequestLoggingMiddlewareTest(TestCase):
    """Test request logging middleware."""
    
    def setUp(self):
        self.factory = RequestFactory()
        self.middleware = RequestLoggingMiddleware(get_response=lambda req: HttpResponse())
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
    
    @patch('apps.core.middleware.logger')
    def test_request_logging(self, mock_logger):
        """Test that requests are logged."""
        request = self.factory.get('/api/test/')
        request.user = self.user
        
        # Process request
        self.middleware.process_request(request)
        
        # Verify logging was called
        mock_logger.info.assert_called()
        
        # Check that start time was set
        assertHasAttr(request, '_start_time')
    
    @patch('apps.core.middleware.logger')
    def test_response_logging(self, mock_logger):
        """Test that responses are logged."""
        request = self.factory.get('/api/test/')
        request.user = self.user
        request._start_time = 1234567890.0
        
        response = HttpResponse()
        
        # Process response
        processed_response = self.middleware.process_response(request, response)
        
        # Verify logging was called
        mock_logger.info.assert_called()
        
        # Response should be unchanged
        self.assertEqual(processed_response, response)
    
    def test_client_ip_extraction(self):
        """Test client IP extraction."""
        request = self.factory.get('/api/test/')
        request.META['HTTP_X_FORWARDED_FOR'] = '192.168.1.1, 10.0.0.1'
        
        ip = self.middleware._get_client_ip(request)
        self.assertEqual(ip, '192.168.1.1')
        
        # Test without forwarded header
        del request.META['HTTP_X_FORWARDED_FOR']
        request.META['REMOTE_ADDR'] = '127.0.0.1'
        
        ip = self.middleware._get_client_ip(request)
        self.assertEqual(ip, '127.0.0.1')


class MiddlewareIntegrationTest(TestCase):
    """Integration tests for middleware stack."""
    
    def setUp(self):
        self.factory = RequestFactory()
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
    
    def test_middleware_stack_order(self):
        """Test that middleware is applied in correct order."""
        # This test ensures middleware is properly ordered in settings
        from django.conf import settings
        
        expected_order = [
            'corsheaders.middleware.CorsMiddleware',
            'django.middleware.security.SecurityMiddleware',
            'whitenoise.middleware.WhiteNoiseMiddleware',
            'apps.core.middleware.HealthCheckMiddleware',
            'apps.core.middleware.RequestLoggingMiddleware',
            'apps.core.middleware.ErrorHandlingMiddleware',
            'apps.core.middleware.SecurityHeadersMiddleware',
            'apps.core.middleware.RateLimitMiddleware',
            'apps.core.middleware.APIVersionMiddleware',
        ]
        
        # Check that our custom middleware is in the expected positions
        middleware = settings.MIDDLEWARE
        for i, expected_middleware in enumerate(expected_order):
            if i < len(middleware):
                self.assertEqual(middleware[i], expected_middleware)
    
    @patch('apps.core.middleware.logger')
    def test_full_request_cycle(self, mock_logger):
        """Test a full request cycle through all middleware."""
        # Create a simple view that returns a response
        def test_view(request):
            return HttpResponse('OK')
        
        # Apply middleware stack
        from django.test import Client
        client = Client()
        
        # Make a request
        response = client.get('/api/test/')
        
        # The response should have security headers
        self.assertIn('X-Frame-Options', response)
        self.assertIn('X-Content-Type-Options', response)
        
        # Logging should have occurred
        mock_logger.info.assert_called()


# Utility test functions
def assertHasAttr(obj, attr):
    """Assert that an object has an attribute."""
    if not hasattr(obj, attr):
        raise AssertionError(f"Object {obj} does not have attribute {attr}")


class AgriSightConsumerTests(TransactionTestCase):
    """
    Regression: ISSUE-003 — the WebSocket path (nginx /ws/ route + ASGI serving)
    was never activated, so these consumers were unreachable in practice even
    though the routing/consumer code has existed for a while. Found by /qa on
    2026-07-30. Report: .gstack/qa-reports/qa-report-agrisight-2026-07-30.md

    Uses TransactionTestCase (not TestCase) because the async consumer's
    database_sync_to_async calls run in a separate thread — TestCase's
    per-test transaction wrapping shares one connection across threads and
    raises "connection already closed" under async access.
    """

    def _make_session_cookie_header(self, user):
        from django.contrib.auth import SESSION_KEY, BACKEND_SESSION_KEY, HASH_SESSION_KEY
        from django.contrib.sessions.backends.db import SessionStore

        session = SessionStore()
        session[SESSION_KEY] = str(user.pk)
        session[BACKEND_SESSION_KEY] = 'django.contrib.auth.backends.ModelBackend'
        session[HASH_SESSION_KEY] = user.get_session_auth_hash()
        session.save()
        return [(b'cookie', f'sessionid={session.session_key}'.encode())]

    async def test_unauthenticated_connection_is_rejected(self):
        application = AuthMiddlewareStack(URLRouter(websocket_urlpatterns))
        communicator = WebsocketCommunicator(application, '/ws/')
        connected, subprotocol = await communicator.connect()
        self.assertFalse(connected)
        await communicator.disconnect()

    async def test_authenticated_connection_is_accepted(self):
        user = await database_sync_to_async(User.objects.create_user)(
            username='wsuser', email='wsuser@example.com', password='testpass123'
        )
        headers = await database_sync_to_async(self._make_session_cookie_header)(user)

        application = AuthMiddlewareStack(URLRouter(websocket_urlpatterns))
        communicator = WebsocketCommunicator(application, '/ws/', headers=headers)
        connected, subprotocol = await communicator.connect()
        self.assertTrue(connected)
        await communicator.disconnect()

    async def test_ping_receives_pong(self):
        user = await database_sync_to_async(User.objects.create_user)(
            username='wsuser2', email='wsuser2@example.com', password='testpass123'
        )
        headers = await database_sync_to_async(self._make_session_cookie_header)(user)

        application = AuthMiddlewareStack(URLRouter(websocket_urlpatterns))
        communicator = WebsocketCommunicator(application, '/ws/', headers=headers)
        connected, _ = await communicator.connect()
        self.assertTrue(connected)

        await communicator.send_json_to({'type': 'ping'})
        response = await communicator.receive_json_from()
        self.assertEqual(response, {'type': 'pong'})

        await communicator.disconnect()


class GrantAdminCommandTests(TestCase):
    """grant_admin promotes existing accounts only, and never touches passwords."""

    def test_promotes_existing_account_without_changing_password(self):
        from io import StringIO
        from django.core.management import call_command
        User = get_user_model()
        user = User.objects.create_user(username='dieu', email='Person@Example.org',
                                        password='their-own-pass', user_type='researcher')
        old_hash = user.password
        out = StringIO()
        with patch.dict('os.environ', {'ADMIN_EMAILS': ' person@example.org , nobody@example.org'}):
            call_command('grant_admin', stdout=out)
        user.refresh_from_db()
        self.assertEqual(user.user_type, 'admin')
        self.assertTrue(user.is_staff and user.is_superuser)
        self.assertEqual(user.password, old_hash)
        self.assertIn('person@example.org is now an administrator', out.getvalue())
        self.assertIn('no account for nobody@example.org', out.getvalue())
        self.assertFalse(User.objects.filter(email='nobody@example.org').exists())

    def test_no_emails_is_a_no_op(self):
        from io import StringIO
        from django.core.management import call_command
        out = StringIO()
        with patch.dict('os.environ', {'ADMIN_EMAILS': ''}):
            call_command('grant_admin', stdout=out)
        self.assertEqual(out.getvalue(), '')
