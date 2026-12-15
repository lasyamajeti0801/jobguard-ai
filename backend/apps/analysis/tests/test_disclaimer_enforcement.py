"""Automated schema and middleware tests enforcing Responsible AI disclaimers (Task #095)."""

import json

from django.http import JsonResponse
from django.test import RequestFactory
import pytest
from rest_framework.test import APIClient

from apps.accounts.models import User, UserRole
from apps.analysis.middleware import ResponsibleAIDisclaimerMiddleware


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


def test_middleware_injects_missing_disclaimer_on_prediction_paths() -> None:
    rf = RequestFactory()
    req = rf.post("/api/v1/analysis/score/")
    mw = ResponsibleAIDisclaimerMiddleware(lambda r: JsonResponse({"final_risk_score": 72.0}))
    res = mw(req)

    body = json.loads(res.content.decode("utf-8"))
    assert "not constitute definitive proof" in body["disclaimer"].lower()
    assert "not constitute definitive proof" in res["X-JobGuard-Disclaimer"].lower()


@pytest.mark.django_db
def test_all_prediction_endpoints_include_non_proof_disclaimer(monkeypatch) -> None:
    monkeypatch.setenv("JOBGUARD_DISABLE_LIVE_DNS", "true")
    rec = _auth_client("disc_rec@northstar.io", UserRole.RECRUITER)
    profile = rec.patch("/api/v1/recruiters/me/", {"company_name": "Northstar"}, format="json").json()

    seeker = _auth_client("disc_seek@example.com", UserRole.JOB_SEEKER)
    job_res = seeker.post(
        "/api/v1/jobs/analyze/",
        {"title": "Analyst", "description": "Analyze SQL metrics and reports."},
        format="json",
    )
    scam_res = seeker.post(
        "/api/v1/analysis/scam-typology/",
        {"description": "Pay $100 registration fee via wire transfer."},
        format="json",
    )
    url_res = seeker.post(
        "/api/v1/security/url-check/",
        {"url": "https://careers.northstar.io/jobs"},
        format="json",
    )
    rec_risk_res = seeker.get(f"/api/v1/recruiters/{profile['id']}/risk/")
    report_pdf = seeker.get(f"/api/v1/jobs/{job_res.json()['id']}/report/?format=pdf")

    for resp in (job_res, scam_res, url_res, rec_risk_res):
        assert resp.status_code in (200, 201)
        assert "not constitute definitive proof" in resp.json()["disclaimer"].lower()
        assert "not constitute definitive proof" in resp["X-JobGuard-Disclaimer"].lower()

    assert report_pdf.status_code == 200
    assert "not constitute definitive proof" in report_pdf["X-JobGuard-Disclaimer"].lower()
