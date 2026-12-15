"""Employment type consistency validator comparing declared type against text cues."""

from __future__ import annotations

import re
from typing import Any

COMMISSION_ONLY_RE = re.compile(r"\b(100%\s+commission|commission[\s-]only|no\s+base\s+salary)\b", re.IGNORECASE)
UNPAID_TRIAL_RE = re.compile(r"\b(unpaid\s+trial|unpaid\s+training\s+period|work\s+for\s+free)\b", re.IGNORECASE)
APPLICANT_FEE_RE = re.compile(
    r"\b(training\s+fee|registration\s+fee|certificate\s+fee|pay\s+to\s+apply|refundable\s+deposit)\b",
    re.IGNORECASE,
)
PART_TIME_BODY_RE = re.compile(r"\b(1\s?-\s?2\s+hours\s+a\s+day|30\s+minutes\s+daily)\b", re.IGNORECASE)


def analyze_employment_type(
    employment_type: str,
    title: str = "",
    description: str = "",
    requirements: str = "",
) -> dict[str, Any]:
    """Check alignment between declared employment type and job body commitments."""
    declared = (employment_type or "UNKNOWN").upper()
    text = f"{title} {description} {requirements}"
    flags: list[str] = []
    score = 0.0

    if declared == "UNKNOWN":
        flags.append("UNSPECIFIED_EMPLOYMENT_TYPE")
        score += 0.15

    if declared == "FULL_TIME":
        if COMMISSION_ONLY_RE.search(text):
            flags.append("FULL_TIME_COMMISSION_ONLY_CONTRADICTION")
            score += 0.35
        if PART_TIME_BODY_RE.search(text):
            flags.append("FULL_TIME_MICRO_HOURS_MISMATCH")
            score += 0.30

    if UNPAID_TRIAL_RE.search(text):
        flags.append("UNPAID_TRIAL_DEMAND")
        score += 0.30

    if APPLICANT_FEE_RE.search(text):
        flags.append("PRE_EMPLOYMENT_FEE_CLAUSE")
        score += 0.50

    if declared == "INTERNSHIP" and "senior" in (title or "").lower():
        flags.append("INTERNSHIP_SENIOR_TITLE_MISMATCH")
        score += 0.25

    return {
        "employment_risk_score": round(min(1.0, score), 3),
        "flags": flags,
        "declared_type": declared,
    }
