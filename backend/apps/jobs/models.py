"""Database models for job postings, bulk batches, and saved jobs."""

from __future__ import annotations

import uuid

from django.conf import settings
from django.db import models
from django.utils import timezone


class EmploymentType(models.TextChoices):
    """Supported employment classifications."""

    FULL_TIME = "FULL_TIME", "Full-time"
    PART_TIME = "PART_TIME", "Part-time"
    CONTRACT = "CONTRACT", "Contract"
    INTERNSHIP = "INTERNSHIP", "Internship"
    TEMPORARY = "TEMPORARY", "Temporary"
    FREELANCE = "FREELANCE", "Freelance"
    UNKNOWN = "UNKNOWN", "Unknown / Unspecified"


class BatchStatus(models.TextChoices):
    """Lifecycle status for bulk job analysis batches."""

    QUEUED = "QUEUED", "Queued"
    PROCESSING = "PROCESSING", "Processing"
    COMPLETED = "COMPLETED", "Completed"
    FAILED = "FAILED", "Failed"


class BulkJobBatch(models.Model):
    """Tracks asynchronous bulk CSV/JSON job posting analysis uploads."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="bulk_job_batches",
    )
    filename = models.CharField(max_length=255)
    total_rows = models.PositiveIntegerField(default=0)
    processed_rows = models.PositiveIntegerField(default=0)
    failed_rows = models.PositiveIntegerField(default=0)
    status = models.CharField(
        max_length=20,
        choices=BatchStatus.choices,
        default=BatchStatus.QUEUED,
        db_index=True,
    )
    error_summary = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(default=timezone.now, editable=False, db_index=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "jobs_bulk_batch"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"BulkBatch({self.filename}, {self.status})"


class JobPosting(models.Model):
    """Represents a submitted job advertisement analyzed for fraud signals."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    submitted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="job_postings",
    )
    batch = models.ForeignKey(
        BulkJobBatch,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="postings",
    )
    title = models.CharField(max_length=255, db_index=True)
    company_name = models.CharField(max_length=200, blank=True, default="")
    company_profile = models.TextField(blank=True, default="")
    description = models.TextField()
    requirements = models.TextField(blank=True, default="")
    benefits = models.TextField(blank=True, default="")
    salary_min = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    salary_max = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    salary_currency = models.CharField(max_length=10, default="USD")
    employment_type = models.CharField(
        max_length=20,
        choices=EmploymentType.choices,
        default=EmploymentType.UNKNOWN,
    )
    location = models.CharField(max_length=200, blank=True, default="")
    is_remote = models.BooleanField(default=False)
    contact_email = models.CharField(max_length=255, blank=True, default="")
    contact_phone = models.CharField(max_length=50, blank=True, default="")
    application_url = models.CharField(max_length=1000, blank=True, default="")
    completeness_score = models.FloatField(default=0.0)
    consistency_flags = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(default=timezone.now, editable=False, db_index=True)

    class Meta:
        db_table = "jobs_posting"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["submitted_by", "-created_at"], name="idx_job_submitter_created"),
        ]

    def __str__(self) -> str:
        return f"{self.title} ({self.company_name or 'Unknown Company'})"


class SavedJob(models.Model):
    """Bookmark and personal notes created by a user for a job posting."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="saved_jobs",
    )
    job = models.ForeignKey(
        JobPosting,
        on_delete=models.CASCADE,
        related_name="saved_by_users",
    )
    notes = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        db_table = "jobs_saved"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["user", "job"], name="uq_saved_job_user_job"),
        ]

    def __str__(self) -> str:
        return f"SavedJob({self.user_id}, {self.job_id})"
