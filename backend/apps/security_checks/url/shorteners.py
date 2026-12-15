"""Catalog and static detector for opaque URL shortener links."""

from __future__ import annotations

from typing import Any

from apps.security_checks.url.lexical import decompose_url

URL_SHORTENER_DOMAINS: frozenset[str] = frozenset(
    {
        "bit.ly",
        "tinyurl.com",
        "t.co",
        "rb.gy",
        "is.gd",
        "cutt.ly",
        "ow.ly",
        "shorturl.at",
        "goo.gl",
        "rebrand.ly",
        "buff.ly",
        "tiny.cc",
        "v.gd",
        "t.ly",
        "lnkd.in",
        "cli.re",
        "s.id",
    }
)


def detect_url_shortener(raw_url: str | None) -> dict[str, Any]:
    """Flag opaque URL shortener domains statically without following redirects."""
    lex = decompose_url(raw_url)
    host = lex["host"]
    normalized = host[4:] if host.startswith("www.") else host
    is_shortener = normalized in URL_SHORTENER_DOMAINS

    flags = ["OPAQUE_URL_SHORTENER"] if is_shortener else []
    return {
        "host": normalized,
        "is_shortener": is_shortener,
        "flags": flags,
        "risk_penalty": 28.0 if is_shortener else 0.0,
    }
