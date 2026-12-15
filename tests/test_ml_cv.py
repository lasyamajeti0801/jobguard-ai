"""Unit tests for stratified K-fold cross-validation runner."""

import json
from pathlib import Path

from ml_models.cross_validation import run_stratified_cv
from ml_models.train_ml import TrainingConfig


def test_stratified_cv_generates_json_and_markdown_reports(tmp_path: Path) -> None:
    texts = [
        "Pay $150 registration fee via wire transfer for Telegram interview.",
        "URGENT hiring! Earn $5000 weekly from home via western union deposit.",
        "Forward packages from home, guaranteed income, send SSN and bank login.",
        "Complete check cashing task and buy vendor gift card immediately.",
        "Send refundable training fee via crypto deposit for WhatsApp interview.",
        "Senior Backend Engineer building Django REST APIs and PostgreSQL migrations.",
        "Frontend Developer building accessible React TypeScript UI components.",
        "Data Scientist training Scikit-learn fraud detection pipelines.",
        "Site Reliability Engineer managing Docker containers and Postgres backups.",
        "QA Automation Engineer writing Playwright and Pytest integration suites.",
    ]
    labels = [1, 1, 1, 1, 1, 0, 0, 0, 0, 0]

    json_out = tmp_path / "cv.json"
    md_out = tmp_path / "cv.md"
    res = run_stratified_cv(
        texts,
        labels,
        model_names=("logreg", "rf", "svm", "xgb"),
        n_splits=3,
        config=TrainingConfig(random_state=42, max_features=200),
        json_path=json_out,
        md_path=md_out,
    )
    assert res["n_splits"] == 3
    assert set(res["models"].keys()) == {"logreg", "rf", "svm", "xgb"}
    assert json_out.exists()
    assert md_out.exists()
    parsed = json.loads(json_out.read_text(encoding="utf-8"))
    assert "pr_auc" in parsed["models"]["logreg"]["summary"]
    assert "Stratified 3-Fold" in md_out.read_text(encoding="utf-8")
