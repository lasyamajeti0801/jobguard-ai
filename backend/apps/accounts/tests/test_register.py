"""API tests for public user registration endpoint."""

import pytest
from rest_framework.test import APIClient

from apps.accounts.models import User, UserRole


@pytest.mark.django_db
def test_register_job_seeker_succeeds_and_omits_password() -> None:
    client = APIClient()
    response = client.post(
        "/api/v1/auth/register/",
        {
            "email": "Seeker1@Example.com",
            "full_name": "Jordan Lee",
            "role": UserRole.JOB_SEEKER,
            "password": "ComplexPass!2026",
        },
        format="json",
    )
    assert response.status_code == 201
    data = response.json()
    assert data["user"]["email"] == "seeker1@example.com"
    assert data["user"]["role"] == UserRole.JOB_SEEKER
    assert "password" not in data["user"]
    assert User.objects.filter(email="seeker1@example.com").exists()


@pytest.mark.django_db
def test_register_rejects_admin_escalation() -> None:
    client = APIClient()
    response = client.post(
        "/api/v1/auth/register/",
        {
            "email": "escalate@example.com",
            "full_name": "Sneaky User",
            "role": UserRole.ADMIN,
            "password": "ComplexPass!2026",
        },
        format="json",
    )
    assert response.status_code == 400
    assert "role" in response.json()


@pytest.mark.django_db
def test_register_rejects_weak_password() -> None:
    client = APIClient()
    response = client.post(
        "/api/v1/auth/register/",
        {
            "email": "weak@example.com",
            "full_name": "Weak Pass",
            "role": UserRole.RECRUITER,
            "password": "password",
        },
        format="json",
    )
    assert response.status_code == 400
    assert "password" in response.json()


@pytest.mark.django_db
def test_register_rejects_duplicate_email() -> None:
    User.objects.create_user(
        email="taken@example.com",
        password="ComplexPass!2026",
        full_name="Existing User",
    )
    client = APIClient()
    response = client.post(
        "/api/v1/auth/register/",
        {
            "email": "TAKEN@example.com",
            "full_name": "Duplicate",
            "role": UserRole.JOB_SEEKER,
            "password": "ComplexPass!2026",
        },
        format="json",
    )
    assert response.status_code == 400
    assert "email" in response.json()
