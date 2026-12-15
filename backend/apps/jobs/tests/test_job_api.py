"""API tests for manual job posting submission, listing, RBAC, and bookmarks."""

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
def test_manual_job_submission_returns_201_and_disclaimer() -> None:
    client = _auth_client("submitter@example.com")
    res = client.post(
        "/api/v1/jobs/analyze/",
        {
            "title": "Python Backend Developer",
            "company_name": "Northstar Labs",
            "description": "Design scalable Django REST services and PostgreSQL schemas.",
            "requirements": "3+ years Python and SQL",
            "salary_min": "100000.00",
            "salary_max": "130000.00",
            "employment_type": "FULL_TIME",
            "location": "Seattle, WA",
        },
        format="json",
    )
    assert res.status_code == 201
    data = res.json()
    assert data["title"] == "Python Backend Developer"
    assert data["completeness_score"] >= 70.0
    assert "structural_risk_score" in data["consistency_flags"]
    assert "probabilistic" in data["disclaimer"].lower()


@pytest.mark.django_db
def test_job_rbac_isolation_and_analyst_visibility() -> None:
    c1 = _auth_client("seeker_a@example.com", UserRole.JOB_SEEKER)
    c2 = _auth_client("seeker_b@example.com", UserRole.JOB_SEEKER)
    analyst = _auth_client("analyst_a@example.com", UserRole.FRAUD_ANALYST)

    created = c1.post(
        "/api/v1/jobs/analyze/",
        {"title": "QA Engineer", "description": "Write automated Playwright and Pytest suites."},
        format="json",
    ).json()
    job_id = created["id"]

    # Another seeker cannot view seeker A's posting
    assert c2.get(f"/api/v1/jobs/{job_id}/").status_code == 403
    assert len(c2.get("/api/v1/jobs/").json()) == 0

    # Fraud analyst can view and search all postings
    assert analyst.get(f"/api/v1/jobs/{job_id}/").status_code == 200
    assert len(analyst.get("/api/v1/jobs/?q=Playwright").json()) == 1


@pytest.mark.django_db
def test_job_seeker_bookmark_lifecycle() -> None:
    seeker = _auth_client("bookmarker@example.com", UserRole.JOB_SEEKER)
    recruiter = _auth_client("recruiter_bm@example.com", UserRole.RECRUITER)

    job_id = seeker.post(
        "/api/v1/jobs/analyze/",
        {"title": "ML Engineer", "description": "Train NLP models for fraud detection."},
        format="json",
    ).json()["id"]

    assert seeker.post(f"/api/v1/jobs/{job_id}/save/", {"notes": "Check domain"}, format="json").status_code == 201
    assert len(seeker.get("/api/v1/jobs/saved/").json()) == 1
    assert recruiter.get("/api/v1/jobs/saved/").status_code == 403
    assert seeker.delete(f"/api/v1/jobs/{job_id}/save/").status_code == 200
    assert len(seeker.get("/api/v1/jobs/saved/").json()) == 0
