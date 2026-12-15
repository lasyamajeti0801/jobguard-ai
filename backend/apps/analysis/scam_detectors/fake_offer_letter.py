"""Fake offer letter linguistic cue detector shared across job, doc, and message analyzers."""

from __future__ import annotations

import re
from typing import Any

from apps.analysis.scam_detectors import build_scam_detector_result, extract_pattern_spans

FAKE_OFFER_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("TEMPLATE_PLACEHOLDER", re.compile(r"(\[(insert|your)\s+[a-z\s]+\]|<company\s+name>|dear\s+valued\s+candidate)", re.IGNORECASE)),
    ("OFFER_PAYMENT_DEADLINE", re.compile(r"\b(offer\s+(is\s+)?valid\s+for\s+(only\s+)?\d+\s+hours|sign\s+and\s+pay\s+within\s+\d+\s+hours|security\s+bond\s+prior\s+to\s+joining)\b", re.IGNORECASE)),
    ("UNVERIFIED_OFFER_GRANT", re.compile(r"\b(congratulations[,!]?\s+you\s+have\s+been\s+(selected|appointed)\s+without\s+interview|official\s+appointment\s+letter.{0,40}fee)\b", re.IGNORECASE)),
    ("GENERIC_SIGNATORY_WEBMAIL", re.compile(r"\b(hr\s+manager|recruitment\s+desk).{0,50}@(gmail|yahoo|outlook|mailinator)\.com\b", re.IGNORECASE)),
)


def detect_fake_offer_letter_cues(text: str | None) -> dict[str, Any]:
    """Detect template placeholders, artificial deadlines, and fee demands in offer letters."""
    spans = extract_pattern_spans(text, FAKE_OFFER_PATTERNS)
    return build_scam_detector_result("FAKE_OFFER_LETTER", spans)
