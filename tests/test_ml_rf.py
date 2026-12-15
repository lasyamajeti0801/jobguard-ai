"""Unit tests for Random Forest classifier and latency target."""

import time

from ml_models.classifiers.random_forest import train_random_forest
from ml_models.train_ml import TrainingConfig


def test_random_forest_trains_exports_importances_and_meets_latency() -> None:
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

    res = train_random_forest(
        x_train,
        y_train,
        x_val,
        y_val,
        config=TrainingConfig(random_state=42, max_features=300),
        n_estimators=80,
    )
    assert res["metrics"]["pr_auc"] == 1.0
    assert len(res["feature_importances"]) > 0

    pipeline = res["pipeline"]
    batch = x_val * 10
    t0 = time.perf_counter()
    probs = pipeline.predict_proba(batch)[:, 1]
    per_sample_ms = ((time.perf_counter() - t0) / len(batch)) * 1000.0
    assert len(probs) == len(batch)
    assert per_sample_ms < 50.0, f"RF latency {per_sample_ms:.2f}ms/sample exceeded 50ms"
