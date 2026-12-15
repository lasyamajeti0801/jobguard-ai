"""Unit tests for suspicious TLD and domain pattern detector."""

from apps.security_checks.url.domain_patterns import detect_suspicious_domain_patterns


def test_punycode_excessive_subdomains_and_high_abuse_tld() -> None:
    puny = detect_suspicious_domain_patterns("https://xn--microsft-1qa.com/jobs/apply")
    assert "PUNYCODE_IDN_HOMOGRAPH" in puny["flags"]
    assert puny["risk_penalty"] >= 30.0

    deep = detect_suspicious_domain_patterns("https://a.b.c.d.verify-hr-login-now.xyz/apply")
    assert "EXCESSIVE_SUBDOMAINS" in deep["flags"]
    assert "HIGH_ABUSE_TLD" in deep["flags"]
    assert "EXCESSIVE_HOST_HYPHENS" in deep["flags"]

    numeric = detect_suspicious_domain_patterns("https://g00gle-careers.net/apply")
    assert "NUMERIC_DOMAIN_SPOOFING" in numeric["flags"]

    clean = detect_suspicious_domain_patterns("https://careers.northstarlabs.io/openings")
    assert clean["flags"] == []
    assert clean["risk_penalty"] == 0.0
