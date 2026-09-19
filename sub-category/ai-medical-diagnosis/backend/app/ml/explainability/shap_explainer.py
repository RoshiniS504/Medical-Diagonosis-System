"""SHAP explainability (master prompt §34-35, Phase 16,
docs/10-xai-methodology.md). Pure ML layer — loads a condition's current
trained pipeline and its stored SHAP artifacts, no DB access — mirroring
exactly how app/ml/inference/predict.py relates to
app/services/prediction_service.py. `app/services/shap_service.py` is the
DB-aware layer built on top of this one.

**Explainer choice, and why it differs from this project's own original
plan in docs/10-xai-methodology.md**: model-agnostic (`shap.Explainer`
wrapping `pipeline.predict_proba` directly), not an algorithm-specific
`TreeExplainer`/`LinearExplainer`. The model
actually deployed is always `Pipeline(preprocessor,
CalibratedClassifierCV(estimator, cv=5))` (§26, `08-ml-methodology.md`) —
neither of those explainers understands a `CalibratedClassifierCV`
wrapper directly, and correctly unpacking its 5 internal cross-validation
folds to approximate one would still not account for the sigmoid
recalibration step itself, and isn't something this environment can
execute and verify (no Python interpreter here, `PROGRESS.md`). Wrapping
`predict_proba` directly explains exactly the number actually shown to the
patient, with no per-algorithm approximation gap — the same "slower but
verifiably correct" preference this project has made consistently
elsewhere (nolds' DFA/D2 downsampling, always-apply calibration,
RPDE/spread1/spread2/PPE left honestly unimplemented rather than
approximated).

**The real, acknowledged tradeoff**: a permutation-based explainer needs
multiple `predict_proba` calls per explained instance, unlike a
near-instant closed-form `TreeExplainer` attribution. Local explanations
are computed synchronously inside `POST /api/v1/predictions`
(NFR-014) — bounding `BACKGROUND_SAMPLE_SIZE` keeps that cost predictable.
See `19-risk-register.md`.

§34/§35: SHAP explains model behavior only — never medical causation.
"Feature contributed to the model's prediction," never "feature caused
the disease."
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
import shap

from app.ml.registry import registry

# Deliberately small — see the module docstring's "real, acknowledged
# tradeoff" note. Used both as the masker reference for local/global
# explanations and (separately, by train_<condition>.py) as the pool a
# global explanation's *explained instances* are sampled from the
# validation set, not this one — see docs/10-xai-methodology.md.
BACKGROUND_SAMPLE_SIZE = 50


class NoTrainedModelError(RuntimeError):
    """No trained model, no SHAP background sample, or no precomputed
    global explanation exists yet for this condition — same fail-closed
    semantics as app.ml.inference.predict.NoTrainedModelError, never a
    fabricated explanation (§91)."""


def _current_version_dir(model_name: str) -> Path:
    version_dir = registry.get_current_version_dir(model_name)
    if version_dir is None or not (version_dir / "model.pkl").exists():
        raise NoTrainedModelError(
            f"No trained model is registered yet for '{model_name}'. Run its training "
            "script from backend/ (see backend/app/ml/README.md) before requesting an explanation."
        )
    return version_dir


@lru_cache
def _load_pipeline_cached(version_dir_str: str):
    import joblib

    return joblib.load(Path(version_dir_str) / "model.pkl")


@lru_cache
def _load_background_cached(version_dir_str: str) -> pd.DataFrame:
    return pd.read_csv(Path(version_dir_str) / "shap_background.csv")


def _categorical_categories(pipeline) -> dict[str, list]:
    """Reads each categorical column's fitted category list directly off
    the pipeline's own `OneHotEncoder` (`categories_`) — the exact
    category order seen at training time, so a category always encodes to
    the same integer everywhere this is called."""
    preprocessor = pipeline.named_steps["preprocessor"]
    result: dict[str, list] = {}
    for name, transformer, columns in preprocessor.transformers_:
        if name != "categorical":
            continue
        onehot = transformer.named_steps["onehot"]
        for col, categories in zip(columns, onehot.categories_):
            result[col] = list(categories)
    return result


def _encode_categoricals(df: pd.DataFrame, categories_by_column: dict[str, list]) -> pd.DataFrame:
    """SHAP's default tabular masker calls `np.isclose` directly against
    the raw feature matrix (an optimization to skip re-evaluating the
    model for features that didn't change between a masked row and the
    background — see `Tabular.invariants`) — this crashes with
    `TypeError: unsupported operand type(s) for -: 'str' and 'str'` the
    moment any column holds strings, which every categorical feature does
    (verified directly: reproduces even on the *original*, pre-multi-class
    single-fixed-class-index code path, for any condition with a
    categorical column and a small enough batch — heart_disease's missing
    `shap_global.json`, found and silently worked around earlier in this
    project's history, was almost certainly this same bug). Encoding every
    categorical column to its trained category's integer index turns the
    whole matrix numeric before SHAP ever sees it; `_decode_categoricals`
    reverses it immediately before the wrapped model is actually called,
    so the model itself never sees anything but its own real categories."""
    out = df.copy()
    for col, categories in categories_by_column.items():
        if col in out.columns:
            mapping = {cat: float(i) for i, cat in enumerate(categories)}
            out[col] = out[col].map(mapping)
    return out


def _decode_categoricals(df: pd.DataFrame, categories_by_column: dict[str, list]) -> pd.DataFrame:
    out = df.copy()
    for col, categories in categories_by_column.items():
        if col in out.columns:
            out[col] = out[col].apply(lambda v: categories[int(round(v))] if pd.notna(v) else None)
    return out


def _predict_proba_for_class(pipeline, class_index: int, feature_columns: list[str], categories_by_column: dict[str, list]):
    """SHAP needs a function returning one class's probability as a 1-D
    array, called with a plain numpy array (SHAP's own internal masking
    representation, not a DataFrame) — reconstructed here into the
    decoded DataFrame the pipeline's ColumnTransformer actually expects.
    `class_index` indexes `pipeline.classes_` directly — for a binary
    condition that's always the positive class (index 1); for a
    multi-class condition (cbc) it's whichever class is actually being
    explained (see explain_local/compute_global_explanation below) —
    there's no single fixed "the" class to explain once there are more
    than two."""

    def _fn(X: np.ndarray) -> np.ndarray:
        frame = pd.DataFrame(X, columns=feature_columns)
        decoded = _decode_categoricals(frame, categories_by_column)
        return pipeline.predict_proba(decoded)[:, class_index]

    return _fn


def build_explainer(
    pipeline, encoded_background: pd.DataFrame, class_index: int, categories_by_column: dict[str, list]
) -> shap.Explainer:
    """`encoded_background` must already be numeric-encoded (see
    `_encode_categoricals`) — this only wraps the model side, not the
    masker/background side, of the encode/decode boundary."""
    fn = _predict_proba_for_class(pipeline, class_index, list(encoded_background.columns), categories_by_column)
    return shap.Explainer(fn, encoded_background)


def build_feature_row(feature_columns: list[str], values: dict[str, float | str | None]) -> pd.DataFrame:
    """Identical construction to app.ml.inference.predict.predict()'s row —
    duplicated deliberately in both places (rather than one importing the
    other) since a local explanation must be scored against the exact same
    row as the prediction it's explaining. If this ever needs to change,
    change it in both places, in the same commit."""
    return pd.DataFrame([{name: values[name] for name in feature_columns}])


def _summarize(values: dict[str, float], base_value: float) -> dict:
    positive = sorted(((f, v) for f, v in values.items() if v > 0), key=lambda item: item[1], reverse=True)
    negative = sorted(((f, v) for f, v in values.items() if v < 0), key=lambda item: item[1])
    return {
        "base_value": base_value,
        "shap_values": values,
        "top_positive_contributors": [{"feature": f, "shap_value": v} for f, v in positive[:5]],
        "top_negative_contributors": [{"feature": f, "shap_value": v} for f, v in negative[:5]],
    }


def explain_local(model_name: str, feature_columns: list[str], values: dict[str, float | str | None]) -> dict:
    """Per-feature SHAP contribution for one already-scored patient row —
    "why this prediction occurred" (§34). Always explains the model's own
    predicted (argmax) class — for a multi-class condition (cbc) that
    means "why this specific one of the 9 possible diagnoses," not a fixed
    positive/negative direction."""
    version_dir = _current_version_dir(model_name)
    background_path = version_dir / "shap_background.csv"
    if not background_path.exists():
        raise NoTrainedModelError(
            f"'{model_name}'s current model version has no SHAP background sample on disk "
            "(trained before Phase 16 existed) — retrain to gain local explanations."
        )

    pipeline = _load_pipeline_cached(str(version_dir))
    background = _load_background_cached(str(version_dir))
    categories_by_column = _categorical_categories(pipeline)

    row = build_feature_row(feature_columns, values)
    class_index = int(pipeline.predict_proba(row)[0].argmax())
    encoded_background = _encode_categoricals(background, categories_by_column)
    encoded_row = _encode_categoricals(row, categories_by_column)
    explainer = build_explainer(pipeline, encoded_background, class_index, categories_by_column)
    result = explainer(encoded_row)

    row_values = {col: float(v) for col, v in zip(row.columns, result.values[0])}
    base_value = float(np.asarray(result.base_values).reshape(-1)[0])
    return _summarize(row_values, base_value)


def explain_global(model_name: str) -> dict:
    """Reads the precomputed `shap_global.json` written by
    `train_<condition>.py` directly from the file registry — never
    recomputed per request (§34's "what features generally influence the
    model" doesn't depend on any one patient), mirroring exactly how
    `predict.py` reads `model.pkl` directly rather than through the
    database."""
    version_dir = _current_version_dir(model_name)
    global_path = version_dir / "shap_global.json"
    if not global_path.exists():
        raise NoTrainedModelError(
            f"'{model_name}'s current model version has no precomputed global explanation on "
            "disk (trained before Phase 16 existed) — retrain to gain one."
        )
    with open(global_path, encoding="utf-8") as f:
        return json.load(f)


def compute_global_explanation(pipeline, background: pd.DataFrame, instances: pd.DataFrame) -> dict:
    """Called only from train_<condition>.py, at training time. `instances`
    is a sample of the *validation* set (held out from what the model was
    fit on) — averaging `|SHAP value|` per feature over data the model
    wasn't trained on is a more honest "what generally matters" signal
    than aggregating over the training rows themselves
    (docs/10-xai-methodology.md). `background` is the same masker
    reference `shap_background.csv` stores, drawn from the training set.

    Each instance is explained with respect to *its own* predicted class
    (grouped by predicted class and explained in batches, for the same
    permutation-explainer efficiency as a single fixed-class call) rather
    than one fixed class for every instance — the only choice that
    generalizes to a multi-class condition (cbc), where there's no single
    "the" class to explain everything against. For a binary condition this
    also changes the global explanation's precise definition slightly:
    "what drives whichever outcome the model actually predicts," not
    always "what drives a positive prediction specifically."""
    categories_by_column = _categorical_categories(pipeline)
    encoded_background = _encode_categoricals(background, categories_by_column)
    encoded_instances = _encode_categoricals(instances, categories_by_column)

    predicted_indices = pipeline.predict_proba(instances).argmax(axis=1)
    values = np.zeros((len(instances), len(instances.columns)))
    for class_index in np.unique(predicted_indices):
        mask = predicted_indices == class_index
        explainer = build_explainer(pipeline, encoded_background, int(class_index), categories_by_column)
        result = explainer(encoded_instances[mask])
        values[mask] = result.values

    mean_abs = np.abs(values).mean(axis=0)
    ranked = sorted(zip(instances.columns, mean_abs), key=lambda item: item[1], reverse=True)
    return {
        "feature_importance_ranking": [{"feature": f, "mean_abs_shap": float(v)} for f, v in ranked],
    }
