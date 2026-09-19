"""Shared patient-profile feature derivation, used by every condition's
feature-mapping module (feature_mapping_heart_disease.py,
feature_mapping_diabetes.py, ...) so this logic exists in exactly one
place rather than being copy-pasted per condition.
"""
from __future__ import annotations

from datetime import date


def age_from_date_of_birth(date_of_birth: date | None) -> float | None:
    if date_of_birth is None:
        return None
    today = date.today()
    had_birthday_this_year = (today.month, today.day) >= (date_of_birth.month, date_of_birth.day)
    years = today.year - date_of_birth.year - (0 if had_birthday_this_year else 1)
    return float(years)
