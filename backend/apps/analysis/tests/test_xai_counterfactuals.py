"""Unit tests for counterfactual explanation generator (Task #088)."""

from apps.analysis.xai.counterfactuals import generate_counterfactuals


def test_counterfactuals_return_one_to_three_actionable_statements() -> None:
    cfs = generate_counterfactuals(
        88.0,
        [
            "ADVANCE_PAYMENT_REQUEST",
            "OPAQUE_URL_SHORTENER",
            "CORPORATE_CLAIM_FREE_WEBMAIL",
            "URGENT_RECRUITMENT",
        ],
    )
    assert 1 <= len(cfs) <= 3
    assert cfs[0]["flag"] == "ADVANCE_PAYMENT_REQUEST"
    assert cfs[0]["projected_score"] < 88.0
    assert cfs[-1]["projected_score"] < cfs[0]["projected_score"]

    # Fallback counterfactual when flagged without specific catalog code
    generic = generate_counterfactuals(55.0, ["CUSTOM_ANOMALY"])
    assert len(generic) == 1

    # Low risk yields no counterfactual changes needed
    assert generate_counterfactuals(10.0, []) == []
