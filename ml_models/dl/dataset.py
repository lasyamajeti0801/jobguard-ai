"""Tokenized dataset pipeline for transformer-based recruitment fraud classification."""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import re
from typing import Any, Sequence

import numpy as np

from preprocessing.cleaner import clean_text

CLS_TOKEN_ID = 101
SEP_TOKEN_ID = 102
PAD_TOKEN_ID = 0
UNK_TOKEN_ID = 100
TOKEN_PATTERN = re.compile(r"[a-z0-9]+|[^\w\s]")


@dataclass(frozen=True)
class JobTextInput:
    """Structured job posting text fields aligned with an optional binary fraud label."""

    title: str = ""
    company_profile: str = ""
    description: str = ""
    requirements: str = ""
    label: int | None = None


@dataclass(frozen=True)
class TransformerDatasetConfig:
    """Configuration controlling sequence formatting and deterministic tokenization."""

    model_name: str = "distilbert-base-uncased"
    max_length: int = 512
    vocab_size: int = 30522
    use_huggingface: bool = True

    def __post_init__(self) -> None:
        if self.max_length < 8 or self.max_length > 512:
            raise ValueError("max_length must be between 8 and 512.")
        if self.vocab_size <= 1000:
            raise ValueError("vocab_size must exceed reserved special token IDs (>1000).")


def build_job_sequence_text(item: JobTextInput | dict[str, Any] | str) -> str:
    """Concatenate title, company profile, description, and requirements consistently."""
    if isinstance(item, str):
        return clean_text(item)
    if isinstance(item, dict):
        title = str(item.get("title", "") or "")
        company_profile = str(item.get("company_profile", "") or "")
        description = str(item.get("description", "") or "")
        requirements = str(item.get("requirements", "") or "")
    else:
        title = item.title
        company_profile = item.company_profile
        description = item.description
        requirements = item.requirements

    sections = [
        f"Title: {clean_text(title)}" if title.strip() else "",
        f"Company: {clean_text(company_profile)}" if company_profile.strip() else "",
        f"Description: {clean_text(description)}" if description.strip() else "",
        f"Requirements: {clean_text(requirements)}" if requirements.strip() else "",
    ]
    joined = " | ".join(part for part in sections if part)
    return joined or "[EMPTY]"


class DeterministicWordPieceTokenizer:
    """Offline-safe deterministic tokenizer matching BERT/DistilBERT special token layout."""

    def __init__(self, vocab_size: int = 30522) -> None:
        self.vocab_size = vocab_size
        self.reserved_offset = 1000

    def tokenize(self, text: str) -> list[str]:
        return TOKEN_PATTERN.findall(clean_text(text).lower())

    def token_to_id(self, token: str) -> int:
        if not token:
            return UNK_TOKEN_ID
        digest = hashlib.blake2b(token.encode("utf-8"), digest_size=8).digest()
        value = int.from_bytes(digest, "big")
        span = self.vocab_size - self.reserved_offset
        return self.reserved_offset + (value % span)

    def encode(
        self,
        text: str,
        max_length: int = 512,
        padding: bool = True,
        truncation: bool = True,
    ) -> dict[str, list[int]]:
        tokens = self.tokenize(text)
        max_content = max_length - 2
        if truncation and len(tokens) > max_content:
            tokens = tokens[:max_content]

        token_ids = [CLS_TOKEN_ID] + [self.token_to_id(tok) for tok in tokens] + [SEP_TOKEN_ID]
        attention_mask = [1] * len(token_ids)
        token_type_ids = [0] * len(token_ids)

        if padding and len(token_ids) < max_length:
            pad_len = max_length - len(token_ids)
            token_ids.extend([PAD_TOKEN_ID] * pad_len)
            attention_mask.extend([0] * pad_len)
            token_type_ids.extend([0] * pad_len)

        return {
            "input_ids": token_ids,
            "attention_mask": attention_mask,
            "token_type_ids": token_type_ids,
        }


def load_tokenizer(config: TransformerDatasetConfig) -> tuple[Any, str]:
    """Load HuggingFace AutoTokenizer when available locally, otherwise use deterministic fallback."""
    if config.use_huggingface:
        try:
            from transformers import AutoTokenizer  # type: ignore

            tokenizer = AutoTokenizer.from_pretrained(config.model_name, local_files_only=True)
            return tokenizer, "huggingface"
        except Exception:
            pass
    return DeterministicWordPieceTokenizer(vocab_size=config.vocab_size), "deterministic_fallback"


class JobPostingTokenizedDataset:
    """Dataset converting job postings into fixed-length token IDs, attention masks, and labels."""

    def __init__(
        self,
        items: Sequence[JobTextInput | dict[str, Any] | str],
        labels: Sequence[int] | None = None,
        config: TransformerDatasetConfig | None = None,
    ) -> None:
        self.config = config or TransformerDatasetConfig()
        self.texts: list[str] = [build_job_sequence_text(item) for item in items]

        resolved_labels: list[int] | None = None
        if labels is not None:
            if len(labels) != len(items):
                raise ValueError("labels length must match items length.")
            resolved_labels = [int(y) for y in labels]
        elif items and all(isinstance(x, JobTextInput) and x.label is not None for x in items):
            resolved_labels = [int(x.label) for x in items if isinstance(x, JobTextInput) and x.label is not None]
        elif items and all(isinstance(x, dict) and x.get("label") is not None for x in items):
            resolved_labels = [int(x["label"]) for x in items if isinstance(x, dict)]

        self.labels = resolved_labels
        self.tokenizer, self.tokenizer_backend = load_tokenizer(self.config)
        self.encodings = [self._encode_one(text) for text in self.texts]

    def _encode_one(self, text: str) -> dict[str, list[int]]:
        if self.tokenizer_backend == "huggingface":
            encoded = self.tokenizer(
                text,
                max_length=self.config.max_length,
                padding="max_length",
                truncation=True,
                return_token_type_ids=True,
            )
            return {
                "input_ids": list(encoded["input_ids"]),
                "attention_mask": list(encoded["attention_mask"]),
                "token_type_ids": list(encoded.get("token_type_ids", [0] * len(encoded["input_ids"]))),
            }
        return self.tokenizer.encode(
            text,
            max_length=self.config.max_length,
            padding=True,
            truncation=True,
        )

    def __len__(self) -> int:
        return len(self.encodings)

    def __getitem__(self, idx: int) -> dict[str, Any]:
        record: dict[str, Any] = {
            "input_ids": np.asarray(self.encodings[idx]["input_ids"], dtype=np.int64),
            "attention_mask": np.asarray(self.encodings[idx]["attention_mask"], dtype=np.int64),
            "token_type_ids": np.asarray(self.encodings[idx]["token_type_ids"], dtype=np.int64),
        }
        if self.labels is not None:
            record["labels"] = int(self.labels[idx])
        return record

    def to_numpy_batch(self) -> dict[str, np.ndarray]:
        """Return stacked NumPy arrays for input_ids, attention_mask, token_type_ids, and labels."""
        batch: dict[str, np.ndarray] = {
            "input_ids": np.asarray([e["input_ids"] for e in self.encodings], dtype=np.int64),
            "attention_mask": np.asarray([e["attention_mask"] for e in self.encodings], dtype=np.int64),
            "token_type_ids": np.asarray([e["token_type_ids"] for e in self.encodings], dtype=np.int64),
        }
        if self.labels is not None:
            batch["labels"] = np.asarray(self.labels, dtype=np.int64)
        return batch
