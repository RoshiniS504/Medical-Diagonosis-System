"""Maps a visit's patient profile + validated laboratory results onto
diabetes_prediction_dataset.csv's 8 features
(app/ml/preprocessing/pipeline_diabetes.py). Rebuilt for the new HbA1c/
blood-glucose-based dataset — see pipeline_diabetes.py for why the feature
set changed from the previous Pima-dataset mapping.

`hypertension` and `heart_disease` are recorded the same way heart_disease's
own FastingBS is (§17's true/false-lab-entry pattern): a lab-entry
categorical answer, converted to the dataset's 0/1 numeric encoding, not a
free-text history field.
"""
from __future__ import annotations

from dataclasses import dataclass

from app.ml.inference.profile_features import age_from_date_of_birth
from app.ml.preprocessing.pipeline_diabetes import FEATURE_COLUMNS
from app.models.laboratory_result import LaboratoryResult
from app.models.patient import Patient

LAB_TEST_TO_FEATURE = {
    "HbA1c Test": "HbA1c_level",
    "Fasting Blood Glucose Test": "blood_glucose_level",
    "Body Mass Index (BMI) Measurement": "bmi",
    "Smoking History Assessment": "smoking_history",
}
_TRUE_FALSE_LAB_TEST_TO_FEATURE = {
    "Hypertension History": "hypertension",
    "Heart Disease History": "heart_disease",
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


def _gender_label(gender: str | None) -> str | None:
    if gender is None:
        return None
    normalized = gender.strip().lower()
    if normalized in ("male", "m", "female", "f", "other"):
        return "male" if normalized in ("male", "m") else "female" if normalized in ("female", "f") else "other"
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
    values["gender"] = _gender_label(patient.sex)

    latest_valid = _latest_valid_values(laboratory_results)

    for test_name, feature_name in LAB_TEST_TO_FEATURE.items():
        raw_value = latest_valid.get(test_name)
        if raw_value is None:
            continue
        if feature_name == "smoking_history":
            values[feature_name] = raw_value.strip().lower()
            continue
        try:
            values[feature_name] = float(raw_value)
        except ValueError:
            values[feature_name] = None

    for test_name, feature_name in _TRUE_FALSE_LAB_TEST_TO_FEATURE.items():
        raw_value = latest_valid.get(test_name)
        if raw_value is None:
            continue
        normalized = raw_value.strip().lower()
        if normalized == "true":
            values[feature_name] = 1.0
        elif normalized == "false":
            values[feature_name] = 0.0

    return FeatureVector(values=values)
