"""The diabetes feature-mapping layer (docs/07-data-dictionary.md)."""
from datetime import date, datetime, timezone

from app.ml.inference.feature_mapping_diabetes import build_feature_vector
from app.ml.preprocessing.pipeline_diabetes import FEATURE_COLUMNS
from app.models.laboratory_result import LaboratoryResult
from app.models.patient import Patient


def _lab_row(test_name: str, value: str, status: str = "valid") -> LaboratoryResult:
    return LaboratoryResult(
        test_name=test_name, value=value, validation_status=status, created_at=datetime.now(timezone.utc)
    )


def test_age_computed_from_date_of_birth():
    patient = Patient(full_name="Test", date_of_birth=date(1985, 1, 1))
    vector = build_feature_vector(patient, [])
    assert vector.values["Age"] == float(date.today().year - 1985)


def test_lab_values_map_onto_correct_features():
    patient = Patient(full_name="Test", date_of_birth=None)
    labs = [
        _lab_row("Fasting Glucose Test", "120"),
        _lab_row("Blood Pressure Measurement", "70"),
        _lab_row("Skinfold Thickness Measurement", "20"),
        _lab_row("Serum Insulin Test", "80"),
        _lab_row("Body Mass Index (BMI) Measurement", "28.5"),
        _lab_row("Diabetes Pedigree (Family History) Score", "0.5"),
        _lab_row("Pregnancy History (Count)", "3"),
    ]
    vector = build_feature_vector(patient, labs)
    assert vector.values["Glucose"] == 120.0
    assert vector.values["BloodPressure"] == 70.0
    assert vector.values["SkinThickness"] == 20.0
    assert vector.values["Insulin"] == 80.0
    assert vector.values["BMI"] == 28.5
    assert vector.values["DiabetesPedigreeFunction"] == 0.5
    assert vector.values["Pregnancies"] == 3.0


def test_invalid_lab_results_are_ignored():
    patient = Patient(full_name="Test", date_of_birth=None)
    labs = [_lab_row("Fasting Glucose Test", "0", status="invalid")]
    vector = build_feature_vector(patient, labs)
    assert vector.values["Glucose"] is None


def test_all_eight_features_derivable_given_complete_data():
    patient = Patient(full_name="Test", date_of_birth=date(1985, 1, 1))
    labs = [
        _lab_row("Fasting Glucose Test", "120"),
        _lab_row("Blood Pressure Measurement", "70"),
        _lab_row("Skinfold Thickness Measurement", "20"),
        _lab_row("Serum Insulin Test", "80"),
        _lab_row("Body Mass Index (BMI) Measurement", "28.5"),
        _lab_row("Diabetes Pedigree (Family History) Score", "0.5"),
        _lab_row("Pregnancy History (Count)", "3"),
    ]
    vector = build_feature_vector(patient, labs)
    assert vector.missing_features == []
    assert vector.completeness == 1.0


def test_completeness_reflects_available_feature_ratio():
    patient = Patient(full_name="Test", date_of_birth=date(1985, 1, 1))
    vector = build_feature_vector(patient, [])
    assert vector.completeness == 1 / len(FEATURE_COLUMNS)  # only Age available
