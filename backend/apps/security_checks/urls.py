"""URL routing for security check endpoints."""

from django.urls import path

from apps.security_checks.views import URLCheckCreateView, URLCheckListView

urlpatterns = [
    path("url-check/", URLCheckCreateView.as_view(), name="security-url-check"),
    path("url-checks/", URLCheckListView.as_view(), name="security-url-check-list"),
]
