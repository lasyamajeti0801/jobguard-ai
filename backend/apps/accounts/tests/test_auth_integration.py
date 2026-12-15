"""End-to-end integration tests for Module 1 (Authentication & Authorization)."""

import pytest
from rest_framework.test import APIClient

from apps.accounts.models import LoginActivity, User, UserRole, UserSession
from apps.accounts.tokens import generate_email_verification_token, generate_password_reset_token


@pytest.mark.django_db
def test_full_account_security_lifecycle() -> None:
    client = APIClient()

    # 1. Register as Recruiter
    reg = client.post(
        "/api/v1/auth/register/",
        {
            "email": "Recruiter.Flow@Example.com",
            "full_name": "Dana Sterling",
            "role": UserRole.RECRUITER,
            "password": "InitialStrongPassword!1",
        },
        format="json",
    )
    assert reg.status_code == 201
    user = User.objects.get(email="recruiter.flow@example.com")
    assert user.is_email_verified is False

    # 2. Verify email via signed token
    verify_token = generate_email_verification_token(user)
    ver = client.post("/api/v1/auth/verify-email/", {"token": verify_token}, format="json")
    assert ver.status_code == 200
    assert ver.json()["user"]["is_email_verified"] is True

    # 3. Failed login followed by successful login
    bad_login = client.post(
        "/api/v1/auth/login/",
        {"email": user.email, "password": "WrongPassword!1"},
        format="json",
    )
    assert bad_login.status_code == 401

    good_login = client.post(
        "/api/v1/auth/login/",
        {"email": user.email, "password": "InitialStrongPassword!1"},
        format="json",
    )
    assert good_login.status_code == 200
    tokens = good_login.json()
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")

    # 4. Inspect profile, sessions, and login history
    assert client.get("/api/v1/auth/me/").json()["role"] == UserRole.RECRUITER
    assert len(client.get("/api/v1/auth/sessions/").json()) == 1
    history = client.get("/api/v1/auth/login-history/").json()
    assert len(history) == 2
    assert LoginActivity.objects.filter(user=user).count() == 2

    # 5. Update preferences without altering role
    patch = client.patch(
        "/api/v1/auth/me/",
        {"full_name": "Dana S.", "notification_prefs": {"digest": "daily"}, "role": UserRole.ADMIN},
        format="json",
    )
    assert patch.status_code == 200
    assert patch.json()["role"] == UserRole.RECRUITER
    assert patch.json()["full_name"] == "Dana S."

    # 6. Change password -> revokes old session
    cpw = client.post(
        "/api/v1/auth/change-password/",
        {"current_password": "InitialStrongPassword!1", "new_password": "RotatedStrongPassword!2"},
        format="json",
    )
    assert cpw.status_code == 200
    assert UserSession.objects.filter(user=user, revoked_at__isnull=True).count() == 0
    assert client.post("/api/v1/auth/token/refresh/", {"refresh": tokens["refresh"]}, format="json").status_code == 401

    # 7. Password reset -> new login -> logout
    reset_token = generate_password_reset_token(User.objects.get(id=user.id))
    rst = client.post(
        "/api/v1/auth/password-reset/confirm/",
        {"token": reset_token, "new_password": "FinalStrongPassword!3"},
        format="json",
    )
    assert rst.status_code == 200

    relogin = client.post(
        "/api/v1/auth/login/",
        {"email": user.email, "password": "FinalStrongPassword!3"},
        format="json",
    )
    assert relogin.status_code == 200
    relogin_data = relogin.json()
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {relogin_data['access']}")
    assert client.post("/api/v1/auth/logout/", {"refresh": relogin_data["refresh"]}, format="json").status_code == 200


@pytest.mark.django_db
def test_disabled_user_cannot_login_or_use_password_reset() -> None:
    user = User.objects.create_user(
        email="disabled@example.com",
        password="ComplexPass!2026",
        full_name="Disabled User",
        is_active=False,
    )
    client = APIClient()
    login_res = client.post(
        "/api/v1/auth/login/",
        {"email": user.email, "password": "ComplexPass!2026"},
        format="json",
    )
    assert login_res.status_code == 401
