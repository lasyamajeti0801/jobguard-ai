"""Unit tests for company-email domain consistency checker."""

from apps.recruiters.services.consistency import (
    check_company_domain_consistency,
    extract_website_domain,
    registrable_root,
)


def test_website_extraction_and_subdomain_matching() -> None:
    assert extract_website_domain("https://www.Microsoft.com/en-us/careers") == "microsoft.com"
    assert registrable_root("careers.us.microsoft.com") == "microsoft.com"
    assert registrable_root("jobs.acme.co.uk") == "acme.co.uk"

    res = check_company_domain_consistency(
        work_email="recruiter@us.acme.co.uk",
        website_url="https://www.acme.co.uk/careers",
    )
    assert res["matches"] is True
    assert res["flags"] == []
    assert res["risk_penalty"] == 0.0


def test_domain_mismatch_flags_impersonation_risk() -> None:
    res = check_company_domain_consistency(
        work_email="hr@random-mail.xyz",
        official_domain="microsoft.com",
    )
    assert res["matches"] is False
    assert "COMPANY_EMAIL_DOMAIN_MISMATCH" in res["flags"]
    assert res["risk_penalty"] == 35.0
