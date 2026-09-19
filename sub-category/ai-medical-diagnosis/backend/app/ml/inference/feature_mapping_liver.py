"""Maps a visit's patient profile + validated laboratory results onto
indian_liver_patient.csv's 10 features (app/ml/preprocessing/pipeline_liver.py).
Age/Gender come from the patient profile, same pattern as heart_disease's
Age/Sex; every other feature is a liver function test panel value.
"""
from __future__ import annotations

from dataclasses import dataclass

from app.ml.inference.profile_features import age_from_date_of_birth
from app.ml.preprocessing.pipeline_liver import FEATURE_COLUMNS
from app.models.laboratory_result import LaboratoryResult
from app.models.patient import Patient

LAB_TEST_TO_FEATURE = {
    "Total Bilirubin Test": "Total_Bilirubin",
    "Direct Bilirubin Test": "Direct_Bilirubin",
    "Alkaline Phosphatase Test (ALP)": "Alkaline_Phosphotase",
    "Alanine Aminotransferase Test (ALT/SGPT)": "Alamine_Aminotransferase",
    "Aspartate Aminotransferase Test (AST/SGOT)": "Aspartate_Aminotransferase",
    "Total Protein Test": "Total_Protiens",
    "Albumin Test": "Albumin",
    "Albumin/Globulin Ratio Test": "Albumin_and_Globulin_Ratio",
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

    values["Age"] = age_from_date_of_birth(patient.date_of_birth)
    values["Gender"] = _sex_label(patient.sex)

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
