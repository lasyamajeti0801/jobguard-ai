"""Unit tests for inference batching and int8 quantization parity (Task #048)."""

from __future__ import annotations

import numpy as np

from ml_models.dl.distilbert import train_distilbert_classifier
from ml_models.dl.optimization import (
    QuantizedTransformerWrapper,
    batch_predict,
    benchmark_inference_optimization,
)
from ml_models.dl.trainer import TransformerTrainerConfig


def test_dynamic_batching_and_int8_quantization_parity() -> None:
    x_train = [
        "URGENT wire transfer $150 registration fee for Telegram interview.",
        "Pay training deposit via gift card for guaranteed income.",
        "Senior Backend Engineer building Django REST APIs.",
        "Data Analyst writing SQL queries and Python scripts.",
    ]
    y_train = [1, 1, 0, 0]
    cfg = TransformerTrainerConfig(max_length=64, epochs=6, learning_rate=0.35, use_huggingface=False)
    model = train_distilbert_classifier(x_train, y_train, x_train, y_train, config=cfg)["model"]

    batched = batch_predict(model, x_train, batch_size=2)
    single = model.predict_proba(x_train)
    assert np.allclose(batched, single, atol=1e-6)

    quantized = QuantizedTransformerWrapper(model)
    assert quantized.quantized_weight_bytes() < (
        model._proj.nbytes + model._w_lex.nbytes + model._w1.nbytes + model._w2.nbytes
    )

    report = benchmark_inference_optimization(model, x_train, batch_size=2)
    assert report["parity_ok"] is True
    assert report["max_prob_delta"] < 0.01
    assert report["compression_ratio"] >= 3.5
