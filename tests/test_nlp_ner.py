"""Unit tests for Named Entity Recognition extractor."""

from preprocessing.ner import extract_entities


def test_extracts_org_money_gpe_and_person_entities() -> None:
    text = (
        "Northstar Security Labs LLC in Austin, TX is hiring a Backend Engineer paying $135,000/yr. "
        "Contact HR Manager Sarah Chen for interview scheduling."
    )
    res = extract_entities(text)
    assert res["missing_org"] is False
    assert any("Northstar Security Labs LLC" in org for org in res["entities"]["ORG"])
    assert any("135,000" in m for m in res["entities"]["MONEY"])
    assert any("Austin, TX" in g for g in res["entities"]["GPE"])
    assert "Sarah Chen" in res["entities"]["PERSON"]


def test_missing_org_and_empty_text_handled() -> None:
    empty = extract_entities("")
    assert empty["missing_org"] is True
    assert empty["counts"]["MONEY"] == 0

    vague = extract_entities("Earn $500 daily from home with zero skills!")
    assert vague["missing_org"] is True
    assert vague["counts"]["MONEY"] >= 1
