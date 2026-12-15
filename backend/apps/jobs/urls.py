"""URL routing for job posting endpoints."""

from django.urls import path

from apps.jobs.views import (
    JobAnalyzeView,
    JobDetailView,
    JobListView,
    SavedJobListView,
    SavedJobToggleView,
)

urlpatterns = [
    path("analyze/", JobAnalyzeView.as_view(), name="jobs-analyze"),
    path("saved/", SavedJobListView.as_view(), name="jobs-saved-list"),
    path("", JobListView.as_view(), name="jobs-list"),
    path("<uuid:job_id>/", JobDetailView.as_view(), name="jobs-detail"),
    path("<uuid:job_id>/save/", SavedJobToggleView.as_view(), name="jobs-save-toggle"),
]
