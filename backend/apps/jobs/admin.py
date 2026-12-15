"""Admin registrations for job postings and batches."""

from django.contrib import admin
from apps.jobs.models import BulkJobBatch, JobPosting, SavedJob


@admin.register(BulkJobBatch)
class BulkJobBatchAdmin(admin.ModelAdmin):
    list_display = ("filename", "uploaded_by", "status", "total_rows", "processed_rows", "failed_rows", "created_at")
    list_filter = ("status",)
    search_fields = ("filename", "uploaded_by__email")
    readonly_fields = ("id", "created_at", "completed_at")


@admin.register(JobPosting)
class JobPostingAdmin(admin.ModelAdmin):
    list_display = ("title", "company_name", "employment_type", "completeness_score", "submitted_by", "created_at")
    list_filter = ("employment_type", "is_remote")
    search_fields = ("title", "company_name", "description")
    readonly_fields = ("id", "created_at")


@admin.register(SavedJob)
class SavedJobAdmin(admin.ModelAdmin):
    list_display = ("user", "job", "created_at")
    readonly_fields = ("id", "created_at")
