"""Unit tests for static lexical URL decomposition."""

from apps.security_checks.url.lexical import decompose_url, shannon_entropy


def test_lexical_decomposition_extracts_structure_and_traps() -> None:
    clean = decompose_url("https://careers.northstarlabs.io/jobs/backend-eng?ref=portal")
    assert clean["scheme"] == "https"
    assert clean["host"] == "careers.northstarlabs.io"
    assert clean["tld"] == "io"
    assert clean["subdomain_count"] == 1
    assert clean["path_depth"] == 2
    assert clean["query_keys"] == ["ref"]
    assert clean["is_ip_literal"] is False
    assert clean["has_at_trap"] is False
    assert clean["flags"] == []

    trap = decompose_url("http://microsoft.com@192.168.10.22:8080/login/verify?next=1")
    assert trap["is_ip_literal"] is True
    assert trap["has_at_trap"] is True
    assert trap["port"] == 8080
    assert "IP_LITERAL_HOST" in trap["flags"]
    assert "AT_SIGN_CREDENTIAL_TRAP" in trap["flags"]
    assert shannon_entropy("aaaa") == 0.0
