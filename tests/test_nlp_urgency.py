"""Unit tests for urgency and artificial scarcity detector."""

from preprocessing.urgency import detect_urgency


def test_detects_urgency_spans_with_exact_offsets() -> None:
    text = "Only 2 slots left! Respond immediately within 2 hours for immediate start."
    res = detect_urgency(text)
    assert res["urgency_score"] >= 0.8
    assert len(res["matches"]) >= 3
    for item in res["matches"]:
        assert text[item["start"] : item["end"]] == item["text"]


def test_normal_application_window_has_zero_urgency() -> None:
    text = "Applications are reviewed on a rolling basis over the next four weeks."
    res = detect_urgency(text)
    assert res["urgency_score"] == 0.0
    assert res["matches"] == []
