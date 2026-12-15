"""Unit tests for weighted ML soft-voting ensemble."""

from pathlib import Path

from ml_models.ensemble import WeightedMLEnsemble, train_ml_ensemble
from ml_models.train_ml import TrainingConfig


def test_weighted_ml_ensemble_trains_predicts_and_persists(tmp_path: Path) -> None:
    x_train = [
        "Pay $150 registration fee via wire transfer for Telegram interview.",
        "URGENT hiring! Earn $5000 weekly from home via western union deposit.",
        "Forward packages from home, guaranteed income, send SSN and bank login.",
        "Complete check cashing task and buy vendor gift card immediately.",
        "Senior Backend Engineer building Django REST APIs and PostgreSQL migrations.",
        "Frontend Developer building accessible React TypeScript UI components.",
        "Data Scientist training Scikit-learn fraud detection pipelines.",
        "Site Reliability Engineer managing Docker containers and Postgres backups.",
    ]
    y_train = [1, 1, 1, 1, 0, 0, 0, 0]
    x_val = [
        "Send processing fee via wire transfer for immediate Telegram interview.",
        "Python Engineer maintaining Django APIs and unit test coverage.",
    ]
    y_val = [1, 0]

    res = train_ml_ensemble(
        x_train,
        y_train,
        x_val,
        y_val,
        config=TrainingConfig(random_state=42, max_features=300),
    )
    assert res["ensemble_metrics"]["pr_auc"] == 1.0
    assert set(res["base_metrics"].keys()) == {"logreg", "rf", "svm", "xgb"}

    ens: WeightedMLEnsemble = res["ensemble"]
    saved = ens.save(tmp_path / "ml_ensemble.joblib")
    loaded = WeightedMLEnsemble.load(saved)

    scam_pred = loaded.predict_with_breakdown(x_val[0])
    legit_pred = loaded.predict_with_breakdown(x_val[1])
    assert 0.0 <= scam_pred["ensemble_prob"] <= 1.0
    assert scam_pred["ensemble_prob"] > legit_pred["ensemble_prob"]
    assert set(scam_pred["per_model_probs"].keys()) == {"logreg", "rf", "svm", "xgb"}
