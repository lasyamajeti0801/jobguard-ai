"""HTTPS transport security and non-standard port indicator checks."""

from __future__ import annotations

import re
from typing import Any

from apps.security_checks.url.lexical import decompose_url

SENSITIVE_PATH_RE = re.compile(
    r"/(login|signin|sign-in|apply|verify|bank|payment|onboarding|register)\b",
    re.IGNORECASE,
)


def check_transport_security(raw_url: str | None) -> dict[str, Any]:
    """Evaluate scheme (HTTPS vs HTTP), non-standard ports, and insecure submission paths."""
    lex = decompose_url(raw_url)
    scheme = lex["scheme"]
    port = lex["port"]
    path = lex["path"]

    is_https = scheme == "https"
    non_standard_port = port is not None and port not in (80, 443)
    sensitive_path = bool(SENSITIVE_PATH_RE.search(path))
    insecure_submission = (not is_https) and sensitive_path

    flags: list[str] = []
    penalty = 0.0
    if not is_https:
        flags.append("NON_HTTPS_LINK")
        penalty += 20.0
    if insecure_submission:
        flags.append("INSECURE_CREDENTIAL_OR_APPLICATION_LINK")
        penalty += 15.0
    if non_standard_port:
        flags.append("NON_STANDARD_PORT")
        penalty += 15.0

    return {
        "scheme": scheme,
        "is_https": is_https,
        "port": port,
        "non_standard_port": non_standard_port,
        "insecure_submission": insecure_submission,
        "flags": flags,
        "risk_penalty": min(50.0, round(penalty, 2)),
    }
