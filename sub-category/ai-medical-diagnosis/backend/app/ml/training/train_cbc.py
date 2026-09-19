"""Train, evaluate, and register the CBC (complete blood count) blood
disorder classification model, using the user-supplied
`diagnosed_cbc_data_v4.csv`
(backend/app/ml/datasets/cbc/diagnosed_cbc_data_v4.csv) — no network
fetch.

**The one genuinely multi-class condition in this system** — 9-way
Diagnosis (Healthy + 8 blood disorder subtypes), not present/absent. Model
selection and evaluation use `compute_multiclass_metrics` (macro F1, not
ROC-AUC — there's no single-number ROC-AUC for >2 classes worth the same
trust) instead of `compute_metrics`; everything else (train/val/test
split, model comparison, sigmoid calibration via `CalibratedClassifierCV`
— which supports multi-class natively — SHAP background/global
explanation) follows the same structure as every other condition's
training script.

Run from the `backend/` directory:

    python -m app.ml.training.train_cbc
"""
from __future__ import annotations

import json
import platform
import random
import sys
from importlib.metadata import version as pkg_version

import numpy as np
from sklearn.base import clone
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

from app.ml.evaluation.metrics import compute_multiclass_metrics
from app.ml.explainability.shap_explainer import BACKGROUND_SAMPLE_SIZE, compute_global_explanation
from app.ml.preprocessing.data_quality import build_report
from app.ml.preprocessing.dataset_cbc import load_raw_dataset
from app.ml.preprocessing.pipeline_cbc import (
    FEATURE_COLUMNS,
    PREPROCESSOR_VERSION,
    TARGET_COLUMN,
    build_preprocessor,
)
from app.ml.registry import registry

RANDOM_SEED = 42
MODEL_NAME = "cbc"
DATASET_VERSION = "user-supplied-diagnosed_cbc_data_v4.csv-1.0"
FEATURE_VERSION = "1.0.0"

CANDIDATE_MODELS = {
    "logistic_regression": LogisticRegression(max_iter=2000, random_state=RANDOM_SEED),
    "random_forest": RandomForestClassifier(n_estimators=200, random_state=RANDOM_SEED),
    "gradient_boosting": GradientBoostingClassifier(random_state=RANDOM_SEED),
}


