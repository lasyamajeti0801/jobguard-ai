"""Pure static lexical URL decomposition (zero outbound network requests)."""

from __future__ import annotations

from collections import Counter
import ipaddress
import math
import re
from typing import Any
from urllib.parse import parse_qs, urlparse

SCHEME_PREFIX_RE = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*:")


def shannon_entropy(text: str) -> float:
    """Compute Shannon entropy in bits per character."""
    if not text:
        return 0.0
    counts = Counter(text)
    length = float(len(text))
    entropy = -sum((c / length) * math.log2(c / length) for c in counts.values())
    return round(entropy, 4)


def is_ip_literal(host: str) -> bool:
    """Return True when host is an IPv4 or IPv6 literal address."""
    cleaned = host.strip("[]")
    if not cleaned:
        return False
    try:
        ipaddress.ip_address(cleaned)
        return True
    except ValueError:
        return False


def decompose_url(raw_url: str | None) -> dict[str, Any]:
    """Decompose a URL into scheme, host, TLD, depth, query params, @ traps, and entropy."""
    raw = (raw_url or "").strip()
    has_scheme = bool(SCHEME_PREFIX_RE.match(raw))
    candidate = raw if has_scheme else f"http://{raw}" if raw else ""
    parsed = urlparse(candidate)

    scheme = (parsed.scheme or "").lower()
    netloc = (parsed.netloc or "").lower()
    host = (parsed.hostname or "").lower().rstrip(".")
    try:
        port = parsed.port
    except ValueError:
        port = None
    has_at_trap = "@" in netloc or "@" in raw.split("?", 1)[0]
    ip_host = is_ip_literal(host)

    labels = [part for part in host.split(".") if part] if host and not ip_host else []
    tld = labels[-1] if len(labels) >= 2 else ""
    subdomain_count = max(0, len(labels) - 2)

    path_segments = [seg for seg in (parsed.path or "").split("/") if seg]
    query_params = parse_qs(parsed.query, keep_blank_values=True)

    flags: list[str] = []
    if ip_host:
        flags.append("IP_LITERAL_HOST")
    if has_at_trap:
        flags.append("AT_SIGN_CREDENTIAL_TRAP")
    if len(raw) > 120:
        flags.append("EXCESSIVE_URL_LENGTH")
    host_entropy = shannon_entropy(host)
    if host_entropy >= 3.8 and len(host) >= 16:
        flags.append("HIGH_HOST_ENTROPY")

    return {
        "raw_url": raw,
        "scheme": scheme,
        "host": host,
        "port": port,
        "tld": tld,
        "subdomain_count": subdomain_count,
        "path": parsed.path or "",
        "path_depth": len(path_segments),
        "query_keys": sorted(query_params.keys()),
        "query_param_count": len(query_params),
        "url_length": len(raw),
        "is_ip_literal": ip_host,
        "has_at_trap": has_at_trap,
        "host_entropy": host_entropy,
        "url_entropy": shannon_entropy(raw),
        "flags": flags,
    }
