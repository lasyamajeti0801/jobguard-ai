"""Unit and API tests for duplicate recruiter and sockpuppet cluster detection."""

import pytest
from rest_framework.test import APIClient

from apps.accounts.models import User, UserRole
from apps.recruiters.models import Company, RecruiterProfile
from apps.recruiters.services.duplicate_detector import detect_duplicate_recruiters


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
def test_duplicate_recruiter_clustering_and_analyst_endpoint() -> None:
    u1 = User.objects.create_user(email="sock1@gmail.com", password="ComplexPass!2026", full_name="S1", role=UserRole.RECRUITER)
    u2 = User.objects.create_user(email="sock2@yahoo.com", password="ComplexPass!2026", full_name="S2", role=UserRole.RECRUITER)
    u3 = User.objects.create_user(email="legit@acme.io", password="ComplexPass!2026", full_name="Legit", role=UserRole.RECRUITER)

    shared_bio = "Global remote staffing agency hiring immediate data entry operators worldwide."
    c1 = Company.objects.create(name="Apex One", bio=shared_bio)
    c2 = Company.objects.create(name="Apex Two", bio=shared_bio)
    c3 = Company.objects.create(name="Acme IO", bio="Enterprise software engineering company building distributed cloud databases.")

    p1 = RecruiterProfile.objects.create(user=u1, company=c1, phone_number="+1 (415) 555-0199")
    p2 = RecruiterProfile.objects.create(user=u2, company=c2, phone_number="14155550199")
    p3 = RecruiterProfile.objects.create(user=u3, company=c3, phone_number="+1-212-555-0100")

    res_dup = detect_duplicate_recruiters(p2)
    assert res_dup["is_duplicate"] is True
    assert "SHARED_PHONE_NUMBER" in res_dup["reasons"]
    assert "NEAR_DUPLICATE_COMPANY_BIO" in res_dup["reasons"]

    p1.refresh_from_db()
    p2.refresh_from_db()
    assert p1.duplicate_cluster_id is not None
    assert p1.duplicate_cluster_id == p2.duplicate_cluster_id

    res_clean = detect_duplicate_recruiters(p3)
    assert res_clean["is_duplicate"] is False

    recruiter_client = _auth_client("rec_block@example.com", UserRole.RECRUITER)
    assert recruiter_client.get("/api/v1/recruiters/duplicates/").status_code == 403

    analyst = _auth_client("analyst_dup@example.com", UserRole.FRAUD_ANALYST)
    clusters_res = analyst.get("/api/v1/recruiters/duplicates/")
    assert clusters_res.status_code == 200
    assert clusters_res.json()["cluster_count"] == 1
    assert len(clusters_res.json()["clusters"][0]["profiles"]) == 2
