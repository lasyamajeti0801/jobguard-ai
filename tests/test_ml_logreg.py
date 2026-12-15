"""Unit tests for Logistic Regression baseline classifier."""

from ml_models.classifiers.logistic_regression import train_logistic_regression
from ml_models.train_ml import TrainingConfig


def test_logistic_regression_trains_logs_metrics_and_extracts_coefficients() -> None:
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

    res = train_logistic_regression(
        x_train,
        y_train,
        x_val,
        y_val,
        config=TrainingConfig(random_state=42, max_features=300),
    )
    metrics = res["metrics"]
    assert set(["accuracy", "precision", "recall", "f1", "roc_auc", "pr_auc", "confusion_matrix"]).issubset(
        metrics.keys()
    )
    assert metrics["pr_auc"] == 1.0
    assert len(res["top_coefficients"]["fraud_drivers"]) > 0
    assert len(res["top_coefficients"]["legit_drivers"]) > 0
