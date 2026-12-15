"""Tests for completeness scoring rubric and unified Module 2 orchestration."""

import pytest
from rest_framework.test import APIClient

from apps.accounts.models import User


@pytest.mark.django_db
def test_completeness_rubric_separates_complete_vs_sparse_postings() -> None:
    user = User.objects.create_user(email="comp@example.com", password="ComplexPass!2026", full_name="Comp")
    client = APIClient()
    token = client.post(
        "/api/v1/auth/login/", {"email": user.email, "password": "ComplexPass!2026"}, format="json"
    ).json()["access"]
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    full_res = client.post(
        "/api/v1/jobs/analyze/",
        {
            "title": "Senior Platform Engineer",
            "company_name": "Northstar Cloud Inc.",
            "company_profile": "Northstar Cloud builds distributed observability systems for healthcare teams.",
            "description": (
                "Lead backend architecture for Python/Django microservices, mentor junior engineers, "
                "design PostgreSQL migrations, and collaborate across product teams."
            ),
            "requirements": "5+ years Python, Django REST Framework, PostgreSQL, Docker, and CI/CD.",
            "benefits": "Health insurance, 401k match, annual learning stipend.",
            "salary_min": "140000.00",
            "salary_max": "175000.00",
            "employment_type": "FULL_TIME",
            "location": "Denver, CO",
            "contact_email": "careers@northstarcloud.io",
        },
        format="json",
    )
    assert full_res.status_code == 201
    full_data = full_res.json()
    assert full_data["completeness_score"] >= 85.0
    assert full_data["consistency_flags"]["structural_risk_score"] == 0.0

    sparse_res = client.post(
        "/api/v1/jobs/analyze/",
        {
            "title": "EARN $500/DAY!!",
            "description": "Message Telegram @quick_cash_hr and pay $100 registration fee via wire transfer.",
        },
        format="json",
    )
    assert sparse_res.status_code == 201
    sparse_data = sparse_res.json()
    assert sparse_data["completeness_score"] < 40.0
    assert sparse_data["consistency_flags"]["structural_risk_score"] >= 0.45
    assert "TITLE_INCOME_CLAIM" in sparse_data["consistency_flags"]["indicators"]
