"""Unit tests for the transformer tokenized dataset pipeline (Task #041)."""

from __future__ import annotations

import pytest

from ml_models.dl.dataset import (
    CLS_TOKEN_ID,
    PAD_TOKEN_ID,
    SEP_TOKEN_ID,
    JobPostingTokenizedDataset,
    JobTextInput,
    TransformerDatasetConfig,
    build_job_sequence_text,
)


def test_build_job_sequence_text_concatenates_clean_sections() -> None:
    item = JobTextInput(
        title="<b>Data Analyst</b>",
        company_profile="FinTech Corp",
        description="Analyze SQL metrics and Python ETL pipelines.",
        requirements="3+ years Python experience.",
        label=0,
    )
    text = build_job_sequence_text(item)
    assert "Title: data analyst" in text
    assert "Company: fintech corp" in text
    assert "Description: analyze sql metrics" in text
    assert "Requirements: 3+ years python" in text


def test_tokenized_dataset_enforces_max_length_truncation_and_label_alignment() -> None:
    long_desc = " ".join(["urgent wire fee"] * 300)
    items = [
        JobTextInput(title="Fraud Scam", description=long_desc, label=1),
        JobTextInput(title="Backend Engineer", description="Build Django APIs.", label=0),
    ]
    cfg = TransformerDatasetConfig(max_length=512, use_huggingface=False)
    ds = JobPostingTokenizedDataset(items, config=cfg)

    assert len(ds) == 2
    first = ds[0]
    second = ds[1]
    assert len(first["input_ids"]) == 512
    assert len(first["attention_mask"]) == 512
    assert first["input_ids"][0] == CLS_TOKEN_ID
    assert first["input_ids"][-1] == SEP_TOKEN_ID
    assert int(first["attention_mask"].sum()) == 512
    assert first["labels"] == 1

    assert len(second["input_ids"]) == 512
    assert second["input_ids"][-1] == PAD_TOKEN_ID
    assert int(second["attention_mask"].sum()) < 512
    assert second["labels"] == 0

    # Deterministic re-encoding check
    ds_repeat = JobPostingTokenizedDataset(items, config=cfg)
    assert (ds[0]["input_ids"] == ds_repeat[0]["input_ids"]).all()


def test_dataset_rejects_mismatched_labels_and_invalid_max_length() -> None:
    with pytest.raises(ValueError):
        TransformerDatasetConfig(max_length=4)

    with pytest.raises(ValueError):
        JobPostingTokenizedDataset(["Job A", "Job B"], labels=[1])
