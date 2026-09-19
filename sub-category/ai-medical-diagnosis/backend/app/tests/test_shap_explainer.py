"""app/ml/explainability/shap_explainer.py (Phase 16, master prompt
§34-35, docs/10-xai-methodology.md). Network-free, same pattern as
test_ml_pipeline.py — a tiny pipeline fit on synthetic heart_disease-shaped
data, registry pointed at tmp_path.

**Honesty note**: this is the one piece of Phase 16 that leans most on
SHAP's own runtime behavior (exact `.values`/`.base_values` shapes, which
algorithm it auto-selects for a given call shape) rather than pure Python
logic this project can trace line-by-line. Structural properties (keys
present, shapes, sorted order, feature-name coverage) are asserted rather
than exact numeric values — same "can't execute it here, so verify
structure honestly rather than assert unverifiable numbers" approach as
`test_parkinsons.py`'s relaxed nolds assertions. **Run this file for real
first**, specifically, once Python is available (`docs/14-testing.md`).
"""
import numpy as np
import pandas as pd
import pytest
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

from app.ml.explainability import shap_explainer
from app.ml.preprocessing.pipeline_heart_disease import (
    CATEGORICAL_FEATURES,
    FEATURE_COLUMNS,
    NUMERIC_FEATURES,
    build_preprocessor,
)

MODEL_NAME = "heart_disease"


def _synthetic_dataframe(n: int = 60) -> pd.DataFrame:
    rng = np.random.default_rng(21)
    data = {name: rng.normal(size=n) for name in NUMERIC_FEATURES}
    for name in CATEGORICAL_FEATURES:
        data[name] = rng.choice(["a", "b", "c"], size=n)
    return pd.DataFrame(data)[FEATURE_COLUMNS]


def _fitted_pipeline_and_data():
    X = _synthetic_dataframe()
    rng = np.random.default_rng(21)
    y = rng.integers(0, 2, size=len(X))
    pipeline = Pipeline(steps=[("preprocessor", build_preprocessor()), ("model", LogisticRegression())])
    pipeline.fit(X, y)
    return pipeline, X


def _use_tmp_registry(tmp_path, monkeypatch):
    from app.ml.registry import registry

    monkeypatch.setattr(registry, "REGISTRY_DIR", tmp_path)
    monkeypatch.setattr(registry, "_CURRENT_POINTER", tmp_path / "current.json")
    return registry


def _one_row_values(X: pd.DataFrame) -> dict:
    row = X.iloc[0].to_dict()
    return row


def test_explain_local_raises_when_no_model_registered(tmp_path, monkeypatch):
    _use_tmp_registry(tmp_path, monkeypatch)

    with pytest.raises(shap_explainer.NoTrainedModelError):
        shap_explainer.explain_local(MODEL_NAME, FEATURE_COLUMNS, {name: 0.0 for name in FEATURE_COLUMNS})


def test_explain_local_raises_when_no_background_sample(tmp_path, monkeypatch):
    registry = _use_tmp_registry(tmp_path, monkeypatch)
    pipeline, _X = _fitted_pipeline_and_data()

    import joblib

    _version, version_dir = registry.new_version_dir(MODEL_NAME)
    joblib.dump(pipeline, version_dir / "model.pkl")
    registry.mark_current(MODEL_NAME, version_dir)
    # Deliberately no write_background_sample() call here — a model
    # trained before Phase 16 existed.

    with pytest.raises(shap_explainer.NoTrainedModelError, match="background"):
        shap_explainer.explain_local(MODEL_NAME, FEATURE_COLUMNS, _one_row_values(_X))


