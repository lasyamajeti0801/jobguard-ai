"""Tests for login activity audit logging and scoped history endpoint."""

import pytest
from rest_framework.test import APIClient

from apps.accounts.models import LoginActivity, User


@pytest.mark.django_db
def test_failed_and_successful_logins_recorded_and_scoped() -> None:
    user = User.objects.create_user(
        email="history@example.com",
        password="ComplexPass!2026",
        full_name="History User",
    )
    other = User.objects.create_user(
        email="otherhistory@example.com",
        password="ComplexPass!2026",
        full_name="Other History",
    )
    client = APIClient()

    # Failed login
    fail_res = client.post(
        "/api/v1/auth/login/",
        {"email": user.email, "password": "WrongPassword123"},
        format="json",
    )
    assert fail_res.status_code == 401

    # Successful login
    ok_res = client.post(
        "/api/v1/auth/login/",
        {"email": user.email, "password": "ComplexPass!2026"},
        format="json",
    )
    assert ok_res.status_code == 200
    access = ok_res.json()["access"]

    # Other user logs in
    other_login = client.post(
        "/api/v1/auth/login/",
        {"email": other.email, "password": "ComplexPass!2026"},
        format="json",
    )
    assert other_login.status_code == 200

    # User only sees their own 2 entries (1 success + 1 failure)
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
    hist_res = client.get("/api/v1/auth/login-history/")
    assert hist_res.status_code == 200
    rows = hist_res.json()
    assert len(rows) == 2
    assert {r["success"] for r in rows} == {True, False}
    assert all(r["email_attempted"] == user.email for r in rows)
    assert LoginActivity.objects.count() == 3
