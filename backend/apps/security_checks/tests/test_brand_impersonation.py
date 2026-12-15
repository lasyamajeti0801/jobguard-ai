"""Unit tests for brand impersonation keyword and subdomain detector."""

from apps.security_checks.url.brand_impersonation import detect_brand_impersonation


def test_subdomain_and_path_brand_impersonation_detected() -> None:
    sub = detect_brand_impersonation("https://microsoft-hiring.evil.com/onboarding")
    assert sub["impersonated_brand"] == "microsoft"
    assert sub["mismatch_location"] == "SUBDOMAIN"
    assert "BRAND_IMPERSONATION_IN_URL" in sub["flags"]
    assert "evil.com" in sub["explanation"]
    assert sub["risk_penalty"] == 35.0

    path_hit = detect_brand_impersonation("https://portal-apply.xyz/amazon/claim-offer")
    assert path_hit["impersonated_brand"] == "amazon"
    assert path_hit["mismatch_location"] == "PATH"
    assert path_hit["risk_penalty"] == 35.0

    authentic = detect_brand_impersonation("https://careers.microsoft.com/us/en/job/123")
    assert authentic["impersonated_brand"] == ""
    assert authentic["flags"] == []
    assert authentic["risk_penalty"] == 0.0
