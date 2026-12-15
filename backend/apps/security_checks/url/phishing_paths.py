"""Phishing path and executable/credential-trap download indicator detector."""

from __future__ import annotations

import re
from typing import Any

from apps.security_checks.url.lexical import decompose_url

CREDENTIAL_TRAP_PATH_RE = re.compile(
    r"/(verify-bank|claim-offer|whatsapp-hr|telegram-hr|confirm-ssn|wallet-connect|pay-registration|bank-login)\b",
    re.IGNORECASE,
)
DANGEROUS_EXTENSIONS: tuple[str, ...] = (
    ".exe",
    ".apk",
    ".bat",
    ".cmd",
    ".msi",
    ".scr",
    ".ps1",
    ".vbs",
    ".zip",
    ".rar",
    ".iso",
)


def detect_malicious_link_indicators(raw_url: str | None) -> dict[str, Any]:
    """Flag deceptive credential-harvesting paths and executable/archive download links."""
    lex = decompose_url(raw_url)
    path = (lex["path"] or "").lower()

    matched_paths = [m.group(0) for m in CREDENTIAL_TRAP_PATH_RE.finditer(path)]
    dangerous_ext = next((ext for ext in DANGEROUS_EXTENSIONS if path.endswith(ext)), "")

    flags: list[str] = []
    penalty = 0.0
    if matched_paths:
        flags.append("CREDENTIAL_TRAP_PATH")
        penalty += 30.0
    if dangerous_ext:
        flags.append("EXECUTABLE_OR_ARCHIVE_DOWNLOAD")
        penalty += 40.0

    return {
        "path": lex["path"],
        "matched_paths": matched_paths,
        "dangerous_extension": dangerous_ext,
        "flags": flags,
        "risk_penalty": min(65.0, round(penalty, 2)),
    }
