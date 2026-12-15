"""Disposable email provider blocklist and corporate-claim webmail risk classifier."""

from __future__ import annotations

from typing import Any

from apps.recruiters.services.domain_verifier import extract_email_domain

DISPOSABLE_EMAIL_DOMAINS: frozenset[str] = frozenset(
    {
        "mailinator.com",
        "guerrillamail.com",
        "guerrillamailblock.com",
        "sharklasers.com",
        "10minutemail.com",
        "tempmail.com",
        "temp-mail.org",
        "yopmail.com",
        "throwawaymail.com",
        "trashmail.com",
        "getnada.com",
        "dispostable.com",
        "fakeinbox.com",
        "mintemail.com",
        "maildrop.cc",
    }
)

FREE_WEBMAIL_DOMAINS: frozenset[str] = frozenset(
    {
        "gmail.com",
        "googlemail.com",
        "yahoo.com",
        "ymail.com",
        "outlook.com",
        "hotmail.com",
        "live.com",
        "aol.com",
        "icloud.com",
        "proton.me",
        "protonmail.com",
        "gmx.com",
        "mail.com",
        "yandex.com",
    }
)


def classify_recruiter_email(
    email: str | None,
    claimed_company: str | None = "",
) -> dict[str, Any]:
    """Detect disposable or free webmail recruiter addresses and assign deterministic penalties."""
    domain = extract_email_domain(email)
    is_disposable = domain in DISPOSABLE_EMAIL_DOMAINS
    is_free_webmail = domain in FREE_WEBMAIL_DOMAINS
    has_company_claim = bool((claimed_company or "").strip())

    flags: list[str] = []
    penalty = 0.0
    if is_disposable:
        flags.append("DISPOSABLE_EMAIL_DOMAIN")
        penalty = 50.0
    elif is_free_webmail:
        flags.append("FREE_WEBMAIL_RECRUITER")
        penalty = 20.0
        if has_company_claim:
            flags.append("CORPORATE_CLAIM_FREE_WEBMAIL")
            penalty = 30.0

    return {
        "domain": domain,
        "is_disposable": is_disposable,
        "is_free_webmail": is_free_webmail,
        "corporate_claim_warning": is_free_webmail and has_company_claim,
        "flags": flags,
        "risk_penalty": penalty,
    }
