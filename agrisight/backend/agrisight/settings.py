"""
Django settings for AgriSight project.
"""

import os
from pathlib import Path
from decouple import config

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = config('SECRET_KEY', default='django-insecure-change-me-in-production')

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = config('DEBUG', default=True, cast=bool)

if not DEBUG and SECRET_KEY == 'django-insecure-change-me-in-production':
    from django.core.exceptions import ImproperlyConfigured
    raise ImproperlyConfigured('Set SECRET_KEY when DEBUG is off.')

ALLOWED_HOSTS = config('ALLOWED_HOSTS', default='localhost,127.0.0.1,0.0.0.0', cast=lambda v: [s.strip() for s in v.split(',')])
# Railway exposes the service's public hostname; accept it automatically.
_RAILWAY_DOMAIN = config('RAILWAY_PUBLIC_DOMAIN', default='')
if _RAILWAY_DOMAIN and _RAILWAY_DOMAIN not in ALLOWED_HOSTS:
    ALLOWED_HOSTS.append(_RAILWAY_DOMAIN)
# Railway's healthcheck calls the container on this internal hostname.
if config('RAILWAY_ENVIRONMENT_NAME', default='') and 'healthcheck.railway.app' not in ALLOWED_HOSTS:
    ALLOWED_HOSTS.append('healthcheck.railway.app')
if 'testserver' not in ALLOWED_HOSTS:
    ALLOWED_HOSTS.append('testserver')

# Demo deployments show a "demo data" banner and seed sample indicators.
DEMO_MODE = config('DEMO_MODE', default=False, cast=bool)

# Application definition
DJANGO_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.gis',  # GeoDjango
]

THIRD_PARTY_APPS = [
    'rest_framework',
    # Registers GeoJSON field mappings for DRF; without it GeoDjango geometry
    # fields serialize as EWKT strings ("SRID=4326;MULTIPOLYGON(...)").
    'rest_framework_gis',
    'corsheaders',
    'django_filters',
    'drf_spectacular',
    'django_celery_beat',
    # WebSocket support
    'channels',
    # Authentication apps
    'django.contrib.sites',
    'allauth',
    'allauth.account',
    'allauth.socialaccount',
    'allauth.socialaccount.providers.google',
    'allauth.socialaccount.providers.facebook',
    'allauth.socialaccount.providers.github',
    'dj_rest_auth',
    'dj_rest_auth.registration',
    'rest_framework_simplejwt',
    'rest_framework_simplejwt.token_blacklist',
    'rest_framework.authtoken',
    'simple_history',
]

LOCAL_APPS = [
    'apps.core',
    'apps.users',
    'apps.organizations',
    'apps.geospatial',
    'apps.analytics',
    'apps.reports_alerts',
    'apps.api_keys_logs',
    'apps.sentinel_hub',
    'apps.satellite_processing',
    'apps.ml_models',
    'apps.authentication',
    'apps.conflict_reports',
]

INSTALLED_APPS = DJANGO_APPS + THIRD_PARTY_APPS + LOCAL_APPS

MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'apps.core.middleware.HealthCheckMiddleware',
    'apps.core.middleware.RequestLoggingMiddleware',
    'apps.core.middleware.ErrorHandlingMiddleware',
    'apps.core.middleware.SecurityHeadersMiddleware',
    'apps.core.middleware.RateLimitMiddleware',
    'apps.core.middleware.APIVersionMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'allauth.account.middleware.AccountMiddleware',
    'simple_history.middleware.HistoryRequestMiddleware',
]

ROOT_URLCONF = 'agrisight.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'agrisight.wsgi.application'

# Database
DATABASES = {
    'default': {
        'ENGINE': 'django.contrib.gis.db.backends.postgis',
        'NAME': config('DB_NAME', default='agrisight'),
        'USER': config('DB_USER', default='agrisight_user'),
        'PASSWORD': config('DB_PASSWORD', default='agrisight_password'),
        'HOST': config('DB_HOST', default='postgres'),
        'PORT': config('DB_PORT', default='5432'),
        # The app is served by an ASGI server (uvicorn, Channels). Under ASGI,
        # sync DB code runs in per-request worker threads, so persistent
        # connections (the old 600 s) were never reused or closed and piled up
        # until Postgres refused new clients ("too many clients already").
        # Django recommends CONN_MAX_AGE=0 with ASGI.
        'CONN_MAX_AGE': config('DB_CONN_MAX_AGE', default=0, cast=int),
        'CONN_HEALTH_CHECKS': True,
    }
}

