"""Loads backend/app/ml/datasets/liver/indian_liver_patient.csv (the
public ILPD — Indian Liver Patient Dataset). `Dataset` is the target:
1 = liver patient, 2 = non-liver patient (verified directly against the
file, not assumed) — remapped to standard 1/0 here so downstream code
always sees "1 = disease present" like every other condition.

`Albumin_and_Globulin_Ratio` has a small number of blank values in the raw
file — left as NaN, never fabricated.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

CSV_PATH = Path(__file__).resolve().parent.parent / "datasets" / "liver" / "indian_liver_patient.csv"

TARGET_COLUMN = "Outcome"


def load_raw_dataset() -> pd.DataFrame:
    df = pd.read_csv(CSV_PATH)
    # Raw encoding: 1 = liver patient, 2 = non-liver patient.
    df[TARGET_COLUMN] = (df["Dataset"] == 1).astype(int)
    df = df.drop(columns=["Dataset"])
    # Raw values are "Male"/"Female" — lowercased to match patient.sex's
    # own stored representation (see feature_mapping_liver.py), same
    # normalization heart_disease's own Sex column goes through.
    df["Gender"] = df["Gender"].str.lower()
    return df
