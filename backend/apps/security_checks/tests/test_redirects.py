"""Unit tests for open-redirect and query parameter risk analyzer."""

from apps.security_checks.url.redirects import analyze_redirect_risk


def test_chained_external_redirect_and_relative_next_handling() -> None:
    chained = analyze_redirect_risk(
        "https://trusted-portal.com/out?next=https%3A%2F%2Fevil-phish.xyz%2Flogin&url=https://another-bad.tk/a"
    )
    assert len(chained["nested_targets"]) == 2
    assert "CHAINED_EXTERNAL_REDIRECT" in chained["flags"]
    assert "MULTI_HOP_REDIRECT_CHAIN" in chained["flags"]
    assert chained["risk_penalty"] == 55.0

    relative = analyze_redirect_risk("https://careers.northstarlabs.io/login?next=/dashboard")
    assert relative["nested_targets"] == []
    assert relative["flags"] == []
    assert relative["risk_penalty"] == 0.0
