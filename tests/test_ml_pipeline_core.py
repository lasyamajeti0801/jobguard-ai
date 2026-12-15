"""Unit tests for modular Scikit-learn training pipeline core."""

from pathlib import Path

from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression

from ml_models.train_ml import (
    TrainingConfig,
    load_model_artifact,
    save_model_artifact,
    train_and_evaluate,
)


def _sample_dataset() -> tuple[list[str], list[int], list[str], list[int]]:
    x_train = [
        "Pay $150 registration fee via wire transfer for immediate remote job.",
        "URGENT!! Telegram interview only! Earn $500/day, send bank routing info.",
        "Deposit this check and buy equipment from our vendor via gift card.",
        "Forward packages from home, guaranteed income overnight, no skills needed.",
        "Senior Backend Engineer building Django REST APIs and PostgreSQL schemas.",
        "Data Analyst creating SQL dashboards and quarterly business reports.",
        "Frontend Engineer implementing accessible React TypeScript interfaces.",
        "DevOps Engineer managing Docker containers and GitHub Actions CI.",
    ]
    y_train = [1, 1, 1, 1, 0, 0, 0, 0]
    x_val = [
        "Send refundable processing fee via western union for Telegram interview.",
        "Staff Python Developer writing unit tests and scalable backend services.",
    ]
    y_val = [1, 0]
    return x_train, y_train, x_val, y_val


def test_training_pipeline_reproducible_and_persists_artifact(tmp_path: Path) -> None:
    x_train, y_train, x_val, y_val = _sample_dataset()
    cfg = TrainingConfig(random_state=42, max_features=300)

    r1 = train_and_evaluate(LogisticRegression(random_state=cfg.random_state), x_train, y_train, x_val, y_val, cfg)
    r2 = train_and_evaluate(LogisticRegression(random_state=cfg.random_state), x_train, y_train, x_val, y_val, cfg)

    assert r1["metrics"] == r2["metrics"]
    assert r1["metrics"]["pr_auc"] == 1.0
    assert r1["metrics"]["roc_auc"] == 1.0

    saved = save_model_artifact(r1["pipeline"], tmp_path / "model.joblib")
    loaded = load_model_artifact(saved)
    probs = loaded.predict_proba(x_val)[:, 1]
    assert probs[0] > probs[1]


def test_metrics_handle_single_class_gracefully() -> None:
    x_train, y_train, x_val, _ = _sample_dataset()
    res = train_and_evaluate(DummyClassifier(strategy="most_frequent"), x_train, y_train, x_val, [0, 0])
    assert res["metrics"]["roc_auc"] == 0.0
