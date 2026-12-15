"""Job title anomaly, clickbait, and title-description mismatch analyzer."""

from __future__ import annotations

import re
from typing import Any

INCOME_CLAIM_RE = re.compile(
    r"(\$\s?\d{2,6}\s?/\s?(hr|hour|day|wk|week)|earn\s+\$?\d+|make\s+\$?\d+|weekly\s+pay|instant\s+pay)",
    re.IGNORECASE,
)
CLICKBAIT_PHRASES = (
    "no experience",
    "immediate start",
    "urgent hiring",
    "work from phone",
    "guaranteed income",
    "easy money",
    "hiring today",
)
SENIOR_TITLE_RE = re.compile(r"\b(senior|principal|staff|lead|director|architect|vp)\b", re.IGNORECASE)
ENTRY_BODY_RE = re.compile(r"\b(no experience|no prior experience|no skills required|anyone can do)\b", re.IGNORECASE)


def analyze_job_title(title: str, description: str = "") -> dict[str, Any]:
    """Evaluate a job title for clickbait income claims, shouting, and body contradictions."""
    cleaned_title = (title or "").strip()
    lower_title = cleaned_title.lower()
    lower_desc = (description or "").lower()
    flags: list[str] = []
    score = 0.0

    if INCOME_CLAIM_RE.search(cleaned_title):
        flags.append("TITLE_INCOME_CLAIM")
        score += 0.45

    matched_clickbait = [phrase for phrase in CLICKBAIT_PHRASES if phrase in lower_title]
    if matched_clickbait:
        flags.append("TITLE_CLICKBAIT_PHRASE")
        score += min(0.35, 0.2 * len(matched_clickbait))

    if "!!" in cleaned_title or "??" in cleaned_title:
        flags.append("EXCESSIVE_PUNCTUATION")
        score += 0.15

    alpha_chars = [c for c in cleaned_title if c.isalpha()]
    if len(alpha_chars) >= 8:
        upper_ratio = sum(1 for c in alpha_chars if c.isupper()) / len(alpha_chars)
        if upper_ratio > 0.75:
            flags.append("EXCESSIVE_UPPERCASE")
            score += 0.15

    if SENIOR_TITLE_RE.search(cleaned_title) and ENTRY_BODY_RE.search(lower_desc):
        flags.append("TITLE_SENIORITY_BODY_MISMATCH")
        score += 0.3

    return {
        "title_risk_score": round(min(1.0, score), 3),
        "flags": flags,
        "matched_clickbait": matched_clickbait,
    }
