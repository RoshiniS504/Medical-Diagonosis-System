"""Loads backend/app/ml/datasets/thyroid/thyroidDF.csv (the UCI/Garavan
Institute thyroid disease dataset).

**Deliberate simplification, stated plainly rather than fabricated**: the
raw `target` column has 36+ compound diagnosis codes (e.g. "K", "GK",
"C|I") from a hierarchical codebook this project does not have a verified
copy of. Rather than invent clinical meaning for codes that can't be
independently confirmed, `target` is collapsed to binary here: "-" (the
dataset's own "no condition" code) -> 0, anything else -> 1 ("thyroid
function abnormality detected — refer to an endocrinologist for the
specific subtype"). This matches how this condition is actually used
downstream: patients never see a specific subtype either way (per the
patient-disclosure policy), and a real first-line thyroid panel already
works this way clinically — an abnormal TSH/T3/T4 panel prompts referral
for further, more specific testing, not a same-visit subtype diagnosis.

Only real lab-panel values + profile fields are used as features (age,
sex, TSH, T3, TT4, T4U, FTI) — the dataset's ~20 other columns are binary
patient-history flags (on_thyroxine, pregnant, thyroid_surgery, ...) and
"_measured" indicator columns, neither of which corresponds to a lab test
this platform's laboratory-entry flow can collect, so they're dropped
rather than silently left as unmappable model inputs.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

CSV_PATH = Path(__file__).resolve().parent.parent / "datasets" / "thyroid" / "thyroidDF.csv"

TARGET_COLUMN = "Outcome"

_KEEP_COLUMNS = ["age", "sex", "TSH", "T3", "TT4", "T4U", "FTI", "target"]


def load_raw_dataset() -> pd.DataFrame:
    df = pd.read_csv(CSV_PATH, usecols=_KEEP_COLUMNS)
    df[TARGET_COLUMN] = (df["target"] != "-").astype(int)
    df = df.drop(columns=["target"])
    # Raw values are "F"/"M" — mapped to patient.sex's own "female"/"male"
    # representation (see feature_mapping_thyroid.py).
    df["sex"] = df["sex"].map({"F": "female", "M": "male"})
    # A handful of rows have an implausible age (the raw file has at least
    # one triple-digit typo) — dropped as data-entry errors, not clipped or
    # otherwise silently altered.
    df = df[(df["age"].isna()) | (df["age"] <= 120)]
    return df
