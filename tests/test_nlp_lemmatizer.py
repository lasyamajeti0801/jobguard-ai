"""Unit tests for lemmatization and batch normalization."""

from preprocessing.lemmatizer import lemmatize_batch, lemmatize_text, lemmatize_tokens


def test_lemmatize_tokens_normalizes_inflections() -> None:
    lemmas = lemmatize_tokens(["fees", "payments", "applying", "hired", "requiring"])
    assert lemmas == ["fee", "payment", "apply", "hire", "require"]


def test_lemmatize_batch_is_consistent() -> None:
    texts = [
        "Applicants are paying registration fees for immediate hiring.",
        "Build scalable systems.",
        "",
    ]
    out = lemmatize_batch(texts)
    assert len(out) == 3
    assert "fee" in out[0]
    assert "pay" in out[0]
    assert out[2] == ""
    assert lemmatize_text(texts[0]) == out[0]
