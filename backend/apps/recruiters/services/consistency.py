"""Company website and recruiter work-email domain consistency checker."""

from __future__ import annotations

from typing import Any
from urllib.parse import urlparse

from apps.recruiters.services.domain_verifier import extract_email_domain

SECOND_LEVEL_TLDS = {
    "co.uk",
    "org.uk",
    "ac.uk",
    "co.in",
    "com.au",
    "co.jp",
    "com.br",
    "co.za",
}


def extract_website_domain(website_url: str | None) -> str:
    """Extract normalized hostname from a website URL without making HTTP calls."""
    raw = (website_url or "").strip().lower()
    if not raw:
        return ""
    candidate = raw if "://" in raw else f"https://{raw}"
    parsed = urlparse(candidate)
    host = (parsed.hostname or "").strip().lower().rstrip(".")
    if host.startswith("www."):
        host = host[4:]
    return host


def registrable_root(domain: str | None) -> str:
    """Reduce a hostname to its registrable root domain (handling common 2-level ccTLDs)."""
    cleaned = (domain or "").strip().lower().rstrip(".")
    if cleaned.startswith("www."):
        cleaned = cleaned[4:]
    parts = [p for p in cleaned.split(".") if p]
    if len(parts) <= 2:
        return ".".join(parts)
    tail_two = ".".join(parts[-2:])
    if tail_two in SECOND_LEVEL_TLDS and len(parts) >= 3:
        return ".".join(parts[-3:])
    return tail_two


def check_company_domain_consistency(
    work_email: str | None,
    official_domain: str | None = "",
    website_url: str | None = "",
) -> dict[str, Any]:
    """Compare recruiter work email domain against declared company official/website domain."""
    email_domain = extract_email_domain(work_email)
    declared = (official_domain or "").strip().lower() or extract_website_domain(website_url)
    email_root = registrable_root(email_domain)
    company_root = registrable_root(declared)

    flags: list[str] = []
    if not email_domain or not company_root:
        flags.append("MISSING_DOMAIN_FOR_CONSISTENCY")
        return {
            "matches": False,
            "email_domain": email_domain,
            "company_domain": company_root,
            "flags": flags,
            "risk_penalty": 15.0,
        }

    matches = email_root == company_root
    if not matches:
        flags.append("COMPANY_EMAIL_DOMAIN_MISMATCH")
    return {
        "matches": matches,
        "email_domain": email_domain,
        "company_domain": company_root,
        "flags": flags,
        "risk_penalty": 0.0 if matches else 35.0,
    }
