"""Company profile completeness, website URL, and LinkedIn pattern validation."""

from __future__ import annotations

import re
from typing import Any
from urllib.parse import urlparse

from apps.recruiters.models import Company, RecruiterProfile
from apps.recruiters.services.domain_verifier import is_valid_domain_syntax

LINKEDIN_URL_RE = re.compile(
    r"^https?://([a-z]{2,3}\.)?linkedin\.com/(company|in)/[a-zA-Z0-9._%-]+/?$",
    re.IGNORECASE,
)


def is_valid_http_url(url: str | None) -> bool:
    """Validate HTTP(S) URL structure with a valid domain host without network calls."""
    raw = (url or "").strip()
    if not raw:
        return False
    parsed = urlparse(raw)
    if parsed.scheme not in ("http", "https"):
        return False
    return is_valid_domain_syntax(parsed.hostname)


def is_valid_linkedin_url(url: str | None) -> bool:
    """Check whether URL matches standard LinkedIn company or recruiter profile path."""
    raw = (url or "").strip()
    return bool(raw and LINKEDIN_URL_RE.match(raw))


def validate_company_info(profile: RecruiterProfile) -> dict[str, Any]:
    """Produce structured validation checklist for a recruiter's company profile."""
    company: Company | None = profile.company
    website_ok = bool(company and is_valid_http_url(company.website_url))
    linkedin_ok = is_valid_linkedin_url(profile.linkedin_url)
    industry_ok = bool(company and len(company.industry.strip()) >= 2)
    registration_ok = bool(company and len(company.registration_number.strip()) >= 3)
    bio_ok = bool(company and len(company.bio.strip()) >= 20)

    checklist = [
        {
            "check": "valid_website_url",
            "passed": website_ok,
            "detail": "Valid HTTP(S) corporate website provided." if website_ok else "Missing or invalid website URL.",
        },
        {
            "check": "valid_linkedin_url",
            "passed": linkedin_ok,
            "detail": "Valid LinkedIn profile/company URL." if linkedin_ok else "Missing or malformed LinkedIn URL.",
        },
        {
            "check": "industry_specified",
            "passed": industry_ok,
            "detail": "Industry classification specified." if industry_ok else "Industry field missing.",
        },
        {
            "check": "registration_number_present",
            "passed": registration_ok,
            "detail": "Business registration ID provided." if registration_ok else "Registration ID missing.",
        },
        {
            "check": "company_bio_present",
            "passed": bio_ok,
            "detail": "Company description meets minimum length." if bio_ok else "Company bio missing or too short.",
        },
    ]

    passed_count = sum(1 for item in checklist if item["passed"])
    completeness_score = round((passed_count / len(checklist)) * 100.0, 2)
    flags = [f"FAILED_{item['check'].upper()}" for item in checklist if not item["passed"]]
    risk_penalty = round((len(checklist) - passed_count) * 6.0, 2)

    return {
        "checklist": checklist,
        "completeness_score": completeness_score,
        "flags": flags,
        "risk_penalty": risk_penalty,
    }