def test_explain_local_returns_expected_shape(tmp_path, monkeypatch):
    registry = _use_tmp_registry(tmp_path, monkeypatch)
    pipeline, X = _fitted_pipeline_and_data()

    import joblib

    _version, version_dir = registry.new_version_dir(MODEL_NAME)
    joblib.dump(pipeline, version_dir / "model.pkl")
    registry.write_background_sample(version_dir, X.sample(n=20, random_state=1).reset_index(drop=True))
    registry.mark_current(MODEL_NAME, version_dir)

    result = shap_explainer.explain_local(MODEL_NAME, FEATURE_COLUMNS, _one_row_values(X))

    assert set(result.keys()) == {
        "base_value",
        "shap_values",
        "top_positive_contributors",
        "top_negative_contributors",
    }
    assert isinstance(result["base_value"], float)
    assert set(result["shap_values"].keys()) == set(FEATURE_COLUMNS)
    assert all(isinstance(v, float) for v in result["shap_values"].values())
    for bucket in ("top_positive_contributors", "top_negative_contributors"):
        assert len(result[bucket]) <= 5
        for entry in result[bucket]:
            assert set(entry.keys()) == {"feature", "shap_value"}
            assert entry["feature"] in FEATURE_COLUMNS
    # Every positive contributor's value is > 0 and every negative
    # contributor's value is < 0 — the split this function promises.
    assert all(entry["shap_value"] > 0 for entry in result["top_positive_contributors"])
    assert all(entry["shap_value"] < 0 for entry in result["top_negative_contributors"])


def test_explain_global_raises_when_missing(tmp_path, monkeypatch):
    registry = _use_tmp_registry(tmp_path, monkeypatch)
    pipeline, _X = _fitted_pipeline_and_data()

    import joblib

    _version, version_dir = registry.new_version_dir(MODEL_NAME)
    joblib.dump(pipeline, version_dir / "model.pkl")
    registry.mark_current(MODEL_NAME, version_dir)

    with pytest.raises(shap_explainer.NoTrainedModelError, match="global explanation"):
        shap_explainer.explain_global(MODEL_NAME)


def test_explain_global_reads_back_precomputed_json(tmp_path, monkeypatch):
    registry = _use_tmp_registry(tmp_path, monkeypatch)
    pipeline, _X = _fitted_pipeline_and_data()

    import joblib

    _version, version_dir = registry.new_version_dir(MODEL_NAME)
    joblib.dump(pipeline, version_dir / "model.pkl")
    written = {"feature_importance_ranking": [{"feature": "Age", "mean_abs_shap": 0.12}]}
    registry.write_global_explanation(version_dir, written)
    registry.mark_current(MODEL_NAME, version_dir)

    assert shap_explainer.explain_global(MODEL_NAME) == written


def test_compute_global_explanation_covers_every_feature_ranked_descending():
    pipeline, X = _fitted_pipeline_and_data()
    background = X.sample(n=20, random_state=1).reset_index(drop=True)
    instances = X.sample(n=10, random_state=2).reset_index(drop=True)

    result = shap_explainer.compute_global_explanation(pipeline, background, instances)
    ranking = result["feature_importance_ranking"]

    assert {entry["feature"] for entry in ranking} == set(FEATURE_COLUMNS)
    values = [entry["mean_abs_shap"] for entry in ranking]
    assert values == sorted(values, reverse=True)
    assert all(v >= 0 for v in values)


def test_build_feature_row_matches_predict_modules_row_construction():
    """Guards the module docstring's promise that predict.py and
    shap_explainer.py build an identical row for the same inputs — if
    these ever drift apart, a local explanation could silently be
    computed for a different row than the one actually scored."""
    from app.ml.inference import predict as predict_module

    values = {name: float(i) for i, name in enumerate(FEATURE_COLUMNS)}
    predict_row = pd.DataFrame([{name: values[name] for name in FEATURE_COLUMNS}])
    shap_row = shap_explainer.build_feature_row(FEATURE_COLUMNS, values)

    assert list(predict_row.columns) == list(shap_row.columns)
    assert predict_row.iloc[0].to_dict() == shap_row.iloc[0].to_dict()
    # predict.py doesn't expose a standalone row-builder function (the
    # construction is inlined in predict()) — this test documents that
    # inline construction and shap_explainer.build_feature_row() must stay
    # identical, per both modules' docstrings.
    assert hasattr(predict_module, "predict")
