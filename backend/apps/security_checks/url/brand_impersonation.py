"""Brand impersonation detector for subdomains and URL paths."""

from __future__ import annotations

import re
from typing import Any

from apps.recruiters.services.consistency import registrable_root
from apps.security_checks.url.lexical import decompose_url
from apps.security_checks.url.similarity import PROTECTED_BRAND_DOMAINS


def detect_brand_impersonation(
    raw_url: str | None,
    declared_company_name: str | None = "",
    expected_domain: str | None = "",
) -> dict[str, Any]:
    """Detect protected or declared brand keywords embedded in non-official subdomains or paths."""
    lex = decompose_url(raw_url)
    host = lex["host"]
    path = (lex["path"] or "").lower()
    root = registrable_root(host)
    subdomain_part = host[: -len(root)].rstrip(".") if root and host.endswith(root) else ""

    brand_map: dict[str, str] = {
        domain.split(".", 1)[0]: domain for domain in PROTECTED_BRAND_DOMAINS
    }
    if declared_company_name:
        tokens = [t for t in re.findall(r"[a-z0-9]+", declared_company_name.lower()) if len(t) >= 4]
        if tokens and expected_domain:
            brand_map.setdefault(tokens[0], registrable_root(expected_domain))

    impersonated = ""
    location = "NONE"
    explanation = ""

    for brand, official_domain in brand_map.items():
        if root == official_domain:
            continue
        pattern = re.compile(rf"(?:^|[^a-z0-9]){re.escape(brand)}(?:$|[^a-z0-9])", re.IGNORECASE)
        if subdomain_part and pattern.search(subdomain_part):
            impersonated = brand
            location = "SUBDOMAIN"
            explanation = (
                f"Subdomain '{subdomain_part}' references brand '{brand}', "
                f"but registrable domain is '{root}' instead of '{official_domain}'."
            )
            break
        if path and pattern.search(path):
            impersonated = brand
            location = "PATH"
            explanation = (
                f"URL path '{path}' references brand '{brand}' on unrelated domain '{root}' "
                f"(official domain: '{official_domain}')."
            )
            break

    flags = ["BRAND_IMPERSONATION_IN_URL"] if impersonated else []
    return {
        "impersonated_brand": impersonated,
        "mismatch_location": location,
        "explanation": explanation,
        "flags": flags,
        "risk_penalty": 35.0 if impersonated else 0.0,
    }
