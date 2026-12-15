"""Email domain extraction, syntax validation, and timeout-safe MX/DNS verification."""

from __future__ import annotations

import os
import re
import socket
from typing import Any, Callable

DOMAIN_REGEX = re.compile(
    r"^(?=.{1,253}$)(?!-)[a-z0-9-]{1,63}(?<!-)(\.(?!-)[a-z0-9-]{1,63}(?<!-))+$"
)


def extract_email_domain(email: str | None) -> str:
    """Extract normalized lowercase domain from an email address."""
    raw = (email or "").strip().lower()
    if "@" not in raw:
        return ""
    local, domain = raw.rsplit("@", 1)
    if not local or not domain:
        return ""
    return domain


def is_valid_domain_syntax(domain: str | None) -> bool:
    """Validate domain syntax against standard RFC hostname constraints."""
    cleaned = (domain or "").strip().lower().rstrip(".")
    return bool(DOMAIN_REGEX.match(cleaned))


def _default_dns_lookup(domain: str, timeout_seconds: float) -> tuple[bool, str]:
    """Perform timeout-bounded MX/A lookup via dnspython if installed, else socket."""
    if os.environ.get("JOBGUARD_DISABLE_LIVE_DNS", "False").lower() in ("1", "true", "yes"):
        return False, "UNAVAILABLE_OFFLINE"

    try:
        import dns.resolver  # type: ignore

        res = dns.resolver.Resolver()
        res.lifetime = timeout_seconds
        res.timeout = timeout_seconds
        answers = res.resolve(domain, "MX")
        return (len(answers) > 0), ("MX_FOUND" if len(answers) > 0 else "NO_MX_RECORDS")
    except ImportError:
        pass
    except Exception as exc:
        name = type(exc).__name__
        if "NXDOMAIN" in name or "NoAnswer" in name:
            return False, "NO_MX_RECORDS"
        return False, "UNAVAILABLE_TIMEOUT"

    prev_timeout = socket.getdefaulttimeout()
    try:
        socket.setdefaulttimeout(timeout_seconds)
        infos = socket.getaddrinfo(domain, None)
        return (len(infos) > 0), ("DNS_A_FOUND" if len(infos) > 0 else "NO_DNS_RECORDS")
    except (socket.timeout, TimeoutError, OSError):
        return False, "UNAVAILABLE_TIMEOUT"
    finally:
        socket.setdefaulttimeout(prev_timeout)


def verify_email_domain(
    email: str | None,
    timeout_seconds: float = 1.5,
    lookup_fn: Callable[[str, float], tuple[bool, str]] | None = None,
) -> dict[str, Any]:
    """Validate email syntax and optionally probe DNS/MX existence safely with timeout."""
    domain = extract_email_domain(email)
    syntax_valid = is_valid_domain_syntax(domain)
    if not syntax_valid:
        return {
            "domain": domain,
            "syntax_valid": False,
            "dns_resolvable": False,
            "dns_status": "INVALID_SYNTAX",
            "risk_penalty": 35.0,
        }

    probe = lookup_fn or _default_dns_lookup
    try:
        resolvable, status = probe(domain, timeout_seconds)
    except (TimeoutError, socket.timeout, OSError):
        resolvable, status = False, "UNAVAILABLE_TIMEOUT"

    if resolvable:
        penalty = 0.0
    elif status in ("NO_MX_RECORDS", "NO_DNS_RECORDS"):
        penalty = 25.0
    else:
        # Offline/timeout should be flagged softly without blocking or crashing
        penalty = 5.0

    return {
        "domain": domain,
        "syntax_valid": True,
        "dns_resolvable": resolvable,
        "dns_status": status,
        "risk_penalty": penalty,
    }
