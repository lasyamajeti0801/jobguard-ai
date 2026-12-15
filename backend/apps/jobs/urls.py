"""URL routing for job posting endpoints."""

from django.urls import path

from apps.jobs.views import (
    BulkJobAnalyzeView,
    BulkJobBatchDetailView,
    JobAnalyzeView,
    JobDetailView,
    JobListView,
    JobXAIReportView,
    SavedJobListView,
    SavedJobToggleView,
)

urlpatterns = [
    path("analyze/", JobAnalyzeView.as_view(), name="jobs-analyze"),
    path("bulk-analyze/", BulkJobAnalyzeView.as_view(), name="jobs-bulk-analyze"),
    path("bulk-batches/<uuid:batch_id>/", BulkJobBatchDetailView.as_view(), name="jobs-bulk-batch-detail"),
    path("saved/", SavedJobListView.as_view(), name="jobs-saved-list"),
    path("", JobListView.as_view(), name="jobs-list"),
    path("<uuid:job_id>/", JobDetailView.as_view(), name="jobs-detail"),
    path("<uuid:job_id>/report/", JobXAIReportView.as_view(), name="jobs-xai-report"),
    path("<uuid:job_id>/save/", SavedJobToggleView.as_view(), name="jobs-save-toggle"),
]
