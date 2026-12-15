"""Tests for signed token email verification and resend endpoints."""

import pytest
from django.core import mail, signing
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.accounts.tokens import generate_email_verification_token, verify_email_verification_token


@pytest.mark.django_db
def test_registration_dispatches_email_and_verify_email_succeeds() -> None:
    client = APIClient()
    reg_res = client.post(
        "/api/v1/auth/register/",
        {
            "email": "verify@example.com",
            "full_name": "Verify Me",
            "role": "JOB_SEEKER",
            "password": "ComplexPass!2026",
        },
        format="json",
    )
    assert reg_res.status_code == 201
    assert len(mail.outbox) == 1
    user = User.objects.get(email="verify@example.com")
    assert user.is_email_verified is False

    token = generate_email_verification_token(user)
    verify_res = client.post("/api/v1/auth/verify-email/", {"token": token}, format="json")
    assert verify_res.status_code == 200
    user.refresh_from_db()
    assert user.is_email_verified is True


@pytest.mark.django_db
def test_verify_email_rejects_tampered_and_expired_tokens() -> None:
    user = User.objects.create_user(
        email="tamper@example.com",
        password="ComplexPass!2026",
        full_name="Tamper Test",
    )
    client = APIClient()
    bad_res = client.post("/api/v1/auth/verify-email/", {"token": "tampered.token.value"}, format="json")
    assert bad_res.status_code == 400

    token = generate_email_verification_token(user)
    with pytest.raises(signing.SignatureExpired):
        verify_email_verification_token(token, max_age_seconds=-1)


@pytest.mark.django_db
def test_resend_verification_is_non_enumerating() -> None:
    client = APIClient()
    res = client.post(
        "/api/v1/auth/resend-verification/",
        {"email": "nonexistent@example.com"},
        format="json",
    )
    assert res.status_code == 200
    assert len(mail.outbox) == 0
