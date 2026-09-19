"""Maps a visit's patient profile + validated laboratory results onto
thyroidDF.csv's 7 features (app/ml/preprocessing/pipeline_thyroid.py). Age/
sex come from the patient profile; TSH/T3/TT4/T4U/FTI are a thyroid
function panel — see dataset_thyroid.py for why this is the feature set
(not the raw file's ~30 columns) and why the target is binary.
"""
from __future__ import annotations

from dataclasses import dataclass

from app.ml.inference.profile_features import age_from_date_of_birth
from app.ml.preprocessing.pipeline_thyroid import FEATURE_COLUMNS
from app.models.laboratory_result import LaboratoryResult
from app.models.patient import Patient

LAB_TEST_TO_FEATURE = {
    "Thyroid Stimulating Hormone Test (TSH)": "TSH",
    "Triiodothyronine Test (T3)": "T3",
    "Total Thyroxine Test (TT4)": "TT4",
    "Thyroxine Utilization Ratio Test (T4U)": "T4U",
    "Free Thyroxine Index Test (FTI)": "FTI",
}


@dataclass
class FeatureVector:
    values: dict[str, float | str | None]

    @property
    def available_feature_count(self) -> int:
        return sum(1 for v in self.values.values() if v is not None)

    @property
    def completeness(self) -> float:
        return self.available_feature_count / len(FEATURE_COLUMNS)

    @property
    def missing_features(self) -> list[str]:
        return sorted(name for name, value in self.values.items() if value is None)


def _sex_label(sex: str | None) -> str | None:
    if sex is None:
        return None
    normalized = sex.strip().lower()
    if normalized in ("male", "m"):
        return "male"
    if normalized in ("female", "f"):
        return "female"
    return None


def _latest_valid_values(laboratory_results: list[LaboratoryResult]) -> dict[str, str]:
    latest: dict[str, str] = {}
    for result in sorted(laboratory_results, key=lambda r: r.created_at):
        if result.validation_status == "valid" and result.value:
            latest[result.test_name] = result.value
    return latest


def build_feature_vector(patient: Patient, laboratory_results: list[LaboratoryResult]) -> FeatureVector:
    values: dict[str, float | str | None] = {name: None for name in FEATURE_COLUMNS}

    values["age"] = age_from_date_of_birth(patient.date_of_birth)
    values["sex"] = _sex_label(patient.sex)

    latest_valid = _latest_valid_values(laboratory_results)
    for test_name, feature_name in LAB_TEST_TO_FEATURE.items():
        raw_value = latest_valid.get(test_name)
        if raw_value is None:
            continue
        try:
            values[feature_name] = float(raw_value)
        except ValueError:
            values[feature_name] = None

    return FeatureVector(values=values)
