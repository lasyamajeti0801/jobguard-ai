"""Unit tests for ContextualTextAnalyzer inference service (Task #044)."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from ml_models.dl.distilbert import train_distilbert_classifier
from ml_models.dl.inference import ContextualTextAnalyzer
from ml_models.dl.trainer import TransformerTrainerConfig


def test_contextual_analyzer_graceful_fallback_when_weights_missing(tmp_path: Path) -> None:
    ContextualTextAnalyzer.reset_instance()
    analyzer = ContextualTextAnalyzer.get_instance(artifact_path=tmp_path / "missing.joblib")
    res = analyzer.analyze("URGENT wire transfer $100 registration fee for Telegram interview.")

    assert res["fraud_probability"] is None
    assert res["reduced_modality_coverage"] is True
    assert res["backend"] == "unavailable"
    assert len(res["token_attentions"]) > 0
    ContextualTextAnalyzer.reset_instance()


def test_contextual_analyzer_singleton_thread_safety_and_loaded_inference(tmp_path: Path) -> None:
    x_train = [
        "Pay registration fee via wire transfer for Telegram interview.",
        "Forward packages from home for guaranteed weekly income.",
        "Senior Backend Engineer building Django REST APIs.",
        "Data Analyst writing SQL and Python ETL scripts.",
    ]
    y_train = [1, 1, 0, 0]
    cfg = TransformerTrainerConfig(max_length=64, epochs=5, learning_rate=0.4, use_huggingface=False)
    res = train_distilbert_classifier(x_train, y_train, x_train, y_train, config=cfg)
    ckpt = res["model"].save(tmp_path / "distilbert.joblib")

    ContextualTextAnalyzer.reset_instance()
    with ThreadPoolExecutor(max_workers=4) as pool:
        instances = list(pool.map(lambda _: ContextualTextAnalyzer.get_instance(ckpt), range(4)))
    assert all(inst is instances[0] for inst in instances)

    out = instances[0].analyze(x_train[0])
    assert out["reduced_modality_coverage"] is False
    assert isinstance(out["fraud_probability"], float)
    assert 0.0 <= out["fraud_probability"] <= 1.0
    assert len(out["token_attentions"]) > 0
    ContextualTextAnalyzer.reset_instance()
