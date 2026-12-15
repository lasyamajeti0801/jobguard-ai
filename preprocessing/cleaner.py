"""HTML stripping, Unicode normalization, contact masking, and whitespace cleanup."""

from __future__ import annotations

import html
import re
import unicodedata

HTML_TAG_RE = re.compile(r"<[^>]+>")
URL_RE = re.compile(r"https?://[^\s<>\"']+|www\.[^\s<>\"']+", re.IGNORECASE)
EMAIL_RE = re.compile(r"\b[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}\b")
PHONE_RE = re.compile(r"(?:\+?\d{1,3}[\s.-]?)?(?:\(?\d{3}\)?[\s.-]?)\d{3}[\s.-]?\d{4}")
ZERO_WIDTH_RE = re.compile(r"[\u200b-\u200d\ufeff]")
WHITESPACE_RE = re.compile(r"\s+")


def clean_text(
    text: str | None,
    *,
    mask_urls: bool = True,
    mask_emails: bool = True,
    mask_phones: bool = True,
    lowercase: bool = True,
) -> str:
    """Normalize and clean noisy job posting text idempotently."""
    if not text:
        return ""

    cleaned = html.unescape(str(text))
    cleaned = HTML_TAG_RE.sub(" ", cleaned)
    cleaned = unicodedata.normalize("NFKC", cleaned)
    cleaned = ZERO_WIDTH_RE.sub("", cleaned)

    if mask_urls:
        cleaned = URL_RE.sub(" __URL__ ", cleaned)
    if mask_emails:
        cleaned = EMAIL_RE.sub(" __EMAIL__ ", cleaned)
    if mask_phones:
        cleaned = PHONE_RE.sub(" __PHONE__ ", cleaned)

    cleaned = WHITESPACE_RE.sub(" ", cleaned).strip()
    if lowercase:
        cleaned = cleaned.lower()
    return cleaned
