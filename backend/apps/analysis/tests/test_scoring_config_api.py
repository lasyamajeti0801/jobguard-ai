"""API tests for DB-backed ScoringConfig singleton and monotonic validation (Task #093)."""

import pytest
from rest_framework.test import APIClient

from apps.accounts.models import User, UserRole


def _auth_client(email: str, role: str) -> APIClient:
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
def test_scoring_config_rbac_and_monotonic_threshold_validation() -> None:
    seeker = _auth_client("cfg_s@example.com", UserRole.JOB_SEEKER)
    analyst = _auth_client("cfg_an@example.com", UserRole.FRAUD_ANALYST)
    admin = _auth_client("cfg_ad@example.com", UserRole.ADMIN)

    assert seeker.get("/api/v1/analysis/config/").status_code == 403
    assert analyst.get("/api/v1/analysis/config/").status_code == 200
    assert analyst.patch("/api/v1/analysis/config/", {"threshold_low_max": 18}, format="json").status_code == 403

    # Overlapping/inverted thresholds rejected with 400 Bad Request
    bad_inverted = admin.patch(
        "/api/v1/analysis/config/",
        {"threshold_low_max": 45, "threshold_moderate_max": 40},
        format="json",
    )
    assert bad_inverted.status_code == 400

    bad_weights = admin.patch(
        "/api/v1/analysis/config/",
        {"ensemble_weights": {"nlp_heuristic": -0.5}},
        format="json",
    )
    assert bad_weights.status_code == 400

    valid = admin.patch(
        "/api/v1/analysis/config/",
        {"threshold_low_max": 15.0, "threshold_moderate_max": 35.0},
        format="json",
    )
    assert valid.status_code == 200
    assert valid.json()["threshold_low_max"] == 15.0
    assert valid.json()["threshold_moderate_max"] == 35.0
