"""Preprocessing pipeline for condition_type=thyroid, shared by training
(train_thyroid.py) and inference (feature_mapping_thyroid.py). See
dataset_thyroid.py's module docstring for why the feature set is a
7-column lab panel (age, sex, TSH, T3, TT4, T4U, FTI) rather than the raw
file's ~30 columns, and why the target is binary.
"""
from __future__ import annotations

from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

NUMERIC_FEATURES = ["age", "TSH", "T3", "TT4", "T4U", "FTI"]
CATEGORICAL_FEATURES = ["sex"]
FEATURE_COLUMNS = NUMERIC_FEATURES + CATEGORICAL_FEATURES
TARGET_COLUMN = "Outcome"

PREPROCESSOR_VERSION = "1.0.0"


def build_preprocessor() -> ColumnTransformer:
    numeric_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )
    categorical_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("onehot", OneHotEncoder(handle_unknown="ignore")),
        ]
    )
    return ColumnTransformer(
        transformers=[
            ("numeric", numeric_pipeline, NUMERIC_FEATURES),
            ("categorical", categorical_pipeline, CATEGORICAL_FEATURES),
        ],
        sparse_threshold=0,
    )
