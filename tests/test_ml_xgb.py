"""Unit tests for XGBoost gradient boosted classifier."""

from ml_models.classifiers.xgboost_classifier import compute_scale_pos_weight, train_xgboost
from ml_models.train_ml import TrainingConfig


def test_xgboost_trains_with_imbalance_weight_and_logs_metrics() -> None:
    x_train = [
        "Pay $150 registration fee via wire transfer for Telegram interview.",
        "URGENT hiring! Earn $5000 weekly from home via western union deposit.",
        "Forward packages from home, guaranteed income, send SSN and bank login.",
        "Senior Backend Engineer building Django REST APIs and PostgreSQL migrations.",
        "Frontend Developer building accessible React TypeScript UI components.",
        "Data Scientist training Scikit-learn fraud detection pipelines.",
        "Site Reliability Engineer managing Docker containers and Postgres backups.",
        "QA Automation Engineer writing Playwright and Pytest integration suites.",
        "Cloud Architect managing AWS Kubernetes deployments and monitoring.",
    ]
    y_train = [1, 1, 1, 0, 0, 0, 0, 0, 0]
    assert compute_scale_pos_weight(y_train) == 2.0

    x_val = [
        "Send processing fee via wire transfer for immediate Telegram interview.",
        "Python Engineer maintaining Django APIs and unit test coverage.",
    ]
    y_val = [1, 0]

    res = train_xgboost(
        x_train,
        y_train,
        x_val,
        y_val,
        config=TrainingConfig(random_state=42, max_features=300),
        n_estimators=40,
    )
    assert res["scale_pos_weight"] == 2.0
    assert res["metrics"]["pr_auc"] == 1.0
    assert len(res["feature_importances"]) > 0
