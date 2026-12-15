"""Tests for core system health and OpenAPI schema endpoints."""

import pytest
from rest_framework.test import APIClient


@pytest.mark.django_db
def test_health_endpoint_returns_healthy_and_disclaimer() -> None:
    client = APIClient()
    response = client.get("/api/v1/health/")
    assert response.status_code == 200
    payload = response.json()
    assert payload["service"] == "JobGuard AI API"
    assert payload["status"] == "healthy"
    assert payload["database"] == "connected"
    assert "probabilistic" in payload["disclaimer"].lower()


@pytest.mark.django_db
def test_openapi_schema_endpoint_returns_200() -> None:
    client = APIClient()
    response = client.get("/api/v1/schema/")
    assert response.status_code == 200
