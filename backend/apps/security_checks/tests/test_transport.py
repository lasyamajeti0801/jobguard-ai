"""Unit tests for HTTPS and transport security indicator check."""

from apps.security_checks.url.transport import check_transport_security


def test_https_and_non_standard_port_penalties() -> None:
    clean = check_transport_security("https://careers.northstarlabs.io/apply")
    assert clean["is_https"] is True
    assert clean["flags"] == []
    assert clean["risk_penalty"] == 0.0

    insecure_apply = check_transport_security("http://fake-jobs.example.com/login/apply")
    assert insecure_apply["is_https"] is False
    assert insecure_apply["insecure_submission"] is True
    assert "NON_HTTPS_LINK" in insecure_apply["flags"]
    assert "INSECURE_CREDENTIAL_OR_APPLICATION_LINK" in insecure_apply["flags"]
    assert insecure_apply["risk_penalty"] == 35.0

    odd_port = check_transport_security("https://jobs.example.com:8443/offer")
    assert odd_port["non_standard_port"] is True
    assert "NON_STANDARD_PORT" in odd_port["flags"]
    assert odd_port["risk_penalty"] == 15.0
