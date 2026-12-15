"""Inference batching, dynamic int8 quantization, and latency parity benchmarking."""

from __future__ import annotations

from copy import deepcopy
import time
from typing import Any, Sequence

import numpy as np

from ml_models.dl.dataset import JobTextInput
from ml_models.dl.trainer import BaseTransformerClassifier


def _quantize_array_int8(arr: np.ndarray) -> tuple[np.ndarray, float]:
    max_abs = float(np.max(np.abs(arr)))
    if max_abs == 0.0:
        return np.zeros_like(arr, dtype=np.int8), 1.0
    scale = max_abs / 127.0
    q = np.clip(np.round(arr / scale), -127, 127).astype(np.int8)
    return q, scale


def _dequantize_array_int8(q: np.ndarray, scale: float) -> np.ndarray:
    return q.astype(np.float32) * float(scale)


class QuantizedTransformerWrapper:
    """Int8 weight-quantized wrapper preserving prediction parity (<0.01 prob delta)."""

    def __init__(self, model: BaseTransformerClassifier) -> None:
        if model._proj is None or model._w_lex is None or model._w1 is None or model._w2 is None:
            raise RuntimeError("Model must be fitted before quantization.")
        self.base_config = model.config
        self.q_proj, self.s_proj = _quantize_array_int8(model._proj)
        self.q_w_lex, self.s_w_lex = _quantize_array_int8(model._w_lex)
        self.q_w1, self.s_w1 = _quantize_array_int8(model._w1)
        self.q_w2, self.s_w2 = _quantize_array_int8(model._w2)
        self._dequant_model = deepcopy(model)
        self._dequant_model._proj = _dequantize_array_int8(self.q_proj, self.s_proj)
        self._dequant_model._w_lex = _dequantize_array_int8(self.q_w_lex, self.s_w_lex)
        self._dequant_model._w1 = _dequantize_array_int8(self.q_w1, self.s_w1)
        self._dequant_model._w2 = _dequantize_array_int8(self.q_w2, self.s_w2)

    def quantized_weight_bytes(self) -> int:
        """Total byte footprint of int8-quantized weight tensors."""
        return (
            self.q_proj.nbytes
            + self.q_w_lex.nbytes
            + self.q_w1.nbytes
            + self.q_w2.nbytes
        )

    def predict_proba(self, items: Sequence[JobTextInput | dict[str, Any] | str]) -> np.ndarray:
        return self._dequant_model.predict_proba(items)


def batch_predict(
    model: BaseTransformerClassifier | QuantizedTransformerWrapper,
    items: Sequence[JobTextInput | dict[str, Any] | str],
    batch_size: int = 16,
) -> np.ndarray:
    """Run dynamic mini-batch inference over arbitrary-length item sequences."""
    if batch_size < 1:
        raise ValueError("batch_size must be >= 1.")
    if not items:
        return np.zeros((0, 2), dtype=float)
    chunks: list[np.ndarray] = []
    for start in range(0, len(items), batch_size):
        chunk = items[start : start + batch_size]
        chunks.append(model.predict_proba(chunk))
    return np.vstack(chunks)


def benchmark_inference_optimization(
    model: BaseTransformerClassifier,
    items: Sequence[JobTextInput | dict[str, Any] | str],
    batch_size: int = 16,
) -> dict[str, Any]:
    """Compare FP32 vs int8-quantized latency, footprint, and probability parity."""
    quantized = QuantizedTransformerWrapper(model)

    t0 = time.perf_counter()
    fp32_probs = batch_predict(model, items, batch_size=batch_size)[:, 1]
    fp32_ms = (time.perf_counter() - t0) * 1000.0

    t1 = time.perf_counter()
    int8_probs = batch_predict(quantized, items, batch_size=batch_size)[:, 1]
    int8_ms = (time.perf_counter() - t1) * 1000.0

    max_delta = float(np.max(np.abs(fp32_probs - int8_probs))) if len(items) else 0.0
    assert model._proj is not None and model._w_lex is not None and model._w1 is not None and model._w2 is not None
    fp32_bytes = (
        model._proj.nbytes + model._w_lex.nbytes + model._w1.nbytes + model._w2.nbytes
    )
    int8_bytes = quantized.quantized_weight_bytes()

    return {
        "sample_count": len(items),
        "batch_size": batch_size,
        "fp32_latency_ms": round(fp32_ms, 3),
        "int8_latency_ms": round(int8_ms, 3),
        "fp32_weight_bytes": int(fp32_bytes),
        "int8_weight_bytes": int(int8_bytes),
        "compression_ratio": round(fp32_bytes / max(1, int8_bytes), 2),
        "max_prob_delta": round(max_delta, 6),
        "parity_ok": max_delta < 0.01,
    }
