"""URL configuration for JobGuard AI."""

from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/", include("apps.core.urls")),
    path("api/v1/auth/", include("apps.accounts.urls")),
    path("api/v1/recruiters/", include("apps.recruiters.urls")),
    path("api/v1/security/", include("apps.security_checks.urls")),
    path("api/v1/analysis/", include("apps.analysis.urls")),
    path("api/v1/jobs/", include("apps.jobs.urls")),
    path("api/v1/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/v1/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
]
