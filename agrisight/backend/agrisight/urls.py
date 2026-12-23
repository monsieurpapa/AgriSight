"""
URL configuration for AgriSight project.
"""
from django.contrib import admin
from django.urls import path, include, re_path
from apps.authentication.views import password_reset_confirm_stub
from django.conf import settings
from django.conf.urls.static import static
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView, SpectacularRedocView

urlpatterns = [
    path('admin/', admin.site.urls),
    
    # Core endpoints
    path('api/', include('apps.core.urls')),
    
    # Authentication endpoints
    path('api/auth/', include('apps.authentication.urls')),
    path('api/auth/registration/', include('dj_rest_auth.registration.urls')),
    path('accounts/', include('allauth.urls')),  # For social auth callbacks
    
    # API endpoints
    path('api/v1/users/', include('apps.users.urls')),
    path('api/v1/organizations/', include('apps.organizations.urls')),
    path('api/v1/geospatial/', include('apps.geospatial.urls')),
    path('api/v1/analytics/', include('apps.analytics.urls')),
    path('api/v1/reports-alerts/', include('apps.reports_alerts.urls')),
    path('api/v1/api-keys/', include('apps.api_keys_logs.urls')),
    path('api/v1/satellite-processing/', include('apps.satellite_processing.urls')),
    path('api/v1/ml-models/', include('apps.ml_models.urls')),
    path('api/v1/conflict-reports/', include('apps.conflict_reports.urls')),
    path('api/satellite-processing/', include(('apps.satellite_processing.urls', 'satellite_processing'), namespace='satellite_processing_unversioned')),
    
    # API documentation
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('api/redoc/', SpectacularRedocView.as_view(url_name='schema'), name='redoc'),
    path('auth/password-reset/<uidb64>/<token>/', password_reset_confirm_stub, name='password_reset_confirm'),
]

# Single-origin deployments: Django serves the built React app. WhiteNoise
# (WHITENOISE_ROOT) handles its files (/assets/*, /sw.js, ...); every other
# non-backend path gets index.html so client-side routes like /map or
# /verify-email/<key> work on reload.
if (settings.SPA_DIST_DIR / 'index.html').exists():
    from apps.core.views import spa_index
    # The app's own /admin/... pages, which Django admin would otherwise claim
    # on reload. Exact paths only: /admin/users/ (with a slash) stays Django's.
    urlpatterns.insert(0, re_path(r'^admin/(?:users|api-keys|settings|performance)$', spa_index))
    urlpatterns += [
        re_path(r'^(?!api/|admin/|accounts/|static/|media/|ws/|health/|auth/).*$', spa_index, name='spa'),
    ]

# Serve media files in development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

# Customize admin site
admin.site.site_header = "AgriSight Administration"
admin.site.site_title = "AgriSight Admin"
admin.site.index_title = "Welcome to AgriSight Administration"
