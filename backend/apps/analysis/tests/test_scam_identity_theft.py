"""Unit tests for identity theft and PII solicitation detector (Task #077)."""

from apps.analysis.scam_detectors.identity_theft import detect_identity_theft_scam


def test_identity_theft_triggers_high_severity_alert() -> None:
    scam = detect_identity_theft_scam(
        "Prior to screening, upload your social security number and a driver's license selfie or passport scan."
    )
    assert scam["detected"] is True
    assert scam["category"] == "IDENTITY_THEFT_ATTEMPT"
    assert scam["severity"] == "HIGH"
    assert len(scam["matches"]) >= 2

    safe = detect_identity_theft_scam(
        "Standard I-9 employment eligibility verification occurs after a formal offer is accepted."
    )
    assert safe["detected"] is False
    assert safe["severity"] == "NONE"
