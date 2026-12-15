"""Sandboxed non-executing URL inspector and optional pluggable threat-intel adapter."""

from __future__ import annotations

import ipaddress
import os
from typing import Any, Callable

from apps.security_checks.url.lexical import decompose_url

DISALLOWED_SCHEMES: frozenset[str] = frozenset({"javascript", "data", "vbscript", "file"})


class ThreatIntelAdapter:
    """Optional external URL reputation adapter (disabled when API keys are unset)."""

    def __init__(
        self,
        safe_browsing_key: str | None = None,
        virustotal_key: str | None = None,
        lookup_fn: Callable[[str, str, str], dict[str, Any]] | None = None,
    ) -> None:
        self.safe_browsing_key = (
            safe_browsing_key if safe_browsing_key is not None else os.environ.get("SAFE_BROWSING_API_KEY", "")
        ).strip()
        self.virustotal_key = (
            virustotal_key if virustotal_key is not None else os.environ.get("VIRUSTOTAL_API_KEY", "")
        ).strip()
        self._lookup_fn = lookup_fn

    def is_enabled(self) -> bool:
        return bool(self.safe_browsing_key or self.virustotal_key)

    def check_url(self, raw_url: str) -> dict[str, Any]:
        """Query configured threat-intel provider (never fetches target URL directly)."""
        if not self.is_enabled():
            return {
                "enabled": False,
                "status": "DISABLED",
                "malicious_hit": False,
                "provider": "",
                "details": {},
            }

        provider = "google_safe_browsing" if self.safe_browsing_key else "virustotal"
        key = self.safe_browsing_key or self.virustotal_key
        if self._lookup_fn is None:
            # No live external HTTP client is invoked unless explicitly supplied
            return {
                "enabled": True,
                "status": "NO_ADAPTER_CLIENT",
                "malicious_hit": False,
                "provider": provider,
                "details": {},
            }

        try:
            result = self._lookup_fn(provider, key, raw_url)
            hit = bool(result.get("malicious_hit", False))
            return {
                "enabled": True,
                "status": "MATCH" if hit else "CLEAN",
                "malicious_hit": hit,
                "provider": provider,
                "details": result,
            }
        except Exception as exc:
            return {
                "enabled": True,
                "status": "ERROR",
                "malicious_hit": False,
                "provider": provider,
                "details": {"error": str(exc)},
            }


def inspect_url_sandboxed(
    raw_url: str | None,
    threat_intel: ThreatIntelAdapter | None = None,
) -> dict[str, Any]:
    """Perform non-executing URL safety inspection with optional threat-intel enrichment."""
    raw = (raw_url or "").strip()
    lex = decompose_url(raw)
    scheme = lex["scheme"]
    host = lex["host"]

    flags: list[str] = []
    penalty = 0.0

    if scheme in DISALLOWED_SCHEMES:
        flags.append("UNSAFE_NON_HTTP_SCHEME")
        penalty += 50.0

    is_private_or_loopback = False
    if lex["is_ip_literal"]:
        try:
            ip_obj = ipaddress.ip_address(host.strip("[]"))
            is_private_or_loopback = ip_obj.is_private or ip_obj.is_loopback or ip_obj.is_link_local
        except ValueError:
            pass
    elif host in ("localhost", "127.0.0.1", "0.0.0.0"):
        is_private_or_loopback = True

    if is_private_or_loopback:
        flags.append("PRIVATE_OR_LOOPBACK_TARGET")
        penalty += 30.0

    adapter = threat_intel or ThreatIntelAdapter()
    ti_res = adapter.check_url(raw)
    if ti_res["malicious_hit"]:
        flags.append("THREAT_INTEL_MALICIOUS_HIT")
        penalty += 50.0

    return {
        "outbound_target_fetched": False,
        "scheme_safe": scheme not in DISALLOWED_SCHEMES,
        "is_private_or_loopback": is_private_or_loopback,
        "threat_intel": ti_res,
        "flags": sorted(set(flags)),
        "risk_penalty": min(75.0, round(penalty, 2)),
    }
