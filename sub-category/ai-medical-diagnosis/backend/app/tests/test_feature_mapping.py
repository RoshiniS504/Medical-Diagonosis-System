"""The heart-disease feature-mapping layer (docs/07-data-dictionary.md).

Includes a contract test guarding against category-label drift between
app/ml/preprocessing/labels_heart_disease.py (training) and
app/rules/heart_disease/lab_reference_ranges.json (laboratory validation)
— these are maintained independently by design (the rule/lab layer must
work even before any model is ever trained) but must produce identical
category strings, or a real prediction would silently mis-map a lab value
onto the wrong training category (docs/14-testing.md).
"""
import json
from datetime import date, datetime, timezone
from pathlib import Path

from app.ml.inference.feature_mapping_heart_disease import build_feature_vector
from app.ml.preprocessing.labels_heart_disease import CHEST_PAIN_LABELS, RESTING_ECG_LABELS, ST_SLOPE_LABELS
from app.ml.preprocessing.pipeline_heart_disease import FEATURE_COLUMNS
from app.models.laboratory_result import LaboratoryResult
from app.models.patient import Patient
from app.models.symptom import Symptom, VisitSymptom

_LAB_CONFIG_PATH = (
    Path(__file__).resolve().parent.parent / "rules" / "heart_disease" / "lab_reference_ranges.json"
)


def _lab_config() -> dict:
    with open(_LAB_CONFIG_PATH, encoding="utf-8") as f:
        return json.load(f)


def test_chest_pain_lab_allowed_values_match_labels_exactly():
    config = _lab_config()
    entry = next(t for t in config["tests"] if t["test_name"] == "Chest Pain Type Assessment")
    assert set(entry["allowed_values"]) == set(CHEST_PAIN_LABELS.values())


def test_ecg_lab_allowed_values_match_labels_exactly():
    config = _lab_config()
    entry = next(t for t in config["tests"] if t["test_name"] == "Resting Electrocardiogram (ECG)")
    assert set(entry["allowed_values"]) == set(RESTING_ECG_LABELS.values())


def test_st_slope_lab_allowed_values_match_labels_exactly():
    config = _lab_config()
    entry = next(t for t in config["tests"] if t["test_name"] == "Exercise ST Segment Slope")
    assert set(entry["allowed_values"]) == set(ST_SLOPE_LABELS.values())


def _symptom_row(name: str) -> VisitSymptom:
    row = VisitSymptom(source="text")
    row.symptom = Symptom(name=name)
    return row


def _lab_row(test_name: str, value: str, status: str = "valid") -> LaboratoryResult:
    # created_at is a server_default — populated on DB read, not on plain
    # construction, but build_feature_vector sorts by it, so it must be set
    # explicitly for these unpersisted, in-memory test objects.
    return LaboratoryResult(
        test_name=test_name, value=value, validation_status=status, created_at=datetime.now(timezone.utc)
    )


def test_age_computed_from_date_of_birth():
    # Jan 1 guarantees "already had this year's birthday" regardless of
    # what today's date actually is, so the expected age is deterministic.
    patient = Patient(full_name="Test", date_of_birth=date(1990, 1, 1), sex="male")
    vector = build_feature_vector(patient, [], [])
    assert vector.values["Age"] == float(date.today().year - 1990)


def test_age_missing_when_date_of_birth_absent():
    patient = Patient(full_name="Test", date_of_birth=None, sex="male")
    vector = build_feature_vector(patient, [], [])
    assert vector.values["Age"] is None


def test_exercise_angina_yes_when_symptom_present():
    patient = Patient(full_name="Test", date_of_birth=None, sex=None)
    vector = build_feature_vector(patient, [_symptom_row("exercise induced angina")], [])
    assert vector.values["ExerciseAngina"] == "yes"


def test_exercise_angina_no_when_symptom_absent():
    patient = Patient(full_name="Test", date_of_birth=None, sex=None)
    vector = build_feature_vector(patient, [], [])
    assert vector.values["ExerciseAngina"] == "no"


def test_fasting_blood_sugar_converts_categorical_to_numeric():
    patient = Patient(full_name="Test", date_of_birth=None, sex=None)
    true_case = build_feature_vector(patient, [], [_lab_row("Fasting Blood Sugar", "true")])
    false_case = build_feature_vector(patient, [], [_lab_row("Fasting Blood Sugar", "false")])
    assert true_case.values["FastingBS"] == 1.0
    assert false_case.values["FastingBS"] == 0.0


def test_categorical_labs_pass_through_lowercased():
    labs = [
        _lab_row("Chest Pain Type Assessment", "Atypical Angina"),
        _lab_row("Resting Electrocardiogram (ECG)", "Normal"),
        _lab_row("Exercise ST Segment Slope", "Flat"),
    ]
    patient = Patient(full_name="Test", date_of_birth=None, sex=None)
    vector = build_feature_vector(patient, [], labs)
    assert vector.values["ChestPainType"] == "atypical angina"
    assert vector.values["RestingECG"] == "normal"
    assert vector.values["ST_Slope"] == "flat"


def test_invalid_lab_results_are_ignored():
    patient = Patient(full_name="Test", date_of_birth=None, sex=None)
    labs = [_lab_row("Lipid Panel (Serum Cholesterol)", "9000", status="invalid")]
    vector = build_feature_vector(patient, [], labs)
    assert vector.values["Cholesterol"] is None


def test_all_eleven_features_are_derivable_given_complete_data():
    """Unlike the earlier UCI-file design, this dataset has no permanently
    unmappable feature — with a full profile + symptom + lab picture,
    completeness should reach 1.0."""
    patient = Patient(full_name="Test", date_of_birth=date(1970, 1, 1), sex="male")
    labs = [
        _lab_row("Chest Pain Type Assessment", "typical angina"),
        _lab_row("Resting Blood Pressure Measurement", "130"),
        _lab_row("Lipid Panel (Serum Cholesterol)", "220"),
        _lab_row("Fasting Blood Sugar", "false"),
        _lab_row("Resting Electrocardiogram (ECG)", "normal"),
        _lab_row("Maximum Heart Rate Assessment", "150"),
        _lab_row("Exercise ST Depression (Oldpeak)", "1.2"),
        _lab_row("Exercise ST Segment Slope", "up"),
    ]
    vector = build_feature_vector(patient, [_symptom_row("exercise induced angina")], labs)
    assert vector.missing_features == []
    assert vector.completeness == 1.0


def test_completeness_reflects_available_feature_ratio():
    patient = Patient(full_name="Test", date_of_birth=date(1980, 5, 1), sex="male")
    vector = build_feature_vector(patient, [], [])
    # Only Age, Sex, and the always-defaulted ExerciseAngina are available.
    assert vector.completeness == 3 / len(FEATURE_COLUMNS)
