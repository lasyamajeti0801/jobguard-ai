"""API tests for recruiter verification request submission, analyst review, and notifications."""

import pytest
from rest_framework.test import APIClient

from apps.accounts.models import User, UserRole
from apps.recruiters.models import VerificationStatus


def _auth_client(email: str, role: str) -> APIClient:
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
def test_verification_request_and_analyst_review_workflow() -> None:
    recruiter = _auth_client("verify_me@northstar.io", UserRole.RECRUITER)
    seeker = _auth_client("seeker_vr@example.com", UserRole.JOB_SEEKER)
    analyst = _auth_client("analyst_vr@example.com", UserRole.FRAUD_ANALYST)

    recruiter.patch(
        "/api/v1/recruiters/me/",
        {"company_name": "Northstar Corp", "company_official_domain": "northstar.io"},
        format="json",
    )

    assert seeker.post(
        "/api/v1/recruiters/verification-requests/",
        {"document_path": "docs/biz_reg.pdf"},
        format="json",
    ).status_code == 403

    created = recruiter.post(
        "/api/v1/recruiters/verification-requests/",
        {"document_path": "uploads/northstar_incorporation.pdf", "notes": "Certificate of incorporation"},
        format="json",
    )
    assert created.status_code == 201
    req_id = created.json()["id"]

    # Recruiter cannot self-approve
    assert recruiter.post(
        f"/api/v1/recruiters/verification-requests/{req_id}/review/",
        {"decision": "APPROVE"},
        format="json",
    ).status_code == 403

    # Fraud Analyst approves
    reviewed = analyst.post(
        f"/api/v1/recruiters/verification-requests/{req_id}/review/",
        {"decision": "APPROVE", "review_comment": "Corporate registration verified."},
        format="json",
    )
    assert reviewed.status_code == 200
    assert reviewed.json()["status"] == VerificationStatus.VERIFIED

    me = recruiter.get("/api/v1/recruiters/me/").json()
    assert me["verification_status"] == VerificationStatus.VERIFIED
    assert me["company"]["is_verified"] is True

    notes = recruiter.get("/api/v1/recruiters/notifications/").json()
    assert len(notes) == 1
    assert notes[0]["status_snapshot"] == VerificationStatus.VERIFIED
