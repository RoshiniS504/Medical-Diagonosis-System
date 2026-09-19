"""Preprocessing pipeline for condition_type=diabetes, shared by training
(train_diabetes.py) and inference (feature_mapping_diabetes.py). Rebuilt
for the new HbA1c/blood-glucose-based dataset (dataset_diabetes.py) — the
previous Pima-dataset feature set (Pregnancies/SkinThickness/Insulin/
DiabetesPedigreeFunction) no longer applies.

`gender` comes from the patient profile; `hypertension` and `heart_disease`
are the dataset's own comorbidity history flags (0/1, kept numeric — see
heart_disease's own FastingBS for the same "already-numeric binary stays
numeric" rule); `smoking_history` is genuinely categorical.
"""
from __future__ import annotations

from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

NUMERIC_FEATURES = ["age", "hypertension", "heart_disease", "bmi", "HbA1c_level", "blood_glucose_level"]
CATEGORICAL_FEATURES = ["gender", "smoking_history"]
FEATURE_COLUMNS = NUMERIC_FEATURES + CATEGORICAL_FEATURES
TARGET_COLUMN = "Outcome"

PREPROCESSOR_VERSION = "2.0.0"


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
