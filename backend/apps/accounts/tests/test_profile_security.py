"""Tests for user profile management, preference updates, and password change."""

import pytest
from rest_framework.test import APIClient

from apps.accounts.models import User, UserRole, UserSession


@pytest.mark.django_db
def test_profile_get_and_patch_blocks_role_self_modification() -> None:
    user = User.objects.create_user(
        email="profile@example.com",
        password="ComplexPass!2026",
        full_name="Original Name",
        role=UserRole.JOB_SEEKER,
    )
    client = APIClient()
    login_data = client.post(
        "/api/v1/auth/login/",
        {"email": user.email, "password": "ComplexPass!2026"},
        format="json",
    ).json()
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {login_data['access']}")

    me_res = client.get("/api/v1/auth/me/")
    assert me_res.status_code == 200
    assert me_res.json()["full_name"] == "Original Name"

    patch_res = client.patch(
        "/api/v1/auth/me/",
        {
            "full_name": "Updated Name",
            "role": UserRole.ADMIN,
            "is_email_verified": True,
            "notification_prefs": {"fraud_alerts": True},
            "security_settings": {"session_timeout_minutes": 30},
        },
        format="json",
    )
    assert patch_res.status_code == 200
    body = patch_res.json()
    assert body["full_name"] == "Updated Name"
    assert body["role"] == UserRole.JOB_SEEKER
    assert body["is_email_verified"] is False
    assert body["notification_prefs"] == {"fraud_alerts": True}


@pytest.mark.django_db
def test_change_password_requires_current_password_and_revokes_sessions() -> None:
    user = User.objects.create_user(
        email="changepw@example.com",
        password="ComplexPass!2026",
        full_name="PW User",
    )
    client = APIClient()
    login_data = client.post(
        "/api/v1/auth/login/",
        {"email": user.email, "password": "ComplexPass!2026"},
        format="json",
    ).json()
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {login_data['access']}")

    wrong_res = client.post(
        "/api/v1/auth/change-password/",
        {"current_password": "WrongPassword!", "new_password": "NewComplexPass!2026"},
        format="json",
    )
    assert wrong_res.status_code == 400

    ok_res = client.post(
        "/api/v1/auth/change-password/",
        {"current_password": "ComplexPass!2026", "new_password": "NewComplexPass!2026"},
        format="json",
    )
    assert ok_res.status_code == 200

    user.refresh_from_db()
    assert user.check_password("NewComplexPass!2026")
    assert UserSession.objects.filter(user=user, revoked_at__isnull=True).count() == 0
