"""Tests for password reset request and confirmation endpoints."""

import pytest
from django.core import mail
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.accounts.tokens import generate_password_reset_token


@pytest.mark.django_db
def test_password_reset_flow_and_single_use_invalidation() -> None:
    user = User.objects.create_user(
        email="reset@example.com",
        password="OldComplexPass!2026",
        full_name="Reset User",
    )
    client = APIClient()

    req_res = client.post("/api/v1/auth/password-reset/", {"email": "reset@example.com"}, format="json")
    assert req_res.status_code == 200
    assert len(mail.outbox) == 1

    token = generate_password_reset_token(user)
    confirm_res = client.post(
        "/api/v1/auth/password-reset/confirm/",
        {"token": token, "new_password": "NewComplexPass!2026"},
        format="json",
    )
    assert confirm_res.status_code == 200

    user.refresh_from_db()
    assert user.check_password("NewComplexPass!2026")

    # Reusing the same token must fail because password hash fingerprint changed
    reuse_res = client.post(
        "/api/v1/auth/password-reset/confirm/",
        {"token": token, "new_password": "AnotherComplexPass!2026"},
        format="json",
    )
    assert reuse_res.status_code == 400


@pytest.mark.django_db
def test_password_reset_unknown_email_returns_generic_200() -> None:
    client = APIClient()
    res = client.post("/api/v1/auth/password-reset/", {"email": "ghost@example.com"}, format="json")
    assert res.status_code == 200
    assert len(mail.outbox) == 0
