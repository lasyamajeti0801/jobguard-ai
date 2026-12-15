"""Tests for bulk job posting analysis via JSON and CSV with fault isolation."""

import io

from django.core.files.uploadedfile import SimpleUploadedFile
import pytest
from rest_framework.test import APIClient

from apps.accounts.models import User, UserRole
from apps.jobs.models import BatchStatus, JobPosting


def _auth(email: str, role: str = UserRole.JOB_SEEKER) -> APIClient:
    user = User.objects.create_user(email=email, password="ComplexPass!2026", full_name=email, role=role)
    client = APIClient()
    tok = client.post("/api/v1/auth/login/", {"email": user.email, "password": "ComplexPass!2026"}, format="json").json()
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {tok['access']}")
    return client


@pytest.mark.django_db
def test_bulk_analyze_105_rows_with_malformed_row_isolation() -> None:
    client = _auth("bulk_json@example.com")
    items = [
        {
            "title": f"Software Engineer #{i}",
            "company_name": "Northstar Labs",
            "description": f"Develop Python services and data pipelines for project {i}.",
        }
        for i in range(100)
    ]
    # Insert 5 malformed rows (missing/too-short description & title)
    for _ in range(5):
        items.append({"title": "X", "description": "short"})

    res = client.post("/api/v1/jobs/bulk-analyze/", {"items": items}, format="json")
    assert res.status_code == 202
    data = res.json()
    assert data["status"] == BatchStatus.COMPLETED
    assert data["total_rows"] == 105
    assert data["processed_rows"] == 100
    assert data["failed_rows"] == 5
    assert JobPosting.objects.filter(batch_id=data["id"]).count() == 100


@pytest.mark.django_db
def test_bulk_csv_upload_and_batch_rbac() -> None:
    owner = _auth("bulk_csv@example.com", UserRole.RECRUITER)
    other = _auth("bulk_other@example.com", UserRole.JOB_SEEKER)

    csv_buf = io.StringIO()
    csv_buf.write("title,company_name,description,employment_type\n")
    csv_buf.write("Data Engineer,Acme Analytics,Build ETL pipelines and warehouse tables.,FULL_TIME\n")
    csv_buf.write("Bad,Acme,short,FULL_TIME\n")
    upload = SimpleUploadedFile("sample_jobs.csv", csv_buf.getvalue().encode("utf-8"), content_type="text/csv")

    res = owner.post("/api/v1/jobs/bulk-analyze/", {"file": upload}, format="multipart")
    assert res.status_code == 202
    batch_id = res.json()["id"]
    assert res.json()["processed_rows"] == 1
    assert res.json()["failed_rows"] == 1

    assert owner.get(f"/api/v1/jobs/bulk-batches/{batch_id}/").status_code == 200
    assert other.get(f"/api/v1/jobs/bulk-batches/{batch_id}/").status_code == 403
