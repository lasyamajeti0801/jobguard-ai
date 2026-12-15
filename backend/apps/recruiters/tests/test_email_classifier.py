"""Unit tests for disposable and free webmail detector."""

from apps.recruiters.services.email_classifier import classify_recruiter_email


def test_disposable_domains_flagged_with_high_penalty() -> None:
    for domain in ("mailinator.com", "guerrillamail.com", "yopmail.com"):
        res = classify_recruiter_email(f"recruiter@{domain}", claimed_company="Acme Corp")
        assert res["is_disposable"] is True
        assert "DISPOSABLE_EMAIL_DOMAIN" in res["flags"]
        assert res["risk_penalty"] == 50.0


def test_free_webmail_and_corporate_domain_classification() -> None:
    webmail = classify_recruiter_email("hr.dept@gmail.com", claimed_company="Microsoft")
    assert webmail["is_disposable"] is False
    assert webmail["is_free_webmail"] is True
    assert webmail["corporate_claim_warning"] is True
    assert "CORPORATE_CLAIM_FREE_WEBMAIL" in webmail["flags"]
    assert webmail["risk_penalty"] == 30.0

    corp = classify_recruiter_email("talent@northstarlabs.io", claimed_company="Northstar Labs")
    assert corp["is_disposable"] is False
    assert corp["is_free_webmail"] is False
    assert corp["flags"] == []
    assert corp["risk_penalty"] == 0.0
