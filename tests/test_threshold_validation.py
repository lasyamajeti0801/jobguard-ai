"""Unit tests for evaluation-dataset threshold validation script (Task #094)."""

import json
from pathlib import Path

from experiments.validate_thresholds import validate_thresholds_on_predictions


def test_threshold_validation_confirms_monotonic_fraud_rate_and_exports_reports(tmp_path: Path) -> None:
    scores = [5.0, 12.0, 18.0, 25.0, 35.0, 48.0, 55.0, 65.0, 75.0, 88.0, 94.0, 98.0]
    y_true = [0, 0, 0, 0, 1, 0, 1, 1, 1, 1, 1, 1]

    res = validate_thresholds_on_predictions(scores, y_true, output_dir=tmp_path)
    assert res["monotonic_fraud_rate"] is True
    assert len(res["bands"]) == 5
    assert len(res["cutoff_metrics"]) == 4

    json_path = Path(res["artifacts"]["json"])
    md_path = Path(res["artifacts"]["markdown"])
    assert json_path.exists() and md_path.exists()
    loaded = json.loads(json_path.read_text(encoding="utf-8"))
    assert loaded["monotonic_fraud_rate"] is True
    assert "VERY_HIGH_RISK" in md_path.read_text(encoding="utf-8")
