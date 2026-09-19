"""Preprocessing pipeline for condition_type=cbc, shared by training
(train_cbc.py) and inference (feature_mapping_cbc.py). Every one of this
dataset's 14 columns is numeric — a single complete-blood-count panel, no
categorical fields.

This is the one multi-class condition in this system (9-way Diagnosis,
not present/absent) — see app/ml/inference/predict.py's module docstring
for how prediction, confidence, and risk generalize to that.
"""
from __future__ import annotations

from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

NUMERIC_FEATURES = [
    "WBC", "LYMp", "NEUTp", "LYMn", "NEUTn", "RBC", "HGB", "HCT",
    "MCV", "MCH", "MCHC", "PLT", "PDW", "PCT",
]
CATEGORICAL_FEATURES: list[str] = []
FEATURE_COLUMNS = NUMERIC_FEATURES + CATEGORICAL_FEATURES
TARGET_COLUMN = "Diagnosis"

PREPROCESSOR_VERSION = "1.0.0"


def build_preprocessor() -> ColumnTransformer:
    numeric_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )
    return ColumnTransformer(
        transformers=[("numeric", numeric_pipeline, NUMERIC_FEATURES)],
        sparse_threshold=0,
    )
