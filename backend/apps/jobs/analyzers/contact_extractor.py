"""Suspicious keyword, obfuscated contact info extractor, and PII masking utilities."""

from __future__ import annotations

import re
from typing import Any

EMAIL_RE = re.compile(r"\b[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}\b")
OBFUSCATED_EMAIL_RE = re.compile(
    r"\b([a-zA-Z0-9._%+-]+)\s*(?:\[at\]|\(at\)|@)\s*([a-zA-Z0-9.-]+)\s*(?:\[dot\]|\(dot\)|\.)\s*([a-zA-Z]{2,})\b",
    re.IGNORECASE,
)
PHONE_RE = re.compile(r"(?:\+?\d{1,3}[\s.-]?)?(?:\(?\d{3}\)?[\s.-]?)\d{3}[\s.-]?\d{4}")
TELEGRAM_RE = re.compile(r"(?:t\.me/|telegram(?:\s+at|\s*[:@])\s*@?)([a-zA-Z0-9_]{4,32})", re.IGNORECASE)
URL_RE = re.compile(r"https?://[^\s<>\"']+", re.IGNORECASE)

HIGH_RISK_KEYWORDS = (
    "wire transfer",
    "western union",
    "moneygram",
    "gift card",
    "bitcoin",
    "cryptocurrency",
    "usdt",
    "whatsapp interview",
    "telegram interview",
    "google hangouts",
    "check deposit",
    "bank routing",
    "ssn",
    "passport copy",
    "registration fee",
)


def mask_email(email: str) -> str:
    """Mask local part of an email address for safe logging."""
    if "@" not in email:
        return "***"
    local, domain = email.split("@", 1)
    prefix = local[:1] if local else "*"
    return f"{prefix}***@{domain}"


def mask_pii_text(text: str) -> str:
    """Redact emails and phone numbers from free-form text prior to logging."""
    masked = EMAIL_RE.sub(lambda m: mask_email(m.group(0)), text or "")
    masked = PHONE_RE.sub("***-***-****", masked)
    return masked


def extract_contacts_and_keywords(text: str) -> dict[str, Any]:
    """Extract contact channels (including obfuscated emails) and high-risk keywords."""
    raw = text or ""
    emails: set[str] = {m.lower() for m in EMAIL_RE.findall(raw)}
    obfuscated_found = False
    for local, host, tld in OBFUSCATED_EMAIL_RE.findall(raw):
        reconstructed = f"{local}@{host}.{tld}".lower()
        if reconstructed not in emails:
            obfuscated_found = True
            emails.add(reconstructed)
    if re.search(r"\[at\]|\(at\)|\[dot\]|\(dot\)", raw, re.IGNORECASE):
        obfuscated_found = True

    phones = sorted({m.strip() for m in PHONE_RE.findall(raw)})
    telegram_handles = sorted({f"@{h}" for h in TELEGRAM_RE.findall(raw)})
    urls = sorted(set(URL_RE.findall(raw)))

    lower_raw = raw.lower()
    matched_keywords = [kw for kw in HIGH_RISK_KEYWORDS if kw in lower_raw]

    flags: list[str] = []
    score = 0.0
    if obfuscated_found:
        flags.append("OBFUSCATED_CONTACT_PATTERN")
        score += 0.25
    if telegram_handles or "whatsapp" in lower_raw:
        flags.append("OFF_PLATFORM_MESSAGING_CONTACT")
        score += 0.25
    if matched_keywords:
        flags.append("HIGH_RISK_KEYWORDS_PRESENT")
        score += min(0.60, 0.20 * len(matched_keywords))

    return {
        "contact_risk_score": round(min(1.0, score), 3),
        "flags": flags,
        "emails_masked": sorted(mask_email(e) for e in emails),
        "phone_count": len(phones),
        "telegram_handles": telegram_handles,
        "urls": urls,
        "matched_keywords": matched_keywords,
    }
