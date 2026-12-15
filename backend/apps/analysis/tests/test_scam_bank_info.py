"""Unit tests for bank account, routing, and check-cashing scam detector (Task #078)."""

from apps.analysis.scam_detectors.bank_info import detect_bank_info_scam


def test_check_cashing_and_bank_phishing_detection() -> None:
    check_scam = detect_bank_info_scam(
        "We will email a check: perform mobile check deposit, buy equipment from our vendor, and send back the remaining balance."
    )
    assert check_scam["detected"] is True
    assert check_scam["category"] == "BANK_AND_CHECK_SCAM"
    assert check_scam["severity"] == "HIGH"

    bank_phish = detect_bank_info_scam(
        "Enter your online banking credentials and verify your credit card for payroll verification."
    )
    assert bank_phish["detected"] is True
    assert bank_phish["severity"] == "HIGH"

    safe = detect_bank_info_scam(
        "Bi-weekly direct deposit is configured through our secure ADP payroll portal during Week 1 onboarding."
    )
    assert safe["detected"] is False
    assert safe["score"] == 0.0
