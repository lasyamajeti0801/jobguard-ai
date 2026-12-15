"""Unit tests for fake internship and pay-to-train offer detector (Task #075)."""

from apps.analysis.scam_detectors.fake_internship import detect_fake_internship_scam


def test_paid_certificate_internship_and_campus_ambassador_traps() -> None:
    scam = detect_fake_internship_scam(
        "Summer Internship: pay $49 internship registration fee and certificate issuance fee after unpaid tasks."
    )
    assert scam["detected"] is True
    assert scam["category"] == "FAKE_INTERNSHIP"
    assert scam["severity"] == "HIGH"

    ambassador = detect_fake_internship_scam(
        "Campus ambassador role: refer 10 students and sell courses to unlock completion perks."
    )
    assert ambassador["detected"] is True

    legit = detect_fake_internship_scam(
        "Paid Software Engineering Internship ($35/hr) with mentorship from staff engineers and free onboarding."
    )
    assert legit["detected"] is False
    assert legit["score"] == 0.0
