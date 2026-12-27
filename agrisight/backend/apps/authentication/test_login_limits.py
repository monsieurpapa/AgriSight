"""Failed sign-ins are limited per account, wherever a password is checked."""
import base64
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import Client, TestCase, override_settings
from redis.exceptions import ConnectionError as RedisConnectionError
from rest_framework.test import APIClient

User = get_user_model()
PASSWORD = 'Correct-Horse-1'


@override_settings(LOGIN_FAILURE_LIMIT=3, ACCOUNT_EMAIL_VERIFICATION='optional')
class LoginLimitTests(TestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        self.user = User.objects.create_user(
            username='amani', email='amani@example.org', password=PASSWORD, is_staff=True)
        self.other = User.objects.create_user(
            username='neema', email='neema@example.org', password=PASSWORD)

    def login(self, email='amani@example.org', password=PASSWORD, **extra):
        return APIClient().post('/api/auth/login/', {'email': email, 'password': password}, format='json', **extra)

    def basic(self, password=PASSWORD):
        token = base64.b64encode(f'amani:{password}'.encode()).decode()
        return APIClient().get('/api/v1/geospatial/regions/', HTTP_AUTHORIZATION=f'Basic {token}')

    def fail(self, times=3, **kwargs):
        for _ in range(times):
            self.assertEqual(self.login(password='wrong', **kwargs).status_code, 400)

    def test_locks_after_the_limit_even_with_the_right_password(self):
        self.fail()
        response = self.login()
        self.assertEqual(response.status_code, 429)
        self.assertEqual(
            response.json()['detail'],
            'Too many failed sign-in attempts for this account. Try again in 60 minutes, or reset your password.')
        self.assertTrue(3500 < int(response['Retry-After']) <= 3600)

    def test_counts_over_addresses_and_spellings(self):
        for number, email in enumerate(('amani@example.org', 'AMANI@example.org', ' amani@example.org ')):
            self.login(email=email, password='wrong', REMOTE_ADDR=f'10.0.0.{number}')
        self.assertEqual(self.login(REMOTE_ADDR='10.0.0.99').status_code, 429)

    def test_colleagues_on_the_same_address_are_not_affected(self):
        self.fail()
        self.assertEqual(self.login(email='neema@example.org').status_code, 200)

    def test_open_sessions_are_not_affected(self):
        client = APIClient()
        client.post('/api/auth/login/', {'email': 'amani@example.org', 'password': PASSWORD}, format='json')
        self.fail()
        self.assertEqual(client.get('/api/auth/user/').status_code, 200)

    def test_signing_in_clears_the_count(self):
        self.fail(times=2)
        self.assertEqual(self.login().status_code, 200)
        self.fail(times=2)
        self.assertEqual(self.login().status_code, 200)

    def test_a_new_password_unlocks_the_account(self):
        self.fail()
        self.user.set_password('Another-Horse-2')
        self.user.save()
        self.assertEqual(self.login(password='Another-Horse-2').status_code, 200)

    def test_the_lock_ends_with_the_window(self):
        with override_settings(LOGIN_FAILURE_WINDOW_SECONDS=100), patch('time.time', return_value=1_000_000):
            self.fail()
        with patch('time.time', return_value=1_000_101):
            self.assertEqual(self.login().status_code, 200)

    def test_unknown_accounts_answer_the_same(self):
        self.fail(email='nobody@example.org')
        self.assertEqual(self.login(email='nobody@example.org').status_code, 429)

    def test_basic_authentication_shares_the_limit(self):
        self.assertEqual(self.basic().status_code, 200)
        for _ in range(3):
            self.assertIn(self.basic('wrong').status_code, (401, 403))
        self.assertIn(self.basic().status_code, (401, 403))
        self.assertEqual(self.login().status_code, 429)

    def test_correct_basic_requests_are_never_counted(self):
        for _ in range(6):
            self.assertEqual(self.basic().status_code, 200)

    # The admin page needs collected static files, which tests do not have.
    @override_settings(STORAGES={
        'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
        'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'}})
    def test_django_admin_shares_the_limit(self):
        def sign_in():
            response = Client().post('/admin/login/', {'username': 'amani', 'password': PASSWORD})
            return '_auth_user_id' in response.wsgi_request.session
        self.assertTrue(sign_in())
        self.fail()
        self.assertFalse(sign_in())

    def test_allauth_page_shares_the_limit(self):
        def sign_in():
            response = Client().post('/accounts/login/', {'login': 'amani@example.org', 'password': PASSWORD})
            return '_auth_user_id' in response.wsgi_request.session
        self.assertTrue(sign_in())
        self.fail()
        self.assertFalse(sign_in())

    def test_cache_outage_does_not_block_sign_in(self):
        with patch('apps.authentication.login_limits.cache') as broken:
            for method in ('get', 'add', 'incr', 'delete_many'):
                getattr(broken, method).side_effect = RedisConnectionError
            self.fail(times=4)
            self.assertEqual(self.login().status_code, 200)
