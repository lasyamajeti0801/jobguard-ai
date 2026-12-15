"""Advance payment, registration fee, and crypto/gift-card demand detector."""

from __future__ import annotations

import re
from typing import Any

from apps.analysis.scam_detectors import extract_pattern_spans

ADVANCE_PAYMENT_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("REGISTRATION_FEE", re.compile(r"\b(registration|processing|application|onboarding|security)\s+fees?\b", re.IGNORECASE)),
    ("VISA_PROCESSING_FEE", re.compile(r"\b(visa|work\s*permit|immigration|embassy)\s+(processing\s+)?fees?\b", re.IGNORECASE)),
    ("EQUIPMENT_DEPOSIT", re.compile(r"\b(refundable|mandatory|initial)?\s*(equipment|laptop|starter\s*kit)\s+(deposit|fee|charge)\b", re.IGNORECASE)),
    ("WIRE_OR_CRYPTO_DEMAND", re.compile(r"\b(wire\s+transfer|western\s+union|moneygram|bitcoin|usdt|crypto\s+(deposit|wallet)|gift\s+card)\b", re.IGNORECASE)),
    ("PAY_TO_START", re.compile(r"\b(pay\s+\$?\d+|pay\s+before\s+starting|upfront\s+payment|pay\s+to\s+activate)\b", re.IGNORECASE)),
)
NEGATION_RE = re.compile(r"\b(no\s+registration\s+fee|never\s+ask\s+for\s+payment|zero\s+upfront\s+fees?)\b", re.IGNORECASE)


def detect_advance_payment_scam(text: str | None) -> dict[str, Any]:
    """Detect advance-fee demands and return matched phrase spans and severity."""
    raw = text or ""
    spans = extract_pattern_spans(raw, ADVANCE_PAYMENT_PATTERNS)
    if NEGATION_RE.search(raw) and len(spans) <= 1:
        spans = []

    detected = len(spans) > 0
    score = min(1.0, round(0.45 * len({s["tag"] for s in spans}) + 0.15 * len(spans), 3))
    return {
        "category": "ADVANCE_PAYMENT_REQUEST",
        "detected": detected,
        "score": score,
        "severity": "HIGH" if score >= 0.6 else ("MEDIUM" if detected else "NONE"),
        "matches": spans,
    }
