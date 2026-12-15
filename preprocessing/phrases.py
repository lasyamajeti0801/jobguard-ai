"""Versioned suspicious recruitment phrase lexicon and span matcher."""

from __future__ import annotations

import re
from typing import Any

from preprocessing.lemmatizer import lemmatize_text

CATALOG_VERSION = "1.0.0"

SUSPICIOUS_PHRASE_CATALOG: dict[str, tuple[str, ...]] = {
    "ADVANCE_FEE": (
        "wire transfer",
        "western union",
        "moneygram",
        "registration fee",
        "processing fee",
        "refundable deposit",
        "gift card",
        "crypto deposit",
        "pay to start",
    ),
    "CHECK_SCAM": (
        "check cashing",
        "deposit this check",
        "mobile check deposit",
        "buy equipment from our vendor",
        "send back the remaining balance",
    ),
    "OFF_PLATFORM_INTERVIEW": (
        "telegram interview",
        "whatsapp interview",
        "hangouts interview",
        "text-only interview",
        "chat interview",
    ),
    "IDENTITY_THEFT": (
        "send passport copy",
        "upload ssn",
        "social security number",
        "driver license selfie",
        "bank login",
        "routing number",
    ),
    "TASK_RESHIP_SCAM": (
        "envelope stuffing",
        "package reshipping",
        "forward packages from home",
        "rate apps for cash",
        "boost merchant orders",
    ),
    "TRAINING_FEE": (
        "mandatory training fee",
        "paid certificate",
        "pay for software license",
        "purchase starter kit",
    ),
}


_COMPILED_PHRASES: list[tuple[str, str, re.Pattern[str], str]] = [
    (
        category,
        phrase,
        re.compile(rf"\b{re.escape(phrase)}\b", re.IGNORECASE),
        lemmatize_text(phrase),
    )
    for category, phrases in SUSPICIOUS_PHRASE_CATALOG.items()
    for phrase in phrases
]


def match_suspicious_phrases(text: str | None) -> dict[str, Any]:
    """Find suspicious recruitment phrases with category tags and character offsets."""
    raw = text or ""
    if not raw.strip():
        return {
            "catalog_version": CATALOG_VERSION,
            "phrase_risk_score": 0.0,
            "categories": [],
            "matches": [],
        }

    matches: list[dict[str, Any]] = []
    matched_categories: set[str] = set()
    seen_phrases: set[str] = set()

    for category, phrase, pattern, _lemma_phrase in _COMPILED_PHRASES:
        for m in pattern.finditer(raw):
            matched_categories.add(category)
            seen_phrases.add(phrase)
            matches.append(
                {
                    "category": category,
                    "phrase": phrase,
                    "matched_text": m.group(0),
                    "start": m.start(),
                    "end": m.end(),
                }
            )

    # Lemma-level fallback for inflected variants (e.g., "registration fees")
    lemmatized = lemmatize_text(raw)
    for category, phrase, _pattern, lemma_phrase in _COMPILED_PHRASES:
        if phrase in seen_phrases:
            continue
        if lemma_phrase and lemma_phrase in lemmatized:
            matched_categories.add(category)
            seen_phrases.add(phrase)
            matches.append(
                {
                    "category": category,
                    "phrase": phrase,
                    "matched_text": phrase,
                    "start": -1,
                    "end": -1,
                }
            )

    score = min(1.0, 0.28 * len(matched_categories) + 0.12 * len(seen_phrases))
    return {
        "catalog_version": CATALOG_VERSION,
        "phrase_risk_score": round(score, 3),
        "categories": sorted(matched_categories),
        "matches": sorted(matches, key=lambda item: item["start"]),
    }
