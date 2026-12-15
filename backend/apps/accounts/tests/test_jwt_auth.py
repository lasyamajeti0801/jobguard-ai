"""Tests for JWT login, refresh rotation, and logout blacklisting."""

import pytest
from rest_framework.test import APIClient

from apps.accounts.models import User, UserRole


@pytest.mark.django_db
def test_login_refresh_rotation_and_logout_blacklist() -> None:
    User.objects.create_user(
        email="jwtuser@example.com",
        password="ComplexPass!2026",
        full_name="JWT User",
        role=UserRole.JOB_SEEKER,
    )
    client = APIClient()

    # 1. Login
    login_res = client.post(
        "/api/v1/auth/login/",
        {"email": "JWTUSER@example.com", "password": "ComplexPass!2026"},
        format="json",
    )
    assert login_res.status_code == 200
    tokens = login_res.json()
    assert "access" in tokens and "refresh" in tokens
    assert tokens["user"]["email"] == "jwtuser@example.com"

    # 2. Refresh rotates token and blacklists old refresh token
    refresh_res = client.post(
        "/api/v1/auth/token/refresh/",
        {"refresh": tokens["refresh"]},
        format="json",
    )
    assert refresh_res.status_code == 200
    rotated = refresh_res.json()
    assert rotated["refresh"] != tokens["refresh"]

    # Reusing the old refresh token must fail
    reuse_res = client.post(
        "/api/v1/auth/token/refresh/",
        {"refresh": tokens["refresh"]},
        format="json",
    )
    assert reuse_res.status_code == 401

    # 3. Logout blacklists the new refresh token
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {rotated['access']}")
    logout_res = client.post(
        "/api/v1/auth/logout/",
        {"refresh": rotated["refresh"]},
        format="json",
    )
    assert logout_res.status_code == 200

    after_logout_res = client.post(
        "/api/v1/auth/token/refresh/",
        {"refresh": rotated["refresh"]},
        format="json",
    )
    assert after_logout_res.status_code == 401


@pytest.mark.django_db
def test_login_invalid_credentials_returns_401() -> None:
    User.objects.create_user(
        email="badpass@example.com",
        password="ComplexPass!2026",
        full_name="Bad Pass",
    )
    client = APIClient()
    res = client.post(
        "/api/v1/auth/login/",
        {"email": "badpass@example.com", "password": "WrongPassword123"},
        format="json",
    )
    assert res.status_code == 401
