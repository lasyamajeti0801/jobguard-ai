"""Unit tests for domain similarity and typosquatting detection."""

from apps.security_checks.url.similarity import (
    detect_typosquatting,
    jaro_winkler_similarity,
    levenshtein_distance,
)


def test_typosquatting_catches_lookalikes_and_allows_legit_brand_domains() -> None:
    assert levenshtein_distance("microsoft", "microsft") == 1
    assert jaro_winkler_similarity("google", "g00gle") >= 0.7

    for spoof in (
        "https://amaz0n-careers.com/apply",
        "https://g00gle-hr.net/onboarding",
        "https://accenture-jobs.co/offer",
        "https://microsft.com/verify",
    ):
        res = detect_typosquatting(spoof)
        assert res["typosquat_detected"] is True
        assert "TYPOSQUATTING_LOOKALIKE_DOMAIN" in res["flags"]
        assert res["risk_penalty"] == 40.0

    legit = detect_typosquatting("https://careers.google.com/jobs/results/")
    assert legit["typosquat_detected"] is False
    assert legit["flags"] == []
    assert legit["risk_penalty"] == 0.0
