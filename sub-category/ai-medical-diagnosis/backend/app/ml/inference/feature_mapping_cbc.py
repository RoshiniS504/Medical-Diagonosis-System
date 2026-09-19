"""Maps a visit's validated laboratory results onto
diagnosed_cbc_data_v4.csv's 14 complete-blood-count features
(app/ml/preprocessing/pipeline_cbc.py). No patient-profile field is used —
every feature comes from one CBC panel lab entry.
"""
from __future__ import annotations

from dataclasses import dataclass

from app.ml.preprocessing.pipeline_cbc import FEATURE_COLUMNS
from app.models.laboratory_result import LaboratoryResult
from app.models.patient import Patient

LAB_TEST_TO_FEATURE = {
    "White Blood Cell Count (WBC)": "WBC",
    "Lymphocyte Percentage (LYM%)": "LYMp",
    "Neutrophil Percentage (NEUT%)": "NEUTp",
    "Lymphocyte Count (LYM#)": "LYMn",
    "Neutrophil Count (NEUT#)": "NEUTn",
    "Red Blood Cell Count (RBC)": "RBC",
    "Hemoglobin (HGB)": "HGB",
    "Hematocrit (HCT)": "HCT",
    "Mean Corpuscular Volume (MCV)": "MCV",
    "Mean Corpuscular Hemoglobin (MCH)": "MCH",
    "Mean Corpuscular Hemoglobin Concentration (MCHC)": "MCHC",
    "Platelet Count (PLT)": "PLT",
    "Platelet Distribution Width (PDW)": "PDW",
    "Plateletcrit (PCT)": "PCT",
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


def _latest_valid_values(laboratory_results: list[LaboratoryResult]) -> dict[str, str]:
    latest: dict[str, str] = {}
    for result in sorted(laboratory_results, key=lambda r: r.created_at):
        if result.validation_status == "valid" and result.value:
            latest[result.test_name] = result.value
    return latest


def build_feature_vector(patient: Patient, laboratory_results: list[LaboratoryResult]) -> FeatureVector:
    values: dict[str, float | str | None] = {name: None for name in FEATURE_COLUMNS}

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