# Hosted Postgres (Railway, Heroku, ...) provides a single DATABASE_URL.
_DATABASE_URL = config('DATABASE_URL', default='')
if _DATABASE_URL:
    from urllib.parse import urlparse, unquote
    _db = urlparse(_DATABASE_URL)
    DATABASES['default'].update({
        'NAME': _db.path.lstrip('/'),
        'USER': unquote(_db.username or ''),
        'PASSWORD': unquote(_db.password or ''),
        'HOST': _db.hostname or '',
        'PORT': str(_db.port or 5432),
    })

# Custom User Model
AUTH_USER_MODEL = 'users.User'

# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'apps.authentication.validators.PasswordComplexityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]

# Internationalization
LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_TZ = True

# Static files (CSS, JavaScript, Images)
STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'

# Built single-page app (Dockerfile.railway copies `pnpm build` output here).
# When present, WhiteNoise serves its files from the site root and
# agrisight.urls falls back to its index.html for client-side routes, so the
# API and the app share one origin (session cookies + CSRF just work).
SPA_DIST_DIR = Path(config('SPA_DIST_DIR', default=str(BASE_DIR / 'frontend_dist')))
if (SPA_DIST_DIR / 'index.html').exists():
    WHITENOISE_ROOT = SPA_DIST_DIR

# Media files
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

# Default primary key field type
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Django REST Framework
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.SessionAuthentication',
        'rest_framework.authentication.BasicAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 20,
    'DEFAULT_FILTER_BACKENDS': [
        'django_filters.rest_framework.DjangoFilterBackend',
        'rest_framework.filters.SearchFilter',
        'rest_framework.filters.OrderingFilter',
    ],
    'DEFAULT_SCHEMA_CLASS': 'drf_spectacular.openapi.AutoSchema',
}

# CORS settings
CORS_ALLOWED_ORIGINS = [
    "http://localhost:3000",  # React dev server (alternate)
    "http://127.0.0.1:3000",
    "http://localhost:5173",  # Vite default dev server
    "http://127.0.0.1:5173",
    "http://localhost:8000",
    "http://127.0.0.1:8000",
]

CORS_ALLOWED_ORIGINS += config('CORS_ALLOWED_ORIGINS', default='', cast=lambda v: [x.strip() for x in v.split(',') if x.strip()])

CORS_ALLOW_CREDENTIALS = True
CORS_ALLOW_ALL_ORIGINS = config('CORS_ALLOW_ALL_ORIGINS', default=False, cast=bool)

# Make sure these are also set
CORS_ALLOW_HEADERS = [
    'accept',
    'accept-encoding',
    'authorization',
    'content-type',
    'dnt',
    'origin',
    'user-agent',
    'x-csrftoken',
    'x-requested-with',
]
CSRF_TRUSTED_ORIGINS = [
    "http://localhost:3000",
    "http://localhost:8000",
    "http://127.0.0.1:3000",
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:8080",
    "http://127.0.0.1:8080",
    "http://localhost:80",
    "http://127.0.0.1:80",
]
CSRF_TRUSTED_ORIGINS += config('CSRF_TRUSTED_ORIGINS', default='', cast=lambda v: [x.strip() for x in v.split(',') if x.strip()])

# Respect X-Forwarded-Proto when behind a reverse proxy (set USE_X_FORWARDED_PROTO=True)
USE_X_FORWARDED_PROTO = config('USE_X_FORWARDED_PROTO', default=False, cast=bool)
if USE_X_FORWARDED_PROTO:
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')

# Django Sites Framework
SITE_ID = 1
# Public address of the web app; used in e-mail links (verification, password
# reset) and copied into the Site row after migrate (apps.authentication).
FRONTEND_URL = config('FRONTEND_URL', default='http://localhost:5173')
SITE_DOMAIN = config('SITE_DOMAIN', default=FRONTEND_URL.split('://', 1)[-1].rstrip('/'))
SITE_NAME = config('SITE_NAME', default='AgriSight')
ACCOUNT_USER_DISPLAY = 'apps.authentication.adapters.user_display'
_FRONTEND_ORIGIN = FRONTEND_URL.rstrip('/')
if _FRONTEND_ORIGIN.startswith('https://') and _FRONTEND_ORIGIN not in CSRF_TRUSTED_ORIGINS:
    CSRF_TRUSTED_ORIGINS.append(_FRONTEND_ORIGIN)

