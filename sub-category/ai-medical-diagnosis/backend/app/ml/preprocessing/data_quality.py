"""Data quality / governance report (master prompt §18-20), generic across
conditions. Run via each condition's own entry point, e.g.:

    python -m app.ml.training.train_heart_disease

Produces exactly the statistics each condition's dataset section in
docs/06-dataset.md needs — no number in those docs is estimated instead of
computed here. Assumes any dataset-specific cleaning (e.g. zero-as-missing
sentinels) has already been applied by the caller's own dataset-loading
module before this runs, so missing-value counts reflect real missingness.
"""
from __future__ import annotations

import pandas as pd


def build_report(df: pd.DataFrame, target_column: str) -> dict:
    class_distribution = df[target_column].value_counts().sort_index()

    return {
        "record_count": len(df),
        "feature_count": len(df.columns) - 1,
        "missing_values_by_column": {k: int(v) for k, v in df.isna().sum().to_dict().items()},
        "duplicate_record_count": int(df.duplicated().sum()),
        "class_distribution": {str(k): int(v) for k, v in class_distribution.items()},
    }
