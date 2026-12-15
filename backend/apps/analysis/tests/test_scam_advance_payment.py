"""Unit tests for advance payment and fee request detector (Task #071)."""

from apps.analysis.scam_detectors.advance_payment import detect_advance_payment_scam


def test_advance_payment_high_recall_and_span_offsets() -> None:
    fixtures = [
        "Pay a $150 refundable registration fee via wire transfer to begin.",
        "Candidates must cover visa processing fee using Western Union or USDT crypto wallet.",
        "Submit equipment deposit via Apple gift card before laptop shipment.",
    ]
    for sample in fixtures:
        res = detect_advance_payment_scam(sample)
        assert res["detected"] is True
        assert res["category"] == "ADVANCE_PAYMENT_REQUEST"
        assert len(res["matches"]) >= 1
        first = res["matches"][0]
        assert sample[first["start"] : first["end"]] == first["matched_text"]

    safe = detect_advance_payment_scam(
        "Senior Backend Engineer. Note: we never ask for payment and there is no registration fee."
    )
    assert safe["detected"] is False
    assert safe["score"] == 0.0
