"""LIME local text attribution service with bounded runtime and result caching."""

from __future__ import annotations

import re
import time
from typing import Any, Callable, Sequence

import numpy as np
from sklearn.linear_model import Ridge

WORD_RE = re.compile(r"[a-zA-Z0-9']+")


class LimeTextAttributionService:
    """Produces bounded-runtime token-level fraud/legit attributions with result caching."""

    def __init__(self, num_samples: int = 60, max_seconds: float = 2.0, random_state: int = 42) -> None:
        self.num_samples = max(10, int(num_samples))
        self.max_seconds = float(max_seconds)
        self.random_state = int(random_state)
        self._cache: dict[str, dict[str, Any]] = {}

    def explain(
        self,
        text: str,
        predict_proba_fn: Callable[[Sequence[str]], np.ndarray],
        *,
        analysis_id: str | None = None,
        num_features: int = 10,
    ) -> dict[str, Any]:
        """Explain local token weights for fraud probability, caching by analysis_id if provided."""
        if analysis_id and analysis_id in self._cache:
            cached = dict(self._cache[analysis_id])
            cached["cached"] = True
            return cached

        t0 = time.perf_counter()
        raw = (text or "").strip()
        if not raw:
            res = {
                "explainer_backend": "empty",
                "token_weights": [],
                "elapsed_ms": 0.0,
                "cached": False,
            }
            if analysis_id:
                self._cache[analysis_id] = res
            return res

        try:
            from lime.lime_text import LimeTextExplainer  # type: ignore

            explainer = LimeTextExplainer(class_names=["legit", "fraud"], random_state=self.random_state)
            exp = explainer.explain_instance(
                raw,
                lambda texts: predict_proba_fn(list(texts)),
                num_features=num_features,
                num_samples=self.num_samples,
            )
            weights = [
                {"token": tok, "weight": round(float(w), 6)}
                for tok, w in exp.as_list(label=1)
            ]
            backend = "lime_library"
        except Exception:
            weights = self._local_ridge_surrogate(raw, predict_proba_fn, num_features=num_features, start_time=t0)
            backend = "local_ridge_surrogate"

        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        payload = {
            "explainer_backend": backend,
            "token_weights": weights,
            "elapsed_ms": elapsed_ms,
            "cached": False,
        }
        if analysis_id:
            self._cache[analysis_id] = payload
        return payload

    def _local_ridge_surrogate(
        self,
        text: str,
        predict_proba_fn: Callable[[Sequence[str]], np.ndarray],
        *,
        num_features: int,
        start_time: float,
    ) -> list[dict[str, Any]]:
        tokens = list(dict.fromkeys(WORD_RE.findall(text.lower())))[:40]
        if not tokens:
            return []

        rng = np.random.default_rng(self.random_state)
        n_tokens = len(tokens)
        masks = np.ones((1, n_tokens), dtype=float)
        perturbed_texts = [" ".join(tokens)]

        for _ in range(self.num_samples - 1):
            if (time.perf_counter() - start_time) >= (self.max_seconds * 0.85):
                break
            keep_prob = float(rng.uniform(0.35, 0.9))
            mask = (rng.random(n_tokens) < keep_prob).astype(float)
            if mask.sum() == 0:
                mask[int(rng.integers(0, n_tokens))] = 1.0
            masks = np.vstack([masks, mask])
            kept_words = [tok for tok, flag in zip(tokens, mask) if flag > 0.5]
            perturbed_texts.append(" ".join(kept_words))

        probs = np.asarray(predict_proba_fn(perturbed_texts), dtype=float)
        y_fraud = probs[:, 1] if probs.ndim == 2 else probs.ravel()

        # Exponential kernel weights favoring perturbations closer to original text
        distances = np.linalg.norm(masks - 1.0, axis=1) / max(1.0, np.sqrt(n_tokens))
        sample_weights = np.exp(-(distances ** 2) / 0.25)

        surrogate = Ridge(alpha=1.0, random_state=self.random_state)
        surrogate.fit(masks, y_fraud, sample_weight=sample_weights)
        items = [
            {"token": tok, "weight": round(float(w), 6)}
            for tok, w in zip(tokens, surrogate.coef_)
        ]
        items.sort(key=lambda entry: abs(entry["weight"]), reverse=True)
        return items[:num_features]
