"""Unit tests for calibrated Support Vector Machine classifier."""

from pathlib import Path

import numpy as np

from ml_models.classifiers.svm_classifier import train_svm
from ml_models.train_ml import TrainingConfig, load_model_artifact, save_model_artifact


def test_calibrated_svm_outputs_probabilities_and_persists(tmp_path: Path) -> None:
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

    res = train_svm(
        x_train,
        y_train,
        x_val,
        y_val,
        config=TrainingConfig(random_state=42, max_features=300),
        cv=3,
    )
    assert res["metrics"]["pr_auc"] == 1.0

    saved = save_model_artifact(res["pipeline"], tmp_path / "svm.joblib")
    loaded = load_model_artifact(saved)
    probs = loaded.predict_proba(x_val)[:, 1]
    assert np.all((probs >= 0.0) & (probs <= 1.0))
    assert probs[0] > probs[1]
