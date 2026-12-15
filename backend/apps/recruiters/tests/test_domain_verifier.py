"""Unit tests for email domain syntax and timeout-safe MX/DNS verification."""

from apps.recruiters.services.domain_verifier import (
    extract_email_domain,
    is_valid_domain_syntax,
    verify_email_domain,
)


def test_domain_syntax_and_extraction() -> None:
    assert extract_email_domain("HR@NorthstarLabs.IO ") == "northstarlabs.io"
    assert extract_email_domain("not-an-email") == ""
    assert is_valid_domain_syntax("northstarlabs.io") is True
    assert is_valid_domain_syntax("-bad.com") is False
    assert is_valid_domain_syntax("localhost") is False


def test_verify_email_domain_handles_success_missing_mx_and_timeout() -> None:
    ok = verify_email_domain(
        "hr@northstarlabs.io",
        lookup_fn=lambda domain, timeout: (True, "MX_FOUND"),
    )
    assert ok["syntax_valid"] is True
    assert ok["dns_resolvable"] is True
    assert ok["risk_penalty"] == 0.0

    no_mx = verify_email_domain(
        "hr@ghost-domain.example",
        lookup_fn=lambda domain, timeout: (False, "NO_MX_RECORDS"),
    )
    assert no_mx["dns_resolvable"] is False
    assert no_mx["risk_penalty"] == 25.0

    def _timeout_probe(domain: str, timeout: float) -> tuple[bool, str]:
        raise TimeoutError("DNS timeout")

    timed_out = verify_email_domain("hr@slow-domain.example", timeout_seconds=0.1, lookup_fn=_timeout_probe)
    assert timed_out["syntax_valid"] is True
    assert timed_out["dns_status"] == "UNAVAILABLE_TIMEOUT"
    assert timed_out["risk_penalty"] == 5.0
