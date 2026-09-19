"""Loads a condition's current registered model pipeline and runs
inference (master prompt §33, §61 "do not retrain during prediction
requests; load artifacts efficiently"). Fails closed — raises
NoTrainedModelError rather than silently faking a prediction — if that
condition has no model registered yet.

**Multi-class generalization**: `predict()` returns every class's
probability, not just "the" positive-class probability — binary
conditions (diabetes/liver/thyroid, trained on 0/1 targets) are just the
2-class case. This is what lets `cbc` (a genuine 9-way diagnosis: Healthy
plus 8 blood-disorder subtypes) share the exact same prediction path as
every binary condition, rather than a parallel "multi-class mode" bolted
on separately — `risk_service.py` and `shap_explainer.py` were updated the
same way, for the same reason.

Binary conditions' raw sklearn class labels (`0`/`1`) are translated to
this project's existing "negative"/"positive" generic vocabulary so every
caller that already speaks that vocabulary (risk_service, the
`_CONDITION_LABELS` human-label maps) keeps working unchanged; a
multi-class condition's raw string class labels (e.g. "Healthy", "Iron
deficiency anemia") are used as-is — there's no single "the positive
class" to translate them to.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import joblib
import pandas as pd

from app.ml.registry import registry


class NoTrainedModelError(RuntimeError):
    """No model is registered yet for this model_name — its
    `train_<condition>.py` has never been run (see
    backend/app/ml/README.md)."""


@lru_cache
def _load_pipeline_cached(version_dir_str: str):
    return joblib.load(Path(version_dir_str) / "model.pkl")


def _current_version_dir(model_name: str) -> Path:
    version_dir = registry.get_current_version_dir(model_name)
    if version_dir is None or not (version_dir / "model.pkl").exists():
        raise NoTrainedModelError(
            f"No trained model is registered yet for '{model_name}'. Run its training "
            "script from backend/ (see backend/app/ml/README.md) before requesting a prediction."
        )
    return version_dir


def current_model_version(model_name: str) -> str:
    return _current_version_dir(model_name).name


def _generic_class_labels(raw_classes) -> list[str]:
    """Maps a fitted pipeline's `classes_` onto this project's generic
    vocabulary: the binary {0, 1} case becomes "negative"/"positive"
    (preserving every existing binary-condition caller's expectations);
    anything else (cbc's 9 string labels) passes through unchanged."""
    raw_set = set(raw_classes.tolist())
    if raw_set == {0, 1}:
        return ["negative" if c == 0 else "positive" for c in raw_classes]
    return [str(c) for c in raw_classes]


def predict(
    model_name: str, feature_columns: list[str], values: dict[str, float | str | None]
) -> tuple[str, dict[str, float]]:
    """Returns (predicted_class, {class: probability, ...}) — the full
    per-class distribution, not just the winning class's number, so a
    doctor-facing view can show e.g. all 9 CBC class probabilities, not
    only the top one. `predicted_class` is always argmax(probabilities).
    Caches the loaded pipeline per model-version directory, so a running
    server only pays the joblib.load() cost once per model version, not
    once per request — a new "current" version (after retraining) is a
    cache miss, loaded fresh."""
    version_dir = _current_version_dir(model_name)
    pipeline = _load_pipeline_cached(str(version_dir))

    row = pd.DataFrame([{name: values[name] for name in feature_columns}])
    raw_proba = pipeline.predict_proba(row)[0]
    generic_labels = _generic_class_labels(pipeline.classes_)

    probabilities = {label: float(p) for label, p in zip(generic_labels, raw_proba)}
    predicted_class = max(probabilities, key=probabilities.get)
    return predicted_class, probabilities
