"""Unit tests for Chi2 / Mutual Info / SelectFromModel feature selection."""

import json
from pathlib import Path

from ml_models.feature_selection import run_feature_selection_study
from ml_models.train_ml import TrainingConfig


def test_feature_selection_study_runs_and_saves_json(tmp_path: Path) -> None:
    x_train = [
        "Pay $150 registration fee via wire transfer for Telegram interview.",
        "URGENT hiring! Earn $5000 weekly from home via western union deposit.",
        "Forward packages from home, guaranteed income, send SSN and bank login.",
        "Complete check cashing task and buy vendor gift card immediately.",
        "Senior Backend Engineer building Django REST APIs and PostgreSQL migrations.",
        "Frontend Developer building accessible React TypeScript UI components.",
        "Data Scientist training Scikit-learn fraud detection pipelines.",
        "Site Reliability Engineer managing Docker containers and Postgres backups.",
    ]
    y_train = [1, 1, 1, 1, 0, 0, 0, 0]
    x_val = [
        "Send processing fee via wire transfer for immediate Telegram interview.",
        "Python Engineer maintaining Django APIs and unit test coverage.",
    ]
    y_val = [1, 0]

    out_file = tmp_path / "fs_results.json"
    results = run_feature_selection_study(
        x_train,
        y_train,
        x_val,
        y_val,
        k_values=(10, 30, "all"),
        method="chi2",
        config=TrainingConfig(random_state=42, max_features=200),
        output_path=out_file,
    )
    assert len(results) == 4
    assert out_file.exists()
    loaded = json.loads(out_file.read_text(encoding="utf-8"))
    assert len(loaded) == 4
    assert all("pr_auc" in entry["metrics"] for entry in loaded)