# Django Allauth Configuration
AUTHENTICATION_BACKENDS = [
    'apps.authentication.login_limits.LoginLimitBackend',  # must stay first
    'django.contrib.auth.backends.ModelBackend',
    'allauth.account.auth_backends.AuthenticationBackend',
]

ACCOUNT_EMAIL_REQUIRED = True
# 'mandatory' needs working SMTP; a demo without e-mail can use 'optional'.
ACCOUNT_EMAIL_VERIFICATION = config('ACCOUNT_EMAIL_VERIFICATION', default='mandatory')
ACCOUNT_AUTHENTICATION_METHOD = 'email'
ACCOUNT_USERNAME_REQUIRED = False
ACCOUNT_USER_MODEL_USERNAME_FIELD = None
ACCOUNT_USER_MODEL_EMAIL_FIELD = 'email'
ACCOUNT_UNIQUE_EMAIL = True
ACCOUNT_CONFIRM_EMAIL_ON_GET = True
ACCOUNT_EMAIL_CONFIRMATION_EXPIRE_DAYS = 3
ACCOUNT_LOGIN_ON_EMAIL_CONFIRMATION = True
ACCOUNT_LOGOUT_ON_GET = True
ACCOUNT_SESSION_REMEMBER = True  # Remember user sessions
ACCOUNT_SIGNUP_PASSWORD_ENTER_TWICE = False
ACCOUNT_LOGIN_ATTEMPTS_LIMIT = 10  # Increase limit
ACCOUNT_LOGIN_ATTEMPTS_TIMEOUT = 300  # 5 minutes

# Social Account Configuration
SOCIALACCOUNT_EMAIL_VERIFICATION = 'none'
SOCIALACCOUNT_AUTO_SIGNUP = True
SOCIALACCOUNT_QUERY_EMAIL = True

# Password reset link expiration (seconds)
PASSWORD_RESET_TIMEOUT = 60 * 60 * 24  # 24 hours

# Custom Adapters
ACCOUNT_ADAPTER = 'apps.authentication.adapters.CustomAccountAdapter'
SOCIALACCOUNT_ADAPTER = 'apps.authentication.adapters.CustomSocialAccountAdapter'

# dj-rest-auth configuration.
# dj-rest-auth >= 3 reads ONLY this REST_AUTH dict; the old top-level settings
# (REST_AUTH_SERIALIZERS, REST_AUTH_REGISTER_SERIALIZERS, REST_USE_JWT,
# REST_AUTH_TOKEN_MODEL, REST_SESSION_LOGIN) were silently ignored, so login
# also minted and returned a DRF auth token ({"key": ...}) despite the
# session-only design, and the generic dj-rest-auth views used default
# serializers.
REST_AUTH = {
    'LOGIN_SERIALIZER': 'apps.authentication.serializers.CustomLoginSerializer',
    'USER_DETAILS_SERIALIZER': 'apps.authentication.serializers.CustomUserDetailsSerializer',
    'REGISTER_SERIALIZER': 'apps.authentication.serializers.CustomRegisterSerializer',
    'PASSWORD_RESET_SERIALIZER': 'apps.authentication.serializers.CustomPasswordResetSerializer',
    'TOKEN_MODEL': None,      # session auth only: no DRF tokens are created
    'USE_JWT': False,
    'SESSION_LOGIN': True,
    'OLD_PASSWORD_FIELD_ENABLED': True,
}

# JWT Configuration
from datetime import timedelta

SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(minutes=15),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=7),
    'ROTATE_REFRESH_TOKENS': True,
    'BLACKLIST_AFTER_ROTATION': True,
    'UPDATE_LAST_LOGIN': True,
    'ALGORITHM': 'HS256',
    'SIGNING_KEY': SECRET_KEY,
    'VERIFYING_KEY': None,
    'AUDIENCE': None,
    'ISSUER': None,
    'JWK_URL': None,
    'LEEWAY': 0,
    'AUTH_HEADER_TYPES': ('Bearer',),
    'AUTH_HEADER_NAME': 'HTTP_AUTHORIZATION',
    'USER_ID_FIELD': 'id',
    'USER_ID_CLAIM': 'user_id',
    'USER_AUTHENTICATION_RULE': 'rest_framework_simplejwt.authentication.default_user_authentication_rule',
    'AUTH_TOKEN_CLASSES': ('rest_framework_simplejwt.tokens.AccessToken',),
    'TOKEN_TYPE_CLAIM': 'token_type',
    'TOKEN_USER_CLASS': 'rest_framework_simplejwt.models.TokenUser',
    'JTI_CLAIM': 'jti',
    'SLIDING_TOKEN_REFRESH_EXP_CLAIM': 'refresh_exp',
    'SLIDING_TOKEN_LIFETIME': timedelta(minutes=15),
    'SLIDING_TOKEN_REFRESH_LIFETIME': timedelta(days=1),
}


