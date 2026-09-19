"""Loads backend/app/ml/datasets/diabetes/diabetes_prediction_dataset.csv
— a different, much larger (100,000-row) diabetes dataset than this
project used previously (the 768-row Pima Indians dataset), with a
different feature set entirely (HbA1c/blood glucose based, not
Pregnancies/SkinThickness/Insulin-based). No zero-as-missing quirk: this
dataset's own encoding uses "No Info" for missing `smoking_history`
directly as a string, and every numeric column is a plausible real value.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

CSV_PATH = Path(__file__).resolve().parent.parent / "datasets" / "diabetes" / "diabetes_prediction_dataset.csv"

TARGET_COLUMN = "Outcome"


def load_raw_dataset() -> pd.DataFrame:
    df = pd.read_csv(CSV_PATH)
    df = df.rename(columns={"diabetes": TARGET_COLUMN})
    # Raw values are "Female"/"Male"/"Other" — lowercased to match
    # patient.sex's own stored representation.
    df["gender"] = df["gender"].str.lower()
    # The dataset's own sentinel for "not recorded" — treated as a genuine
    # missing value like every other condition's data-quality handling,
    # not silently folded into one of the real smoking-history categories.
    df["smoking_history"] = df["smoking_history"].replace("No Info", np.nan)
    return df
