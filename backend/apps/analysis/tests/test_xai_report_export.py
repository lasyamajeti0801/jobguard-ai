"""API tests for downloadable XAI explanation reports in PDF & JSON (Task #089)."""

import pytest
from rest_framework.test import APIClient

from apps.accounts.models import User, UserRole


def _auth_client(email: str, role: str = UserRole.JOB_SEEKER) -> APIClient:
    user = User.objects.create_user(email=email, password="ComplexPass!2026", full_name=email, role=role)
    client = APIClient()
    tokens = client.post(
        "/api/v1/auth/login/",
        {"email": user.email, "password": "ComplexPass!2026"},
        format="json",
    ).json()
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
    return client


@pytest.mark.django_db
def test_xai_report_download_json_and_pdf() -> None:
    owner = _auth_client("report_owner@example.com", UserRole.JOB_SEEKER)
    other = _auth_client("report_other@example.com", UserRole.JOB_SEEKER)

    created = owner.post(
        "/api/v1/jobs/analyze/",
        {
            "title": "Remote Data Entry Clerk",
            "description": "Pay $150 registration fee via wire transfer for Telegram interview.",
            "contact_email": "hr@gmail.com",
            "application_url": "https://bit.ly/apply-now",
        },
        format="json",
    ).json()
    job_id = created["id"]

    # Non-owner forbidden
    assert other.get(f"/api/v1/jobs/{job_id}/report/").status_code == 403

    json_res = owner.get(f"/api/v1/jobs/{job_id}/report/?format=json")
    assert json_res.status_code == 200
    bundle = json_res.json()
    assert bundle["job_id"] == job_id
    assert bundle["risk_score"] > 50.0
    assert len(bundle["highlighted_sentences"]) >= 1
    assert len(bundle["counterfactuals"]) >= 1
    assert "probabilistic" in bundle["disclaimer"].lower()

    pdf_res = owner.get(f"/api/v1/jobs/{job_id}/report/?format=pdf")
    assert pdf_res.status_code == 200
    assert pdf_res["Content-Type"] == "application/pdf"
    assert pdf_res.content.startswith(b"%PDF")
