"""Unit tests for leakage-free class imbalance handling comparison."""

from ml_models.imbalance import compare_imbalance_strategies
from ml_models.train_ml import TrainingConfig


def test_imbalance_comparison_keeps_validation_split_untouched() -> None:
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
        "Security Engineer auditing JWT authentication and RBAC policies.",
        "Database Administrator tuning PostgreSQL query indexes and replication.",
        "Product Designer building accessible responsive enterprise workflows.",
    ]
    y_train = [1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0]
    x_val = [
        "Send refundable processing fee via wire transfer for Telegram interview.",
        "Backend Engineer developing Django APIs and unit tests.",
        "Mobile Engineer optimizing React performance and tests.",
    ]
    y_val = [1, 0, 0]

    results = compare_imbalance_strategies(
        x_train,
        y_train,
        x_val,
        y_val,
        config=TrainingConfig(random_state=42, max_features=250),
    )
    assert set(results.keys()) == {"unweighted", "class_weight_balanced", "smote_train_only"}
    for entry in results.values():
        assert entry["val_sample_count"] == 3
        assert "pr_auc" in entry["metrics"]
