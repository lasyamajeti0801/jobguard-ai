"""Unit tests for BERT-Base fine-tuning pipeline (Task #043)."""

from __future__ import annotations

import json
from pathlib import Path

from ml_models.dl.bert import BertFraudClassifier, train_bert_classifier
from ml_models.dl.trainer import BaseTransformerClassifier, TransformerTrainerConfig


def test_bert_trainer_shares_interface_and_saves_reproducible_artifacts(tmp_path: Path) -> None:
    x_train = [
        "URGENT wire transfer $200 onboarding fee for WhatsApp interview.",
        "Pay software license fee via crypto before remote data entry start.",
        "Forward parcels from home and send bank routing number today.",
        "Guaranteed $6000 weekly check cashing job, no experience needed.",
        "Backend Engineer building Python Django REST APIs and Postgres.",
        "Frontend Developer implementing React TypeScript UI and Vitest suites.",
        "ML Engineer training scikit-learn and PyTorch classification models.",
        "Cloud Engineer maintaining Docker Compose and GitHub Actions CI.",
    ]
    y_train = [1, 1, 1, 1, 0, 0, 0, 0]
    x_val = [
        "Send registration fee via wire transfer for immediate WhatsApp interview.",
        "Python Django Engineer building PostgreSQL APIs and unit tests.",
    ]
    y_val = [1, 0]

    cfg = TransformerTrainerConfig(
        model_name="bert-base-uncased",
        max_length=128,
        epochs=6,
        hidden_dim=96,
        learning_rate=0.4,
        random_state=42,
        use_huggingface=False,
    )
    res1 = train_bert_classifier(x_train, y_train, x_val, y_val, config=cfg, output_dir=tmp_path / "run1")
    res2 = train_bert_classifier(x_train, y_train, x_val, y_val, config=cfg, output_dir=tmp_path / "run2")

    assert isinstance(res1["model"], BaseTransformerClassifier)
    assert isinstance(res1["model"], BertFraudClassifier)
    assert res1["metrics"] == res2["metrics"]

    metrics_file = Path(res1["artifacts"]["metrics"])
    assert metrics_file.exists()
    payload = json.loads(metrics_file.read_text(encoding="utf-8"))
    assert payload["architecture"] == "bert-base-uncased"
    assert len(payload["epoch_history"]) == 6
    probs = res1["model"].predict_proba(x_val)[:, 1]
    assert probs[0] > probs[1]
