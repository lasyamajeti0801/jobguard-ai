"""Unit tests for NLP text normalization and cleaning."""

from preprocessing.cleaner import clean_text


def test_clean_text_strips_html_masks_contacts_and_normalizes_unicode() -> None:
    raw = "<p>Apply&nbsp;now at https://bit.ly/fast-job or <b>hr@scam.com</b> &amp; call 555-123-4567\u200b!</p>"
    cleaned = clean_text(raw)
    assert "<p>" not in cleaned
    assert "__url__" in cleaned
    assert "__email__" in cleaned
    assert "__phone__" in cleaned
    assert "\u200b" not in cleaned


def test_clean_text_is_idempotent_and_handles_empty() -> None:
    assert clean_text("") == ""
    assert clean_text(None) == ""
    sample = "<div>Senior  Engineer\n\tRemote!!</div>"
    once = clean_text(sample)
    twice = clean_text(once)
    assert once == twice