# Email Configuration
# Set EMAIL_HOST to use real SMTP; default console backend for development
_EMAIL_HOST = config('EMAIL_HOST', default='')
if _EMAIL_HOST:
    EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
else:
    EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'
DEFAULT_FROM_EMAIL = config('DEFAULT_FROM_EMAIL', default='noreply@agrisight.com')
EMAIL_HOST = _EMAIL_HOST
EMAIL_PORT = config('EMAIL_PORT', default=587, cast=int)
EMAIL_HOST_USER = config('EMAIL_HOST_USER', default='')
EMAIL_HOST_PASSWORD = config('EMAIL_HOST_PASSWORD', default='')
EMAIL_USE_TLS = config('EMAIL_USE_TLS', default=True, cast=bool)

# Celery Configuration
# Hosted Redis usually provides one REDIS_URL; use it unless overridden.
CELERY_BROKER_URL = config('CELERY_BROKER_URL', default=config('REDIS_URL', default='redis://redis:6379/0'))
CELERY_RESULT_BACKEND = config('CELERY_RESULT_BACKEND', default=CELERY_BROKER_URL)
CELERY_ACCEPT_CONTENT = ['json']
CELERY_TASK_SERIALIZER = 'json'
CELERY_RESULT_SERIALIZER = 'json'
CELERY_TIMEZONE = TIME_ZONE

from celery.schedules import crontab
CELERY_BEAT_SCHEDULE = {
    # New Sentinel-2 imagery for every territory; a no-op without Sentinel Hub keys.
    'ingest-sentinel-weekly': {
        'task': 'apps.satellite_processing.tasks.ingest_sentinel_data_periodic',
        'schedule': crontab(hour=1, minute=0, day_of_week='sunday'),
    },
    'precompute-ndvi-baselines-weekly': {
        'task': 'apps.conflict_reports.tasks.precompute_ndvi_baselines',
        'schedule': crontab(hour=2, minute=0, day_of_week='sunday'),
    },
    'precompute-rainfall-baselines-monthly': {
        'task': 'apps.conflict_reports.tasks.precompute_rainfall_baselines',
        # First Sunday of each month at 03:00 — runs after NDVI baselines
        'schedule': crontab(hour=3, minute=0, day_of_week='sunday', day_of_month='1-7'),
    },
}

# Sentinel Hub Configuration
SENTINEL_HUB_CLIENT_ID = config('SENTINEL_HUB_CLIENT_ID', default=None)
SENTINEL_HUB_CLIENT_SECRET = config('SENTINEL_HUB_CLIENT_SECRET', default=None)
SENTINEL_HUB_BASE_URL = config('SENTINEL_HUB_BASE_URL', default='https://sh.dataspace.copernicus.eu/api/v1')
SENTINEL_HUB_OAUTH_URL = config('SENTINEL_HUB_OAUTH_URL', default='https://identity.dataspace.copernicus.eu/auth/realms/CDSE/protocol/openid-connect/token')

# Conflict Reports (Approach A) Configuration
ACLED_API_KEY = config('ACLED_API_KEY', default='')
ACLED_EMAIL = config('ACLED_EMAIL', default='')
CONFLICT_REPORT_FRONTEND_URL = config('CONFLICT_REPORT_FRONTEND_URL', default=FRONTEND_URL)

# HDX (Humanitarian Data Exchange) — health-alert sitrep data
HDX_API_TOKEN = config('HDX_API_TOKEN', default='')
HDX_RESOURCE_ID = config('HDX_RESOURCE_ID', default='')
HDX_BASE_URL = config('HDX_BASE_URL', default='https://data.humdata.org/api/3/action/datastore_search')

# API rate limiting (apps.core.middleware.RateLimitMiddleware) — counters live in the
# shared cache so they are consistent across gunicorn workers and restarts.
API_RATE_LIMIT_REQUESTS = config('API_RATE_LIMIT_REQUESTS', default=1000, cast=int)
API_RATE_LIMIT_WINDOW_SECONDS = config('API_RATE_LIMIT_WINDOW_SECONDS', default=3600, cast=int)

