"""Currency-aware salary range realism and anomaly analyzer."""

from __future__ import annotations

from decimal import Decimal
import re
from typing import Any

CURRENCY_TO_USD = {
    "USD": 1.0,
    "EUR": 1.08,
    "GBP": 1.27,
    "CAD": 0.73,
    "AUD": 0.65,
    "INR": 0.012,
}

HOURLY_RATE_RE = re.compile(r"\$\s?(\d{2,4})\s?/\s?(hr|hour)", re.IGNORECASE)
ENTRY_ROLE_RE = re.compile(r"\b(data entry|clerk|intern|internship|assistant|typist|trainee)\b", re.IGNORECASE)
EXEC_ROLE_RE = re.compile(r"\b(chief|ceo|cto|cfo|vp|vice president|principal|staff engineer|director)\b", re.IGNORECASE)


def analyze_salary(
    salary_min: Decimal | float | None,
    salary_max: Decimal | float | None,
    currency: str = "USD",
    title: str = "",
    employment_type: str = "",
    description: str = "",
) -> dict[str, Any]:
    """Evaluate salary bounds for inverted ranges, extreme spreads, and role outliers."""
    flags: list[str] = []
    score = 0.0
    rate = CURRENCY_TO_USD.get((currency or "USD").upper(), 1.0)

    s_min = float(salary_min) if salary_min is not None else None
    s_max = float(salary_max) if salary_max is not None else None

    if s_min is None and s_max is None:
        flags.append("MISSING_SALARY_RANGE")
        score += 0.15
    else:
        if (s_min is not None and s_min < 0) or (s_max is not None and s_max < 0):
            flags.append("NEGATIVE_SALARY")
            score += 0.5
        if s_min is not None and s_max is not None:
            if s_min > s_max:
                flags.append("INVERTED_SALARY_RANGE")
                score += 0.4
            elif s_min > 0 and (s_max / s_min) > 4.0:
                flags.append("EXCESSIVE_SALARY_SPREAD")
                score += 0.25

        top_usd = max(v for v in (s_min, s_max) if v is not None) * rate
        is_entry = bool(ENTRY_ROLE_RE.search(title) or employment_type == "INTERNSHIP")
        is_exec = bool(EXEC_ROLE_RE.search(title))

        if is_entry and top_usd > 150_000:
            flags.append("UNREALISTIC_ENTRY_SALARY")
            score += 0.45
        elif not is_exec and top_usd > 600_000:
            flags.append("EXTREME_SALARY_OUTLIER")
            score += 0.4

    hourly_matches = HOURLY_RATE_RE.findall(f"{title} {description}")
    for amt_str, _unit in hourly_matches:
        hourly = float(amt_str)
        if hourly >= 150 and not EXEC_ROLE_RE.search(title):
            flags.append("UNREALISTIC_HOURLY_CLAIM")
            score += 0.35
            break

    return {
        "salary_risk_score": round(min(1.0, score), 3),
        "flags": flags,
        "currency_normalized_usd_max": round(
            max([v for v in (s_min, s_max) if v is not None], default=0.0) * rate, 2
        ),
    }
