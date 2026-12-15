"""Unit tests for suspicious recruitment phrase lexicon and span matcher."""

from preprocessing.phrases import CATALOG_VERSION, match_suspicious_phrases


def test_matches_phrases_with_exact_offsets_and_lemma_variants() -> None:
    text = "Complete a Telegram interview, pay registration fees via wire transfer, and forward packages from home."
    res = match_suspicious_phrases(text)
    assert res["catalog_version"] == CATALOG_VERSION
    assert "OFF_PLATFORM_INTERVIEW" in res["categories"]
    assert "ADVANCE_FEE" in res["categories"]
    assert "TASK_RESHIP_SCAM" in res["categories"]
    assert res["phrase_risk_score"] >= 0.8

    for m in res["matches"]:
        if m["start"] >= 0:
            assert text[m["start"] : m["end"]] == m["matched_text"]


def test_clean_posting_has_zero_phrase_matches() -> None:
    res = match_suspicious_phrases("Join our engineering group to build Python REST APIs and React dashboards.")
    assert res["phrase_risk_score"] == 0.0
    assert res["categories"] == []
    assert res["matches"] == []