# Failed sign-ins allowed per account and per window (apps/authentication/login_limits.py)
LOGIN_FAILURE_LIMIT = config('LOGIN_FAILURE_LIMIT', default=10, cast=int)
LOGIN_FAILURE_WINDOW_SECONDS = config('LOGIN_FAILURE_WINDOW_SECONDS', default=3600, cast=int)
# Number of reverse proxies in front of Django. Leave 0 unless X-Forwarded-For is
# set by a proxy you control; otherwise clients could spoof their IP.
API_RATE_LIMIT_TRUSTED_PROXIES = config('API_RATE_LIMIT_TRUSTED_PROXIES', default=0, cast=int)

# Cache configuration
CACHES = {
    'default': {
        'BACKEND': 'django_redis.cache.RedisCache',
        'LOCATION': config('REDIS_URL', default='redis://redis:6379/1'),
        'OPTIONS': {
            'CLIENT_CLASS': 'django_redis.client.DefaultClient',
        }
    }
}

# Tests get an in-process cache: rate-limit counters (django-ratelimit and
# RateLimitMiddleware) used to live in the shared Redis and leak between test
# runs, so re-running the suite within an hour failed with spurious 403/429s.
import sys as _sys
if 'test' in _sys.argv[1:2]:
    CACHES = {'default': {'BACKEND': 'django.core.cache.backends.locmem.LocMemCache', 'LOCATION': 'agrisight-tests'}}

# Fails any test that reaches a real service (see the module docstring).
TEST_RUNNER = 'agrisight.test_runner.OfflineTestRunner'

# Logging
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '{levelname} {asctime} {module} {process:d} {thread:d} {message}',
            'style': '{',
        },
    },
    'handlers': {
        'file': {
            'level': 'INFO',
            'class': 'logging.FileHandler',
            'filename': BASE_DIR / 'logs' / 'agrisight.log',
            'formatter': 'verbose',
        },
        'console': {
            'level': 'INFO',
            'class': 'logging.StreamHandler',
            'formatter': 'verbose',
        },
    },
    'root': {
        'handlers': ['console', 'file'],
        'level': 'INFO',
    },
}

# Create logs directory if it doesn't exist
os.makedirs(BASE_DIR / 'logs', exist_ok=True)

# Spectacular settings for API documentation
SPECTACULAR_SETTINGS = {
    'TITLE': 'AgriSight API',
    'DESCRIPTION': 'API for satellite-based agricultural monitoring platform',
    'VERSION': '1.0.0',
    'SERVE_INCLUDE_SCHEMA': False,
}

# File upload settings
FILE_UPLOAD_MAX_MEMORY_SIZE = 100 * 1024 * 1024  # 100MB
DATA_UPLOAD_MAX_MEMORY_SIZE = 100 * 1024 * 1024  # 100MB

# Security settings for production
# In settings.py
SESSION_COOKIE_SAMESITE = 'Lax'  # or 'None' if using HTTPS
SESSION_COOKIE_SECURE = False  # Set to True in production with HTTPS
CSRF_COOKIE_SAMESITE = 'Lax'
CSRF_COOKIE_SECURE = False  # Set to True in production with HTTPS

if not DEBUG:
    SECURE_BROWSER_XSS_FILTER = True
    SECURE_CONTENT_TYPE_NOSNIFF = True
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_SECONDS = 31536000
    # Platform healthchecks call the container over plain HTTP.
    SECURE_REDIRECT_EXEMPT = [r'^health/']
    SECURE_SSL_REDIRECT = config('SECURE_SSL_REDIRECT', default=True, cast=bool)
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True

# ASGI Configuration
ASGI_APPLICATION = 'agrisight.asgi.application'

# Channels Configuration
CHANNEL_LAYERS = {
    'default': {
        'BACKEND': 'channels_redis.core.RedisChannelLayer',
        'CONFIG': {
            "hosts": [config('REDIS_URL', default='redis://redis:6379/1')],
        },
    },
}

# Sentry Error Tracking (Ready for Production)
# import sentry_sdk
# from sentry_sdk.integrations.django import DjangoIntegration
# 
# SENTRY_DSN = config('SENTRY_DSN', default=None)
# if SENTRY_DSN:
#     sentry_sdk.init(
#         dsn=SENTRY_DSN,
#         integrations=[DjangoIntegration()],
#         traces_sample_rate=1.0,
#         send_default_pii=True
#     )
