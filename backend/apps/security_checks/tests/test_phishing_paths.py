"""Unit tests for phishing path and executable download link indicators."""

from apps.security_checks.url.phishing_paths import detect_malicious_link_indicators


def test_credential_trap_paths_and_executable_downloads() -> None:
    trap = detect_malicious_link_indicators("https://portal.example.com/verify-bank/step1")
    assert "CREDENTIAL_TRAP_PATH" in trap["flags"]
    assert "/verify-bank" in trap["matched_paths"]
    assert trap["risk_penalty"] == 30.0

    exe = detect_malicious_link_indicators("https://cdn.example.com/files/OfferLetter.exe")
    assert "EXECUTABLE_OR_ARCHIVE_DOWNLOAD" in exe["flags"]
    assert exe["dangerous_extension"] == ".exe"
    assert exe["risk_penalty"] == 40.0

    apk = detect_malicious_link_indicators("https://hr-portal.example.com/whatsapp-hr/app.apk")
    assert len(apk["flags"]) == 2
    assert apk["risk_penalty"] == 65.0

    clean = detect_malicious_link_indicators("https://careers.northstarlabs.io/jobs/senior-python")
    assert clean["flags"] == []
    assert clean["risk_penalty"] == 0.0
