"""Unit tests for BERT vs DistilBERT vs ML benchmark script (Task #049)."""

from __future__ import annotations

import json
from pathlib import Path

from ml_models.dl.benchmark import run_dl_vs_ml_benchmark


def test_dl_vs_ml_benchmark_outputs_verifiable_reports(tmp_path: Path) -> None:
    x_train = [
        "URGENT wire transfer $150 registration fee for Telegram interview.",
        "Pay training deposit via gift card for guaranteed work from home income.",
        "Send SSN and bank login before immediate onboarding.",
        "Forward packages from home for guaranteed $5000 weekly check.",
        "Senior Backend Engineer building Django REST APIs and PostgreSQL migrations.",
        "Frontend Developer building React TypeScript dashboards and Vitest tests.",
        "Data Analyst writing SQL queries and Python ETL pipelines.",
        "DevOps Engineer managing Docker Compose and Kubernetes clusters.",
    ]
    y_train = [1, 1, 1, 1, 0, 0, 0, 0]
    x_val = [
        "Send $120 registration fee via wire transfer for Telegram interview.",
        "Backend Engineer building Python Django REST APIs and Postgres.",
    ]
    y_val = [1, 0]

    report = run_dl_vs_ml_benchmark(
        x_train, y_train, x_val, y_val, output_dir=tmp_path / "reports", random_state=42
    )

    models = [row["model"] for row in report["results"]]
    assert models == ["logistic_regression", "ml_ensemble", "distilbert", "bert_base"]

    json_file = Path(report["json_report"])
    md_file = Path(report["markdown_report"])
    assert json_file.exists() and md_file.exists()

    parsed = json.loads(json_file.read_text(encoding="utf-8"))
    assert len(parsed["results"]) == 4
    for row in parsed["results"]:
        assert row["p95_latency_ms"] >= 0.0
        assert row["artifact_bytes"] > 0

    md_text = md_file.read_text(encoding="utf-8")
    assert "| distilbert |" in md_text
    assert "| bert_base |" in md_text
