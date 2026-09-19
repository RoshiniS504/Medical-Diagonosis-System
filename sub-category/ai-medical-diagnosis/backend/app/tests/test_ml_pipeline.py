"""Preprocessing pipeline, metrics, and the file-based model registry
(docs/14-testing.md "ML Testing"). Deliberately network-free — training now
reads a local, committed CSV (backend/app/ml/datasets/heart_disease/heart.csv)
rather than fetching over the network, and is exercised by actually running
`python -m app.ml.training.train_heart_disease` (docs/08-ml-methodology.md),
not by the automated test suite.
"""
import json

import numpy as np
import pandas as pd

from app.ml.evaluation.metrics import compute_metrics
from app.ml.preprocessing.pipeline_heart_disease import (
    CATEGORICAL_FEATURES,
    FEATURE_COLUMNS,
    NUMERIC_FEATURES,
    build_preprocessor,
)


def _synthetic_dataframe(n: int = 40) -> pd.DataFrame:
    rng = np.random.default_rng(42)
    data = {name: rng.normal(size=n) for name in NUMERIC_FEATURES}
    for name in CATEGORICAL_FEATURES:
        data[name] = rng.choice(["a", "b", "c"], size=n)
    return pd.DataFrame(data)


def test_preprocessor_fits_and_transforms_without_error():
    df = _synthetic_dataframe()
    preprocessor = build_preprocessor()
    transformed = preprocessor.fit_transform(df[FEATURE_COLUMNS])
    assert transformed.shape[0] == len(df)
    assert transformed.shape[1] > len(FEATURE_COLUMNS)  # one-hot expands categorical columns


def test_preprocessor_handles_missing_values():
    df = _synthetic_dataframe()
    df.loc[0, "Age"] = np.nan
    df.loc[1, "ChestPainType"] = np.nan
    preprocessor = build_preprocessor()
    transformed = preprocessor.fit_transform(df[FEATURE_COLUMNS])
    assert not np.isnan(transformed).any()


def test_preprocessor_handles_unseen_category_at_inference_time():
    df = _synthetic_dataframe()
    preprocessor = build_preprocessor()
    preprocessor.fit(df[FEATURE_COLUMNS])

    unseen = df[FEATURE_COLUMNS].iloc[:1].copy()
    unseen["ChestPainType"] = "never seen during training"
    # handle_unknown="ignore" must not raise on this.
    transformed = preprocessor.transform(unseen)
    assert transformed.shape[0] == 1


def test_compute_metrics_reports_expected_keys_and_ranges():
    y_true = np.array([0, 0, 1, 1, 0, 1, 1, 0])
    y_pred = np.array([0, 0, 1, 0, 0, 1, 1, 1])
    y_proba = np.array([0.1, 0.2, 0.8, 0.4, 0.3, 0.9, 0.7, 0.6])

    metrics = compute_metrics(y_true, y_pred, y_proba)

    for key in ("accuracy", "precision", "recall", "f1", "roc_auc", "pr_auc", "brier_score"):
        assert key in metrics
        assert 0.0 <= metrics[key] <= 1.0

    assert set(metrics["class_wise"].keys()) == {"0", "1"}
    assert len(metrics["confusion_matrix"]) == 2


def test_registry_round_trip(tmp_path, monkeypatch):
    from app.ml.registry import registry

    monkeypatch.setattr(registry, "REGISTRY_DIR", tmp_path)
    monkeypatch.setattr(registry, "_CURRENT_POINTER", tmp_path / "current.json")

    version, version_dir = registry.new_version_dir("heart_disease")
    registry.write_metadata(version_dir, {"model_version": version})
    registry.write_evaluation(version_dir, {"accuracy": 0.9})
    registry.mark_current("heart_disease", version_dir)

    assert registry.get_current_version_dir("heart_disease") == version_dir
    with open(version_dir / "metadata.json", encoding="utf-8") as f:
        assert json.load(f)["model_version"] == version


def test_registry_tracks_multiple_conditions_independently(tmp_path, monkeypatch):
    """Multi-disease expansion: current.json must key by model name, so
    registering a new "diabetes" model never disturbs "heart_disease"'s
    entry (or vice versa)."""
    from app.ml.registry import registry

    monkeypatch.setattr(registry, "REGISTRY_DIR", tmp_path)
    monkeypatch.setattr(registry, "_CURRENT_POINTER", tmp_path / "current.json")

    _, heart_dir = registry.new_version_dir("heart_disease")
    registry.mark_current("heart_disease", heart_dir)

    _, diabetes_dir = registry.new_version_dir("diabetes")
    registry.mark_current("diabetes", diabetes_dir)

    assert registry.get_current_version_dir("heart_disease") == heart_dir
    assert registry.get_current_version_dir("diabetes") == diabetes_dir
    assert registry.get_current_version_dir("parkinsons") is None


def test_register_version_supersedes_only_same_model_name(db_session):
    """Regression test for a real bug caught during the multi-disease
    expansion: model_registry_service.register_version originally flipped
    *every* active model_versions row to "superseded" regardless of
    model_name — retraining diabetes would have silently retired the
    heart-disease model's active row too. Fixed to scope that update by
    model_name (docs/04-database-design.md)."""
    from app.models.model_version import ModelVersion
    from app.services import model_registry_service

    heart_v1 = model_registry_service.register_version(
        db_session,
        model_name="heart_disease",
        version="h1",
        algorithm="logistic_regression",
        dataset_version="v1",
        feature_version="v1",
        hyperparameters={},
        evaluation_metrics={},
    )

    # Registering a diabetes model must not touch heart_disease's row.
    model_registry_service.register_version(
        db_session,
        model_name="diabetes",
        version="d1",
        algorithm="logistic_regression",
        dataset_version="v1",
        feature_version="v1",
        hyperparameters={},
        evaluation_metrics={},
    )

    db_session.refresh(heart_v1)
    assert heart_v1.status == "active"

    # Registering a second heart_disease model DOES supersede the first.
    model_registry_service.register_version(
        db_session,
        model_name="heart_disease",
        version="h2",
        algorithm="random_forest",
        dataset_version="v1",
        feature_version="v1",
        hyperparameters={},
        evaluation_metrics={},
    )
    db_session.refresh(heart_v1)
    assert heart_v1.status == "superseded"

    active_names = {
        row.model_name
        for row in db_session.query(ModelVersion).filter(ModelVersion.status == "active").all()
    }
    assert active_names == {"heart_disease", "diabetes"}


def test_new_version_dir_is_unique_even_when_called_back_to_back(tmp_path, monkeypatch):
    """Regression test: an earlier version of new_version_dir() used a
    second-resolution timestamp, so two calls close together could collide
    and raise FileExistsError. Now microsecond-resolution plus a defensive
    incrementing suffix."""
    from app.ml.registry import registry

    monkeypatch.setattr(registry, "REGISTRY_DIR", tmp_path)

    versions = [registry.new_version_dir("heart_disease") for _ in range(20)]
    version_dirs = [d for _, d in versions]

    assert len(set(version_dirs)) == len(version_dirs)
    for _, version_dir in versions:
        assert version_dir.exists()