def main() -> None:
    random.seed(RANDOM_SEED)
    np.random.seed(RANDOM_SEED)

    raw = load_raw_dataset()
    quality_report = build_report(raw, TARGET_COLUMN)
    print("=== Dataset quality report ===")
    print(json.dumps(quality_report, indent=2))

    df = raw.dropna(subset=FEATURE_COLUMNS + [TARGET_COLUMN])
    dropped = len(raw) - len(df)
    if dropped:
        print(f"\nDropped {dropped} row(s) with missing required feature/target values.")

    X = df[FEATURE_COLUMNS]
    y = df[TARGET_COLUMN]

    # The rarest class (Leukemia with thrombocytopenia) has only 11 rows —
    # stratified splitting still works but is stated plainly here as a
    # real limitation of this dataset, not hidden (docs/19-risk-register.md
    # convention: small/thin classes get named, never silently absorbed).
    X_train, X_temp, y_train, y_temp = train_test_split(
        X, y, test_size=0.4, random_state=RANDOM_SEED, stratify=y
    )
    X_val, X_test, y_val, y_test = train_test_split(
        X_temp, y_temp, test_size=0.5, random_state=RANDOM_SEED, stratify=y_temp
    )
    print(f"\nSplit sizes — train: {len(X_train)}, validation: {len(X_val)}, test: {len(X_test)}")
    print(f"Class distribution (full dataset): {y.value_counts().to_dict()}")

    comparison: dict[str, dict] = {}
    fitted_pipelines: dict[str, Pipeline] = {}

    for name, estimator in CANDIDATE_MODELS.items():
        pipeline = Pipeline(steps=[("preprocessor", build_preprocessor()), ("model", estimator)])
        pipeline.fit(X_train, y_train)

        val_pred = pipeline.predict(X_val)
        val_proba = pipeline.predict_proba(X_val)
        comparison[name] = compute_multiclass_metrics(y_val, val_pred, val_proba, pipeline.classes_.tolist())
        fitted_pipelines[name] = pipeline

        print(f"\n=== {name} (validation set) ===")
        print(json.dumps(comparison[name], indent=2))

    model_order = list(CANDIDATE_MODELS)
    ranked = sorted(
        comparison.items(),
        key=lambda item: (item[1]["macro_f1"], -model_order.index(item[0])),
        reverse=True,
    )
    selected_name = ranked[0][0]
    uncalibrated_pipeline = fitted_pipelines[selected_name]
    print(f"\nSelected model: {selected_name} (highest validation macro F1)")

    calibrated_estimator = CalibratedClassifierCV(clone(CANDIDATE_MODELS[selected_name]), method="sigmoid", cv=5)
    calibrated_pipeline = Pipeline(steps=[("preprocessor", build_preprocessor()), ("model", calibrated_estimator)])
    calibrated_pipeline.fit(X_train, y_train)

    val_pred_calibrated = calibrated_pipeline.predict(X_val)
    val_proba_calibrated = calibrated_pipeline.predict_proba(X_val)
    calibrated_val_metrics = compute_multiclass_metrics(
        y_val, val_pred_calibrated, val_proba_calibrated, calibrated_pipeline.classes_.tolist()
    )
    print("\n=== Calibrated model (validation set) ===")
    print(json.dumps(calibrated_val_metrics, indent=2))

    test_pred = calibrated_pipeline.predict(X_test)
    test_proba = calibrated_pipeline.predict_proba(X_test)
    test_metrics = compute_multiclass_metrics(y_test, test_pred, test_proba, calibrated_pipeline.classes_.tolist())
    print("\n=== Final test-set evaluation (calibrated selected model) ===")
    print(json.dumps(test_metrics, indent=2))

    version, version_dir = registry.new_version_dir(MODEL_NAME)

    import joblib

    joblib.dump(calibrated_pipeline, version_dir / "model.pkl")

    hyperparameters = {
        k: str(v) for k, v in uncalibrated_pipeline.named_steps["model"].get_params().items()
    }

    metadata = {
        "model_name": MODEL_NAME,
        "model_version": version,
        "algorithm": selected_name,
        "dataset_version": DATASET_VERSION,
        "feature_version": FEATURE_VERSION,
        "preprocessor_version": PREPROCESSOR_VERSION,
        "feature_columns": FEATURE_COLUMNS,
        "target_column": TARGET_COLUMN,
        "target_classes": calibrated_pipeline.classes_.tolist(),
        "hyperparameters": hyperparameters,
        "calibration_method": "sigmoid (Platt scaling) via CalibratedClassifierCV, cv=5",
        "random_seed": RANDOM_SEED,
        "python_version": sys.version,
        "platform": platform.platform(),
        "package_versions": {
            pkg: pkg_version(pkg) for pkg in ("scikit-learn", "pandas", "numpy", "joblib")
        },
        "status": "active",
    }
    registry.write_metadata(version_dir, metadata)

    evaluation = {
        "validation_comparison_uncalibrated": comparison,
        "selected_model": selected_name,
        "validation_evaluation_calibrated": calibrated_val_metrics,
        "test_set_evaluation_calibrated": test_metrics,
        "dataset_quality_report": quality_report,
        "split_sizes": {"train": len(X_train), "validation": len(X_val), "test": len(X_test)},
    }
    registry.write_evaluation(version_dir, evaluation)

    background_sample = X_train.sample(
        n=min(BACKGROUND_SAMPLE_SIZE, len(X_train)), random_state=RANDOM_SEED
    ).reset_index(drop=True)
    registry.write_background_sample(version_dir, background_sample)

    global_instances = X_val.sample(
        n=min(BACKGROUND_SAMPLE_SIZE, len(X_val)), random_state=RANDOM_SEED
    ).reset_index(drop=True)
    global_explanation = compute_global_explanation(calibrated_pipeline, background_sample, global_instances)
    registry.write_global_explanation(version_dir, global_explanation)
    print("\n=== Global SHAP feature importance (validation-set sample) ===")
    print(json.dumps(global_explanation, indent=2))

    registry.mark_current(MODEL_NAME, version_dir)
    print(f"\nArtifacts written to {version_dir}")

    try:
        from app.db.database import SessionLocal
        from app.models.prediction_explanation import PredictionExplanation
        from app.services import model_registry_service

        db = SessionLocal()
        try:
            model_version_row = model_registry_service.register_version(
                db,
                model_name=MODEL_NAME,
                version=version,
                algorithm=selected_name,
                dataset_version=DATASET_VERSION,
                feature_version=FEATURE_VERSION,
                hyperparameters=hyperparameters,
                evaluation_metrics=evaluation,
            )
            print("Registered in the model_versions table.")

            db.add(
                PredictionExplanation(
                    model_version_id=model_version_row.id,
                    explanation_type="global",
                    shap_values=global_explanation,
                )
            )
            db.commit()
            print("Registered the global SHAP explanation in the prediction_explanations table.")
        finally:
            db.close()
    except Exception as exc:
        print(f"\nCould not register in the database (is PostgreSQL running?): {exc}")
        print("The file artifacts above were still written successfully.")


if __name__ == "__main__":
    main()
