"""Evaluation-dataset threshold validation script checking band precision/recall/FPR and monotonicity."""

from __future__ import annotations

import json
from pathlib import Path
import sys
from typing import Any, Sequence

ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from apps.analysis.risk_bands import RiskBand, ThresholdConfig, classify_risk_band  # noqa: E402

BAND_ORDER: tuple[str, ...] = (
    RiskBand.LOW_RISK.value,
    RiskBand.MODERATE_RISK.value,
    RiskBand.SUSPICIOUS.value,
    RiskBand.HIGH_RISK.value,
    RiskBand.VERY_HIGH_RISK.value,
)


def validate_thresholds_on_predictions(
    scores: Sequence[float],
    y_true: Sequence[int],
    *,
    thresholds: ThresholdConfig | None = None,
    output_dir: str | Path | None = None,
) -> dict[str, Any]:
    """Compute per-band fraud rate, precision, recall, and FPR across the 5 risk tiers."""
    if len(scores) != len(y_true) or not scores:
        raise ValueError("scores and y_true must be non-empty sequences of equal length.")

    cfg = thresholds or ThresholdConfig()
    band_rows: list[dict[str, Any]] = []
    assigned = [classify_risk_band(s, thresholds=cfg) for s in scores]

    total_pos = sum(1 for y in y_true if int(y) == 1)
    total_neg = sum(1 for y in y_true if int(y) == 0)

    for band in BAND_ORDER:
        indices = [i for i, b in enumerate(assigned) if b == band]
        count = len(indices)
        fraud_count = sum(1 for i in indices if int(y_true[i]) == 1)
        legit_count = count - fraud_count
        fraud_rate = round(fraud_count / count, 4) if count > 0 else None
        band_rows.append(
            {
                "band": band,
                "count": count,
                "fraud_count": fraud_count,
                "legit_count": legit_count,
                "empirical_fraud_rate": fraud_rate,
            }
        )

    non_empty_rates = [row["empirical_fraud_rate"] for row in band_rows if row["empirical_fraud_rate"] is not None]
    monotonic_increase = all(
        non_empty_rates[i] <= non_empty_rates[i + 1]
        for i in range(len(non_empty_rates) - 1)
    )

    cutoff_metrics: list[dict[str, Any]] = []
    for cutoff in (cfg.low_max, cfg.moderate_max, cfg.suspicious_max, cfg.high_max):
        tp = sum(1 for s, y in zip(scores, y_true) if s > cutoff and int(y) == 1)
        fp = sum(1 for s, y in zip(scores, y_true) if s > cutoff and int(y) == 0)
        precision = round(tp / max(1, tp + fp), 4)
        recall = round(tp / max(1, total_pos), 4)
        fpr = round(fp / max(1, total_neg), 4)
        cutoff_metrics.append(
            {
                "cutoff": cutoff,
                "precision": precision,
                "recall": recall,
                "fpr": fpr,
            }
        )

    result: dict[str, Any] = {
        "thresholds": cfg.to_dict(),
        "sample_count": len(scores),
        "bands": band_rows,
        "cutoff_metrics": cutoff_metrics,
        "monotonic_fraud_rate": monotonic_increase,
    }

    if output_dir is not None:
        out = Path(output_dir)
        out.mkdir(parents=True, exist_ok=True)
        json_path = out / "threshold_validation.json"
        md_path = out / "threshold_validation.md"
        json_path.write_text(json.dumps(result, indent=2), encoding="utf-8")

        lines = [
            "# Threshold Validation Report",
            "",
            f"- Samples: {len(scores)} | Monotonic Fraud Rate: {monotonic_increase}",
            "",
            "| Risk Band | Count | Fraud | Legit | Empirical Fraud Rate |",
            "| :--- | ---: | ---: | ---: | ---: |",
        ]
        for row in band_rows:
            rate_str = f"{row['empirical_fraud_rate']:.4f}" if row["empirical_fraud_rate"] is not None else "N/A"
            lines.append(
                f"| {row['band']} | {row['count']} | {row['fraud_count']} | {row['legit_count']} | {rate_str} |"
            )
        lines.append("")
        md_path.write_text("\n".join(lines), encoding="utf-8")
        result["artifacts"] = {"json": str(json_path), "markdown": str(md_path)}

    return result
