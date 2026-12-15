"""Unit tests for ensemble weight sensitivity and calibration study (Task #096)."""

import json
from pathlib import Path

from experiments.weight_sensitivity import run_weight_sensitivity_study


def test_weight_sensitivity_study_ranks_optimal_weights_and_saves_json(tmp_path: Path) -> None:
    matrix = [
        {"nlp_heuristic": 0.90, "ml_ensemble": 0.92, "bert_contextual": 0.88, "recruiter_risk": 0.80, "url_phishing": 0.85},
        {"nlp_heuristic": 0.75, "ml_ensemble": 0.85, "bert_contextual": 0.82, "recruiter_risk": 0.70, "url_phishing": 0.78},
        {"nlp_heuristic": 0.85, "ml_ensemble": 0.88, "bert_contextual": 0.79, "recruiter_risk": 0.65, "url_phishing": 0.82},
        {"nlp_heuristic": 0.10, "ml_ensemble": 0.08, "bert_contextual": 0.12, "recruiter_risk": 0.15, "url_phishing": 0.05},
        {"nlp_heuristic": 0.25, "ml_ensemble": 0.15, "bert_contextual": 0.18, "recruiter_risk": 0.20, "url_phishing": 0.10},
        {"nlp_heuristic": 0.12, "ml_ensemble": 0.11, "bert_contextual": 0.14, "recruiter_risk": 0.10, "url_phishing": 0.09},
    ]
    y_val = [1, 1, 1, 0, 0, 0]

    res = run_weight_sensitivity_study(
        matrix, y_val, grid_levels=(0.1, 0.3), output_dir=tmp_path, max_candidates=25
    )
    assert res["evaluated_combinations"] == 25
    assert abs(sum(res["best_weights"].values()) - 1.0) < 1e-2
    assert res["best_metrics"]["pr_auc"] == 1.0

    json_path = Path(res["artifacts"]["json"])
    md_path = Path(res["artifacts"]["markdown"])
    assert json_path.exists() and md_path.exists()
    data = json.loads(json_path.read_text(encoding="utf-8"))
    assert len(data["top_trials"]) == 10
