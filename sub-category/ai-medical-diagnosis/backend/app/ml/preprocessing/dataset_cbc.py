"""Loads backend/app/ml/datasets/cbc/diagnosed_cbc_data_v4.csv — a complete
blood count (CBC) panel with a 9-class diagnosis (Healthy + 8 blood
disorder subtypes). No zero-as-missing quirk verified in this dataset —
every numeric column is a real lab value, never a sentinel.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

CSV_PATH = Path(__file__).resolve().parent.parent / "datasets" / "cbc" / "diagnosed_cbc_data_v4.csv"

TARGET_COLUMN = "Diagnosis"


def load_raw_dataset() -> pd.DataFrame:
    return pd.read_csv(CSV_PATH)
