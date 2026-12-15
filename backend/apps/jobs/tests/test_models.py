"""Unit tests for JobPosting, BulkJobBatch, and SavedJob models."""

from decimal import Decimal

import pytest
from django.db import IntegrityError

from apps.accounts.models import User
from apps.jobs.models import BatchStatus, BulkJobBatch, EmploymentType, JobPosting, SavedJob


@pytest.mark.django_db
def test_create_job_posting_and_bulk_batch() -> None:
    user = User.objects.create_user(email="poster@example.com", password="ComplexPass!2026", full_name="Poster")
    batch = BulkJobBatch.objects.create(uploaded_by=user, filename="jobs.csv", total_rows=10)
    assert batch.status == BatchStatus.QUEUED

    job = JobPosting.objects.create(
        submitted_by=user,
        batch=batch,
        title="Backend Engineer",
        company_name="Acme Corp",
        description="Build Django REST APIs and PostgreSQL data models.",
        salary_min=Decimal("90000.00"),
        salary_max=Decimal("120000.00"),
        employment_type=EmploymentType.FULL_TIME,
        location="Austin, TX",
    )
    assert job.completeness_score == 0.0
    assert job.consistency_flags == {}
    assert batch.postings.count() == 1


@pytest.mark.django_db
def test_saved_job_unique_constraint() -> None:
    user = User.objects.create_user(email="saver@example.com", password="ComplexPass!2026", full_name="Saver")
    job = JobPosting.objects.create(
        submitted_by=user,
        title="Data Analyst",
        description="Analyze metrics and SQL pipelines.",
    )
    SavedJob.objects.create(user=user, job=job, notes="Looks promising")
    with pytest.raises(IntegrityError):
        SavedJob.objects.create(user=user, job=job, notes="Duplicate bookmark")
