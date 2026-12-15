"""Static open-redirect and nested query-parameter URL risk analyzer."""

from __future__ import annotations

import re
from typing import Any
from urllib.parse import parse_qs, unquote, urlparse

from apps.recruiters.services.consistency import registrable_root

REDIRECT_PARAM_KEYS: frozenset[str] = frozenset(
    {
        "redirect",
        "redirect_uri",
        "redirect_url",
        "next",
        "url",
        "target",
        "dest",
        "destination",
        "return",
        "return_to",
        "continue",
        "goto",
        "redir",
    }
)
NESTED_URL_RE = re.compile(r"^(https?://|//)", re.IGNORECASE)


def analyze_redirect_risk(raw_url: str | None) -> dict[str, Any]:
    """Inspect query parameters for chained external redirect targets statically."""
    raw = (raw_url or "").strip()
    candidate = raw if "://" in raw else f"http://{raw}" if raw else ""
    parsed = urlparse(candidate)
    base_root = registrable_root(parsed.hostname or "")
    params = parse_qs(parsed.query, keep_blank_values=True)

    nested_targets: list[dict[str, str]] = []
    flags: list[str] = []
    penalty = 0.0

    for key, values in params.items():
        key_lower = key.lower()
        for val in values:
            decoded = unquote(unquote(val)).strip()
            if NESTED_URL_RE.match(decoded):
                target_parsed = urlparse(decoded if "://" in decoded else f"https:{decoded}")
                target_root = registrable_root(target_parsed.hostname or "")
                is_external = bool(target_root and target_root != base_root)
                nested_targets.append(
                    {
                        "param": key,
                        "target": decoded,
                        "target_domain": target_root,
                        "external": str(is_external).lower(),
                    }
                )
                if is_external:
                    flags.append("CHAINED_EXTERNAL_REDIRECT")
                    penalty += 30.0
                elif key_lower in REDIRECT_PARAM_KEYS:
                    flags.append("REDIRECT_PARAMETER_PRESENT")
                    penalty += 10.0
            elif key_lower in REDIRECT_PARAM_KEYS and any(
                hint in decoded.lower() for hint in ("http://", "https://", ".xyz", ".tk")
            ):
                flags.append("CHAINED_EXTERNAL_REDIRECT")
                penalty += 30.0

    if len(nested_targets) >= 2:
        flags.append("MULTI_HOP_REDIRECT_CHAIN")
        penalty += 15.0

    return {
        "nested_targets": nested_targets,
        "flags": sorted(set(flags)),
        "risk_penalty": min(55.0, round(penalty, 2)),
    }
