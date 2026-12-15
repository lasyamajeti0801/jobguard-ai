"""Suspicious TLD, punycode IDN homograph, hyphenation, and subdomain pattern detector."""

from __future__ import annotations

import re
from typing import Any

from apps.security_checks.url.lexical import decompose_url

HIGH_ABUSE_TLDS: frozenset[str] = frozenset(
    {"xyz", "top", "tk", "ml", "ga", "cf", "gq", "click", "zip", "mov", "work", "loan", "buzz", "cfd"}
)
NUMERIC_SPOOF_RE = re.compile(r"[a-z]+[01357][a-z]*|\b\d{4,}\b", re.IGNORECASE)


def detect_suspicious_domain_patterns(raw_url: str | None) -> dict[str, Any]:
    """Inspect host/TLD lexical signals for abuse TLDs, punycode, hyphens, and subdomain depth."""
    lex = decompose_url(raw_url)
    host = lex["host"]
    tld = lex["tld"]
    subdomain_count = lex["subdomain_count"]
    labels = [part for part in host.split(".") if part]

    flags: list[str] = []
    penalty = 0.0

    if tld in HIGH_ABUSE_TLDS:
        flags.append("HIGH_ABUSE_TLD")
        penalty += 22.0

    if any(label.startswith("xn--") for label in labels):
        flags.append("PUNYCODE_IDN_HOMOGRAPH")
        penalty += 30.0

    if subdomain_count >= 3:
        flags.append("EXCESSIVE_SUBDOMAINS")
        penalty += 18.0

    hyphen_count = host.count("-")
    if hyphen_count >= 3:
        flags.append("EXCESSIVE_HOST_HYPHENS")
        penalty += 15.0

    registrable_label = labels[-2] if len(labels) >= 2 else host
    if registrable_label and NUMERIC_SPOOF_RE.search(registrable_label):
        flags.append("NUMERIC_DOMAIN_SPOOFING")
        penalty += 18.0

    return {
        "host": host,
        "tld": tld,
        "subdomain_count": subdomain_count,
        "hyphen_count": hyphen_count,
        "flags": sorted(set(flags)),
        "risk_penalty": min(65.0, round(penalty, 2)),
    }
