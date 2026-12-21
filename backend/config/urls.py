"""
Root URL configuration: the first place Django looks when a request arrives.

Each app keeps its own urls.py; here we only decide the prefix for each one.
https://docs.djangoproject.com/en/5.2/topics/http/urls/
"""

from django.conf import settings
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

urlpatterns = [
    path("admin/", admin.site.urls),
    # Version prefix: a future v2 can change the API without breaking v1 clients.
    path("api/v1/", include("apps.core.urls")),
]

# API documentation only in local development (DEBUG=True).
# A public Swagger page in production would give attackers a map of the API.
if settings.DEBUG:
    urlpatterns += [
        # The raw OpenAPI schema (YAML) that Swagger UI reads
        path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
        # The interactive Swagger UI page
        path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    ]
