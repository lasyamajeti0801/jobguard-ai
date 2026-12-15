"""Unit tests for tokenization and negation-preserving stop-word filtering."""

from preprocessing.tokenizer import tokenize_text


def test_tokenize_preserves_negations_by_default() -> None:
    tokens = tokenize_text("We charge no fee and do not require any upfront deposit.")
    assert "no" in tokens
    assert "not" in tokens
    assert "fee" in tokens
    assert "and" not in tokens
    assert "the" not in tokens


def test_tokenize_deterministic_and_handles_empty() -> None:
    assert tokenize_text("") == []
    sample = "Build Python APIs in 2026 with Django and PostgreSQL."
    assert tokenize_text(sample) == tokenize_text(sample)
    assert "2026" not in tokenize_text(sample)
    assert "python" in tokenize_text(sample)
