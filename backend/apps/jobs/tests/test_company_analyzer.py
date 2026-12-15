"""Unit tests for company profile completeness and verification analyzer."""

from apps.jobs.analyzers.company_analyzer import analyze_company_info


def test_verified_style_company_scores_zero_risk() -> None:
    res = analyze_company_info(
        company_name="Northstar Security Labs",
        company_profile="Northstar Security Labs builds enterprise fraud telemetry platforms across North America.",
        contact_email="talent@northstarlabs.io",
    )
    assert res["company_risk_score"] == 0.0
    assert res["flags"] == []
    assert res["has_company_profile"] is True


def test_missing_or_generic_company_with_free_webmail_flagged() -> None:
    res = analyze_company_info(
        company_name="Confidential",
        company_profile="",
        contact_email="hiring.team99@gmail.com",
    )
    assert "GENERIC_COMPANY_NAME" in res["flags"]
    assert "MISSING_COMPANY_PROFILE" in res["flags"]
    assert "FREE_WEBMAIL_COMPANY_CONTACT" in res["flags"]
    assert res["company_risk_score"] >= 0.85
