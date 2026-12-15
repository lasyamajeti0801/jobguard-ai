"""Unit tests for suspicious sentence highlighting engine (Task #084)."""

from apps.analysis.xai.sentence_highlighter import (
    highlight_suspicious_sentences,
    split_sentences_with_offsets,
)


def test_sentence_highlighting_preserves_exact_character_offsets() -> None:
    text = (
        "We are hiring a Python Backend Engineer in Seattle. "
        "Pay $150 registration fee via wire transfer for Telegram interview! "
        "Benefits include health insurance and 401k matching."
    )
    splits = split_sentences_with_offsets(text)
    assert len(splits) == 3
    for seg in splits:
        assert text[seg["start"] : seg["end"]] == seg["sentence"]

    highlights = highlight_suspicious_sentences(
        text,
        lime_token_weights=[{"token": "wire", "weight": 0.25}, {"token": "telegram", "weight": 0.2}],
    )
    assert len(highlights) == 1
    hit = highlights[0]
    assert text[hit["start"] : hit["end"]] == hit["sentence"]
    assert "registration fee" in hit["sentence"]
    assert hit["risk_score"] >= 0.7
    assert hit["reason_tag"] in ("ADVANCE_PAYMENT_REQUEST", "FAKE_INTERVIEW")
