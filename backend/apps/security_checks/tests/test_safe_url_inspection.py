"""Unit tests for sandboxed safe URL inspection and mocked threat-intel adapter."""

from apps.security_checks.url.threat_intel import ThreatIntelAdapter, inspect_url_sandboxed


def test_sandboxed_inspection_blocks_unsafe_schemes_and_private_ips(monkeypatch) -> None:
    monkeypatch.delenv("SAFE_BROWSING_API_KEY", raising=False)
    monkeypatch.delenv("VIRUSTOTAL_API_KEY", raising=False)

    js_url = inspect_url_sandboxed("javascript:alert(1)")
    assert js_url["outbound_target_fetched"] is False
    assert js_url["scheme_safe"] is False
    assert "UNSAFE_NON_HTTP_SCHEME" in js_url["flags"]
    assert js_url["threat_intel"]["status"] == "DISABLED"

    local_url = inspect_url_sandboxed("http://127.0.0.1:8000/internal")
    assert local_url["is_private_or_loopback"] is True
    assert "PRIVATE_OR_LOOPBACK_TARGET" in local_url["flags"]


def test_threat_intel_adapter_mocked_hit_and_clean() -> None:
    hit_adapter = ThreatIntelAdapter(
        safe_browsing_key="test-key",
        lookup_fn=lambda provider, key, url: {"malicious_hit": "phish" in url, "threat_type": "SOCIAL_ENGINEERING"},
    )
    flagged = inspect_url_sandboxed("https://phish-careers.example/apply", threat_intel=hit_adapter)
    assert flagged["outbound_target_fetched"] is False
    assert flagged["threat_intel"]["status"] == "MATCH"
    assert "THREAT_INTEL_MALICIOUS_HIT" in flagged["flags"]
    assert flagged["risk_penalty"] == 50.0

    clean = inspect_url_sandboxed("https://careers.northstarlabs.io/apply", threat_intel=hit_adapter)
    assert clean["threat_intel"]["status"] == "CLEAN"
    assert clean["flags"] == []
