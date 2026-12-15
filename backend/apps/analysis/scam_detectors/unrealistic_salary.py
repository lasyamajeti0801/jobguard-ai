"""Unrealistic salary and get-rich-quick recruitment scam detector."""

from __future__ import annotations

import re
from typing import Any

from apps.analysis.scam_detectors import extract_pattern_spans
from apps.jobs.analyzers.salary_analyzer import analyze_salary

GET_RICH_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("NO_EXPERIENCE_HIGH_PAY", re.compile(r"\bno\s+experience\b.{0,40}(\$\s?\d{3,}|high\s+pay|earn\s+fast)", re.IGNORECASE)),
    ("DAILY_WEEKLY_HYPE_INCOME", re.compile(r"\b(earn|make|get\s+paid)\s+\$?\d{3,5}\s*(/|per\s+)?(day|daily|week|weekly|hour)\b", re.IGNORECASE)),
    ("GUARANTEED_INCOME_CLAIM", re.compile(r"\b(guaranteed\s+(weekly|daily|monthly)?\s*income|unlimited\s+earning\s+potential|financial\s+freedom\s+overnight)\b", re.IGNORECASE)),
    ("EASY_MONEY_PITCH", re.compile(r"\b(easy\s+money|quick\s+cash|get\s+rich\s+quick|passive\s+income\s+from\s+home)\b", re.IGNORECASE)),
)


def detect_unrealistic_salary_scam(
    text: str | None,
    *,
    title: str = "",
    salary_min: float | None = None,
    salary_max: float | None = None,
    currency: str = "USD",
    employment_type: str = "UNKNOWN",
) -> dict[str, Any]:
    """Combine salary outlier analysis with get-rich-quick linguistic cues."""
    raw = text or ""
    spans = extract_pattern_spans(raw, GET_RICH_PATTERNS)
    sal = analyze_salary(
        salary_min=salary_min,
        salary_max=salary_max,
        currency=currency,
        title=title,
        employment_type=employment_type,
        description=raw,
    )

    hype_score = min(1.0, 0.40 * len({s["tag"] for s in spans}) + 0.15 * len(spans))
    combined_score = min(1.0, round(max(hype_score, sal["salary_risk_score"]) + (0.2 if spans and sal["salary_risk_score"] > 0 else 0.0), 3))
    detected = combined_score >= 0.4 or len(spans) >= 1 or len(sal["flags"]) >= 1

    return {
        "category": "UNREALISTIC_SALARY",
        "detected": detected,
        "score": combined_score if detected else 0.0,
        "severity": "HIGH" if combined_score >= 0.65 else ("MEDIUM" if detected else "NONE"),
        "salary_flags": sal["flags"],
        "matches": spans,
    }
