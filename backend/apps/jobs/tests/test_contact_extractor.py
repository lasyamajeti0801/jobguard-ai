"""Unit tests for suspicious keyword and contact info extractor."""

from apps.jobs.analyzers.contact_extractor import extract_contacts_and_keywords, mask_pii_text


def test_extracts_obfuscated_email_telegram_and_risk_keywords() -> None:
    text = (
        "Contact hr_lead [at] protonmail [dot] com or message Telegram @fast_hr_hire. "
        "Send a registration fee via wire transfer or gift card."
    )
    res = extract_contacts_and_keywords(text)
    assert "OBFUSCATED_CONTACT_PATTERN" in res["flags"]
    assert "OFF_PLATFORM_MESSAGING_CONTACT" in res["flags"]
    assert "HIGH_RISK_KEYWORDS_PRESENT" in res["flags"]
    assert "@fast_hr_hire" in res["telegram_handles"]
    assert "h***@protonmail.com" in res["emails_masked"]
    assert "wire transfer" in res["matched_keywords"]
    assert res["contact_risk_score"] >= 0.75


def test_mask_pii_text_redacts_email_and_phone() -> None:
    masked = mask_pii_text("Email alice.smith@corp.com or call +1-555-867-5309 today.")
    assert "alice.smith@corp.com" not in masked
    assert "5309" not in masked
    assert "a***@corp.com" in masked
