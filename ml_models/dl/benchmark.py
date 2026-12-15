"""Unified BERT vs DistilBERT vs traditional ML benchmark runner and report exporter."""

from __future__ import annotations

import json
from pathlib import Path
import time
from typing import Any, Sequence

import joblib
import numpy as np

from ml_models.classifiers.logistic_regression import train_logistic_regression
from ml_models.dl.bert import BertFraudClassifier
from ml_models.dl.distilbert import DistilBertFraudClassifier
from ml_models.dl.trainer import TransformerTrainerConfig
from ml_models.ensemble import train_ml_ensemble
from ml_models.metrics import compute_classification_metrics
from ml_models.train_ml import TrainingConfig


def _measure_p95_latency_ms(predict_fn: Any, texts: Sequence[str]) -> float:
    latencies: list[float] = []
    for text in texts:
        start = time.perf_counter()
        predict_fn([text])
        latencies.append((time.perf_counter() - start) * 1000.0)
    if not latencies:
        return 0.0
    return round(float(np.percentile(latencies, 95)), 3)


def _artifact_bytes(obj: Any, tmp_file: Path) -> int:
    tmp_file.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(obj, tmp_file)
    size = tmp_file.stat().st_size
    tmp_file.unlink(missing_ok=True)
    return int(size)


def run_dl_vs_ml_benchmark(
    X_train: Sequence[str],
    y_train: Sequence[int],
    X_val: Sequence[str],
    y_val: Sequence[int],
    output_dir: str | Path = "reports",
    random_state: int = 42,
) -> dict[str, Any]:
    """Train and benchmark LogReg, WeightedMLEnsemble, DistilBERT, and BERT."""
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    ml_cfg = TrainingConfig(random_state=random_state, max_features=400)
    logreg_res = train_logistic_regression(X_train, y_train, X_val, y_val, config=ml_cfg)
    ens_res = train_ml_ensemble(X_train, y_train, X_val, y_val, config=ml_cfg)

    distil_cfg = TransformerTrainerConfig(
        model_name="distilbert-base-uncased",
        max_length=128,
        epochs=6,
        hidden_dim=64,
        learning_rate=0.35,
        random_state=random_state,
        use_huggingface=False,
    )
    distil = DistilBertFraudClassifier(config=distil_cfg).fit(X_train, y_train, X_val, y_val)

    bert_cfg = TransformerTrainerConfig(
        model_name="bert-base-uncased",
        max_length=128,
        epochs=6,
        hidden_dim=96,
        learning_rate=0.35,
        random_state=random_state,
        use_huggingface=False,
    )
    bert = BertFraudClassifier(config=bert_cfg).fit(X_train, y_train, X_val, y_val)

    candidates: list[tuple[str, Any, dict[str, Any]]] = [
        ("logistic_regression", logreg_res["pipeline"], logreg_res["metrics"]),
        ("ml_ensemble", ens_res["ensemble"], ens_res["ensemble_metrics"]),
        (
            "distilbert",
            distil,
            compute_classification_metrics(y_val, distil.predict_proba(X_val)[:, 1]),
        ),
        (
            "bert_base",
            bert,
            compute_classification_metrics(y_val, bert.predict_proba(X_val)[:, 1]),
        ),
    ]

    rows: list[dict[str, Any]] = []
    for name, model_obj, metrics in candidates:
        rows.append(
            {
                "model": name,
                "accuracy": metrics["accuracy"],
                "precision": metrics["precision"],
                "recall": metrics["recall"],
                "f1": metrics["f1"],
                "roc_auc": metrics["roc_auc"],
                "pr_auc": metrics["pr_auc"],
                "p95_latency_ms": _measure_p95_latency_ms(model_obj.predict_proba, X_val),
                "artifact_bytes": _artifact_bytes(model_obj, out / f".tmp_{name}.joblib"),
            }
        )

    json_path = out / "dl_vs_ml_benchmark.json"
    md_path = out / "dl_vs_ml_benchmark.md"
    json_path.write_text(json.dumps({"results": rows}, indent=2), encoding="utf-8")

    md_lines = [
        "# DL vs ML Model Comparison Report",
        "",
        "| Model | Accuracy | Precision | Recall | F1 | ROC-AUC | PR-AUC | p95 Latency (ms) | Artifact (bytes) |",
        "| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for r in rows:
        md_lines.append(
            f"| {r['model']} | {r['accuracy']:.4f} | {r['precision']:.4f} | {r['recall']:.4f} | "
            f"{r['f1']:.4f} | {r['roc_auc']:.4f} | {r['pr_auc']:.4f} | {r['p95_latency_ms']:.3f} | {r['artifact_bytes']} |"
        )
    md_lines.append("")
    md_path.write_text("\n".join(md_lines), encoding="utf-8")

    return {
        "results": rows,
        "json_report": str(json_path),
        "markdown_report": str(md_path),
    }
