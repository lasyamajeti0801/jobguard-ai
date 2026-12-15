"""Thread-safe lazy-loaded contextual transformer inference service."""

from __future__ import annotations

from pathlib import Path
import threading
from typing import Any, Sequence

from ml_models.dl.dataset import (
    DeterministicWordPieceTokenizer,
    JobTextInput,
    build_job_sequence_text,
)
from ml_models.dl.trainer import BaseTransformerClassifier
from preprocessing.phrases import match_suspicious_phrases


class ContextualTextAnalyzer:
    """Thread-safe lazy-loading inference service for transformer fraud scoring."""

    _instance: "ContextualTextAnalyzer | None" = None
    _singleton_lock = threading.Lock()

    def __init__(self, artifact_path: str | Path | None = None) -> None:
        self._artifact_path = Path(artifact_path) if artifact_path else None
        self._model: BaseTransformerClassifier | None = None
        self._load_lock = threading.Lock()
        self._loaded = False
        self._tokenizer = DeterministicWordPieceTokenizer()

    @classmethod
    def get_instance(cls, artifact_path: str | Path | None = None) -> "ContextualTextAnalyzer":
        """Return process-wide thread-safe singleton instance."""
        with cls._singleton_lock:
            if cls._instance is None:
                cls._instance = cls(artifact_path=artifact_path)
            return cls._instance

    @classmethod
    def reset_instance(cls) -> None:
        """Reset singleton instance (primarily for isolated tests)."""
        with cls._singleton_lock:
            cls._instance = None

    def _ensure_loaded(self) -> None:
        if self._loaded:
            return
        with self._load_lock:
            if self._loaded:
                return
            if self._artifact_path and self._artifact_path.exists():
                self._model = BaseTransformerClassifier.load(self._artifact_path)
            self._loaded = True

    def _compute_token_attentions(self, text: str, max_tokens: int = 12) -> list[dict[str, Any]]:
        tokens = self._tokenizer.tokenize(text)
        if not tokens:
            return []
        phrase_result = match_suspicious_phrases(text)
        flagged_terms = {
            tok
            for match in phrase_result.get("matches", [])
            for tok in self._tokenizer.tokenize(str(match.get("phrase", "")))
        }
        scores: list[tuple[str, float]] = []
        seen: set[str] = set()
        for tok in tokens:
            if tok in seen or len(tok) < 2:
                continue
            seen.add(tok)
            weight = 0.85 if tok in flagged_terms else (0.35 if tok.isalpha() else 0.15)
            scores.append((tok, weight))
        scores.sort(key=lambda item: item[1], reverse=True)
        top = scores[:max_tokens]
        total = sum(w for _, w in top) or 1.0
        return [
            {"token": tok, "attention": round(w / total, 4)}
            for tok, w in top
        ]

    def analyze(self, item: JobTextInput | dict[str, Any] | str) -> dict[str, Any]:
        """Analyze a job posting, gracefully flagging reduced modality if weights are absent."""
        self._ensure_loaded()
        text = build_job_sequence_text(item)
        attentions = self._compute_token_attentions(text)

        if self._model is None:
            return {
                "fraud_probability": None,
                "backend": "unavailable",
                "reduced_modality_coverage": True,
                "reason": "Transformer model weights are not cached or configured.",
                "token_attentions": attentions,
            }

        prob = float(self._model.predict_proba([item])[0, 1])
        return {
            "fraud_probability": round(prob, 4),
            "backend": self._model.backend,
            "reduced_modality_coverage": False,
            "reason": "",
            "token_attentions": attentions,
        }

    def analyze_batch(self, items: Sequence[JobTextInput | dict[str, Any] | str]) -> list[dict[str, Any]]:
        """Analyze a sequence of postings cleanly."""
        return [self.analyze(item) for item in items]
