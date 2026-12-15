"""Unit tests for URL shortener detection without following redirects."""

from apps.security_checks.url.shorteners import detect_url_shortener


def test_url_shorteners_flagged_and_direct_domains_clean() -> None:
    for short in ("https://bit.ly/apply-apex", "http://tinyurl.com/offer1", "https://rb.gy/xyz", "https://t.co/abc"):
        res = detect_url_shortener(short)
        assert res["is_shortener"] is True
        assert "OPAQUE_URL_SHORTENER" in res["flags"]
        assert res["risk_penalty"] == 28.0

    direct = detect_url_shortener("https://jobs.northstarlabs.io/apply")
    assert direct["is_shortener"] is False
    assert direct["flags"] == []
    assert direct["risk_penalty"] == 0.0
