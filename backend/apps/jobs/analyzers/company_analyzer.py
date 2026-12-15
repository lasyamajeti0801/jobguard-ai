"""Company profile completeness and placeholder-name risk analyzer."""

from __future__ import annotations

from typing import Any

GENERIC_COMPANY_NAMES = {
    "n/a",
    "na",
    "none",
    "confidential",
    "undisclosed",
    "unknown",
    "hiring manager",
    "hr department",
    "top fortune 500",
    "remote jobs",
    "work from home",
}

FREE_WEBMAIL_DOMAINS = {
    "gmail.com",
    "yahoo.com",
    "outlook.com",
    "hotmail.com",
    "aol.com",
    "protonmail.com",
    "proton.me",
    "yandex.com",
    "mail.ru",
}


def analyze_company_info(
    company_name: str,
    company_profile: str = "",
    contact_email: str = "",
) -> dict[str, Any]:
    """Evaluate company specificity, profile completeness, and contact domain alignment."""
    name = (company_name or "").strip()
    profile = (company_profile or "").strip()
    email = (contact_email or "").strip().lower()
    flags: list[str] = []
    score = 0.0

    if not name:
        flags.append("MISSING_COMPANY_NAME")
        score += 0.45
    elif name.lower() in GENERIC_COMPANY_NAMES or len(name) < 2:
        flags.append("GENERIC_COMPANY_NAME")
        score += 0.40

    if not profile:
        flags.append("MISSING_COMPANY_PROFILE")
        score += 0.25
    elif len(profile) < 30:
        flags.append("SPARSE_COMPANY_PROFILE")
        score += 0.15

    if "@" in email:
        domain = email.split("@", 1)[1]
        if domain in FREE_WEBMAIL_DOMAINS:
            flags.append("FREE_WEBMAIL_COMPANY_CONTACT")
            score += 0.30

    return {
        "company_risk_score": round(min(1.0, score), 3),
        "flags": flags,
        "has_company_profile": len(profile) >= 30,
    }
