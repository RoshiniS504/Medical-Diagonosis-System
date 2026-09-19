"""Train, evaluate, and register the diabetes prediction model (master
prompt §21-30), using the user-supplied `diabetes_prediction_dataset.csv`
(backend/app/ml/datasets/diabetes/diabetes_prediction_dataset.csv) — no
network fetch. Rebuilt onto a different, much larger (100,000-row) dataset
with a different feature set than this project used previously — see
pipeline_diabetes.py's module docstring.

Run from the `backend/` directory (so `app` resolves as a package):

    python -m app.ml.training.train_diabetes

Same structure as train_heart_disease.py — see that file's docstring and
backend/app/ml/README.md for the full behavior (dataset quality report,
train/val/test split, model comparison, calibration, registry write).
Prints every statistic and metric it computes; paste that output into
docs/06-dataset.md, docs/07-data-dictionary.md, and
docs/09-model-evaluation.md in place of their diabetes placeholders — never
estimate those numbers instead of running this (master prompt §91).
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

from app.ml.evaluation.metrics import compute_metrics
from app.ml.explainability.shap_explainer import BACKGROUND_SAMPLE_SIZE, compute_global_explanation
from app.ml.preprocessing.data_quality import build_report
from app.ml.preprocessing.dataset_diabetes import load_raw_dataset
from app.ml.preprocessing.pipeline_diabetes import (
    FEATURE_COLUMNS,
    PREPROCESSOR_VERSION,
    TARGET_COLUMN,
    build_preprocessor,
)
from app.ml.registry import registry

RANDOM_SEED = 42
MODEL_NAME = "diabetes"
DATASET_VERSION = "user-supplied-diabetes_prediction_dataset.csv-1.0"
FEATURE_VERSION = "2.0.0"

CANDIDATE_MODELS = {
    "logistic_regression": LogisticRegression(max_iter=1000, random_state=RANDOM_SEED),
    "random_forest": RandomForestClassifier(n_estimators=200, random_state=RANDOM_SEED),
    "gradient_boosting": GradientBoostingClassifier(random_state=RANDOM_SEED),
}


def main() -> None:
    random.seed(RANDOM_SEED)
    np.random.seed(RANDOM_SEED)

    raw = load_raw_dataset()
    quality_report = build_report(raw, TARGET_COLUMN)
    print("=== Dataset quality report (paste into docs/06-dataset.md / 07-data-dictionary.md) ===")
    print(json.dumps(quality_report, indent=2))

    df = raw.dropna(subset=FEATURE_COLUMNS + [TARGET_COLUMN])
    dropped = len(raw) - len(df)
    if dropped:
        print(f"\nDropped {dropped} row(s) with missing required feature/target values.")

    X = df[FEATURE_COLUMNS]
    y = df[TARGET_COLUMN]

    X_train, X_temp, y_train, y_temp = train_test_split(
        X, y, test_size=0.4, random_state=RANDOM_SEED, stratify=y
    )
    X_val, X_test, y_val, y_test = train_test_split(
        X_temp, y_temp, test_size=0.5, random_state=RANDOM_SEED, stratify=y_temp
    )
    print(f"\nSplit sizes — train: {len(X_train)}, validation: {len(X_val)}, test: {len(X_test)}")

    comparison: dict[str, dict] = {}
    fitted_pipelines: dict[str, Pipeline] = {}

    for name, estimator in CANDIDATE_MODELS.items():
        pipeline = Pipeline(steps=[("preprocessor", build_preprocessor()), ("model", estimator)])
        pipeline.fit(X_train, y_train)

        val_pred = pipeline.predict(X_val)
        val_proba = pipeline.predict_proba(X_val)[:, 1]
        comparison[name] = compute_metrics(y_val, val_pred, val_proba)
        fitted_pipelines[name] = pipeline

        print(f"\n=== {name} (validation set) ===")
        print(json.dumps(comparison[name], indent=2))

    model_order = list(CANDIDATE_MODELS)
    ranked = sorted(
        comparison.items(),
        key=lambda item: (item[1]["roc_auc"], -model_order.index(item[0])),
        reverse=True,
    )
    selected_name = ranked[0][0]
    uncalibrated_pipeline = fitted_pipelines[selected_name]
    print(f"\nSelected model: {selected_name} (highest validation ROC-AUC)")

    calibrated_estimator = CalibratedClassifierCV(clone(CANDIDATE_MODELS[selected_name]), method="sigmoid", cv=5)
    calibrated_pipeline = Pipeline(steps=[("preprocessor", build_preprocessor()), ("model", calibrated_estimator)])
    calibrated_pipeline.fit(X_train, y_train)

    val_pred_calibrated = calibrated_pipeline.predict(X_val)
    val_proba_calibrated = calibrated_pipeline.predict_proba(X_val)[:, 1]
    calibrated_val_metrics = compute_metrics(y_val, val_pred_calibrated, val_proba_calibrated)
    print("\n=== Calibrated model (validation set) ===")
    print(json.dumps(calibrated_val_metrics, indent=2))

    test_pred = calibrated_pipeline.predict(X_test)
    test_proba = calibrated_pipeline.predict_proba(X_test)[:, 1]
    test_metrics = compute_metrics(y_test, test_pred, test_proba)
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

    # SHAP (Phase 16, docs/10-xai-methodology.md): background/masker
    # sample from the training set, and a global feature-importance
    # ranking computed once here over a sample of the validation set.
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

    print(
        "\nNext: paste the reports above into docs/06-dataset.md, "
        "docs/07-data-dictionary.md, and docs/09-model-evaluation.md in "
        "place of their current placeholders."
    )


if __name__ == "__main__":
    main()
