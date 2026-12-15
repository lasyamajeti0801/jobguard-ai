"""Unit tests for suspicious recruiter contact pattern analyzer."""

from apps.recruiters.services.contact_patterns import analyze_recruiter_contact_patterns


def test_suspicious_contact_patterns_positive_and_negative_fixtures() -> None:
    bad = analyze_recruiter_contact_patterns(
        phone_number="+44 7700 900123",
        contact_notes="DM me on Telegram or WhatsApp only via Google Voice.",
        declared_location="New York, USA",
    )
    assert "MESSAGING_APP_CONTACT" in bad["flags"]
    assert "ANONYMOUS_VOIP_CONTACT" in bad["flags"]
    assert "OFF_PLATFORM_REDIRECT" in bad["flags"]
    assert "PHONE_LOCATION_COUNTRY_MISMATCH" in bad["flags"]
    assert bad["risk_penalty"] == 60.0

    clean = analyze_recruiter_contact_patterns(
        phone_number="+1-415-555-0142",
        contact_notes="Schedule interview via corporate greenhouse portal.",
        declared_location="San Francisco, USA",
    )
    assert clean["flags"] == []
    assert clean["indicators"] == []
    assert clean["risk_penalty"] == 0.0
