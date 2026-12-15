"""Unit tests for DistilBERT fine-tuning pipeline (Task #042)."""

from __future__ import annotations

from pathlib import Path

from ml_models.dl.distilbert import DistilBertFraudClassifier, train_distilbert_classifier
from ml_models.dl.trainer import TransformerTrainerConfig


def test_distilbert_smoke_training_logs_epochs_and_persists(tmp_path: Path) -> None:
    x_train = [
        "URGENT wire transfer $150 registration fee for Telegram interview.",
        "Pay training deposit via gift card for guaranteed work from home income.",
        "Send SSN and bank routing login before immediate onboarding.",
        "Earn $4000/week reshipping packages with no experience required.",
        "Senior Backend Engineer building Django REST APIs and PostgreSQL services.",
        "Frontend Engineer developing React TypeScript dashboards and unit tests.",
        "Data Analyst writing SQL queries and Python ETL pipelines.",
        "DevOps Engineer managing Kubernetes clusters and Terraform modules.",
    ]
    y_train = [1, 1, 1, 1, 0, 0, 0, 0]
    x_val = [
        "Pay $100 registration fee via wire transfer for immediate Telegram interview.",
        "Software Engineer building Django backend APIs with PostgreSQL.",
    ]
    y_val = [1, 0]

    cfg = TransformerTrainerConfig(
        model_name="distilbert-base-uncased",
        max_length=128,
        epochs=6,
        learning_rate=0.4,
        use_huggingface=False,
    )
    res = train_distilbert_classifier(x_train, y_train, x_val, y_val, config=cfg)

    assert len(res["epoch_history"]) == 6
    assert "train_loss" in res["epoch_history"][0]
    assert "val_loss" in res["epoch_history"][0]
    assert "val_f1" in res["epoch_history"][0]
    assert res["epoch_history"][-1]["train_loss"] < res["epoch_history"][0]["train_loss"]

    model: DistilBertFraudClassifier = res["model"]
    saved = model.save(tmp_path / "distilbert.joblib")
    loaded = DistilBertFraudClassifier.load(saved)
    probs = loaded.predict_proba(x_val)[:, 1]
    assert probs[0] > probs[1]
    assert 0.0 <= probs[0] <= 1.0
