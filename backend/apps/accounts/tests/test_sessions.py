"""Tests for active session tracking, listing, and revocation."""

import pytest
from rest_framework.test import APIClient

from apps.accounts.models import User, UserSession


@pytest.mark.django_db
def test_session_created_on_login_and_revocation_blocks_refresh() -> None:
    user = User.objects.create_user(
        email="sessionuser@example.com",
        password="ComplexPass!2026",
        full_name="Session User",
    )
    client = APIClient()
    login_res = client.post(
        "/api/v1/auth/login/",
        {"email": "sessionuser@example.com", "password": "ComplexPass!2026"},
        format="json",
        HTTP_USER_AGENT="JobGuardTestAgent/1.0",
    )
    assert login_res.status_code == 200
    payload = login_res.json()
    session_id = payload["session_id"]

    client.credentials(HTTP_AUTHORIZATION=f"Bearer {payload['access']}")
    list_res = client.get("/api/v1/auth/sessions/")
    assert list_res.status_code == 200
    sessions = list_res.json()
    assert len(sessions) == 1
    assert sessions[0]["id"] == session_id
    assert sessions[0]["is_active"] is True
    assert "JobGuardTestAgent/1.0" in sessions[0]["user_agent"]

    # Revoke session
    del_res = client.delete(f"/api/v1/auth/sessions/{session_id}/")
    assert del_res.status_code == 200

    session = UserSession.objects.get(id=session_id)
    assert session.revoked_at is not None

    # Refreshing using that session's refresh token must now fail
    refresh_res = client.post(
        "/api/v1/auth/token/refresh/",
        {"refresh": payload["refresh"]},
        format="json",
    )
    assert refresh_res.status_code == 401


@pytest.mark.django_db
def test_user_cannot_view_or_revoke_other_users_session() -> None:
    u1 = User.objects.create_user(email="u1@example.com", password="ComplexPass!2026", full_name="U1")
    User.objects.create_user(email="u2@example.com", password="ComplexPass!2026", full_name="U2")

    c1 = APIClient()
    l1 = c1.post("/api/v1/auth/login/", {"email": u1.email, "password": "ComplexPass!2026"}, format="json").json()

    c2 = APIClient()
    l2 = c2.post("/api/v1/auth/login/", {"email": "u2@example.com", "password": "ComplexPass!2026"}, format="json").json()

    c2.credentials(HTTP_AUTHORIZATION=f"Bearer {l2['access']}")
    assert len(c2.get("/api/v1/auth/sessions/").json()) == 1
    assert c2.delete(f"/api/v1/auth/sessions/{l1['session_id']}/").status_code == 404
