"""Unit tests for stratified hyperparameter tuning workflow."""

import json
from pathlib import Path

from ml_models.train_ml import TrainingConfig
from ml_models.tuning import tune_classifier


def test_tune_classifier_grid_and_saves_cv_table(tmp_path: Path) -> None:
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

    out = tmp_path / "tuning.json"
    res = tune_classifier(
        "logreg",
        x_train,
        y_train,
        param_grid={"classifier__alpha": [0.5, 2.0]},
        cv=3,
        config=TrainingConfig(random_state=42, max_features=200),
        output_path=out,
    )
    assert res["summary"]["best_score"] > 0.8
    assert out.exists()
    persisted = json.loads(out.read_text(encoding="utf-8"))
    assert len(persisted["cv_results"]) == 2
