"""Multi-disease expansion Sub-phase B: symptom capture, rule engine,
laboratory validation, and prediction for condition_type=diabetes
(docs/14-testing.md). Generic service mechanics (missing/invalid-value
handling, ownership checks, append-only laboratory history, etc.) are
already covered by the heart_disease test suite
(test_symptoms_and_rules.py, test_laboratory.py) — these tests focus on
what's actually new: diabetes's own config and feature mapping.
"""
import numpy as np
import pandas as pd
import pytest
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

from app.ml.preprocessing.pipeline_diabetes import FEATURE_COLUMNS, NUMERIC_FEATURES, build_preprocessor

STRONG_PASSWORD = "a-strong-password-1"
MODEL_NAME = "diabetes"


def _register_and_login(client, email="patient@example.com") -> dict:
    client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": STRONG_PASSWORD,
            "full_name": "Test Patient",
            "consent": {"notice_version": "1.1", "acknowledged": True},
        },
    )
    login = client.post("/api/v1/auth/login", json={"email": email, "password": STRONG_PASSWORD})
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


def _create_diabetes_visit(client, headers) -> str:
    response = client.post("/api/v1/visits", json={"condition_type": "diabetes"}, headers=headers)
    assert response.status_code == 201
    assert response.json()["condition_type"] == "diabetes"
    return response.json()["id"]


def test_visit_creation_accepts_diabetes_condition_type(client):
    headers = _register_and_login(client)
    _create_diabetes_visit(client, headers)  # asserts inside the helper


def test_diabetes_symptom_triggers_expected_rules(client):
    headers = _register_and_login(client)
    visit_id = _create_diabetes_visit(client, headers)

    response = client.post(
        "/api/v1/symptoms",
        json={"visit_id": visit_id, "raw_text": "excessive thirst and frequent urination", "source": "text"},
        headers=headers,
    )
    assert response.status_code == 201
    body = response.json()

    symptom_names = {s["name"] for s in body["symptoms"]}
    assert {"excessive thirst", "frequent urination"}.issubset(symptom_names)

    test_names = {r["test_name"] for r in body["test_recommendations"]}
    assert "Fasting Glucose Test" in test_names
    assert "Pregnancy History (Count)" in test_names  # RULE-D07 fires on any diabetes symptom

    glucose_rec = next(r for r in body["test_recommendations"] if r["test_name"] == "Fasting Glucose Test")
    assert glucose_rec["rule_id"] == "RULE-D01"
    assert set(glucose_rec["triggering_symptoms"]) == {"excessive thirst", "frequent urination"}


def test_diabetes_laboratory_zero_is_invalid_not_missing(client):
    """Regression coverage for the documented zero-as-missing quirk: a
    submitted "0" for Glucose must be flagged invalid (it's below
    plausible_min), never silently accepted as a real value of zero."""
    headers = _register_and_login(client)
    visit_id = _create_diabetes_visit(client, headers)

    response = client.post(
        "/api/v1/laboratory",
        json={"visit_id": visit_id, "results": [{"test_name": "Fasting Glucose Test", "value": "0"}]},
        headers=headers,
    )
    assert response.json()["results"][0]["validation_status"] == "invalid"


def test_diabetes_laboratory_pregnancy_count_of_zero_is_valid(client):
    """Unlike Glucose, 0 is a real, valid value for Pregnancy History."""
    headers = _register_and_login(client)
    visit_id = _create_diabetes_visit(client, headers)

    response = client.post(
        "/api/v1/laboratory",
        json={"visit_id": visit_id, "results": [{"test_name": "Pregnancy History (Count)", "value": "0"}]},
        headers=headers,
    )
    assert response.json()["results"][0]["validation_status"] == "valid"


@pytest.fixture
def registered_diabetes_model(tmp_path, monkeypatch):
    from app.ml.registry import registry

    monkeypatch.setattr(registry, "REGISTRY_DIR", tmp_path)
    monkeypatch.setattr(registry, "_CURRENT_POINTER", tmp_path / "current.json")

    rng = np.random.default_rng(11)
    n = 60
    data = {name: rng.normal(size=n) for name in NUMERIC_FEATURES}
    X = pd.DataFrame(data)[FEATURE_COLUMNS]
    y = rng.integers(0, 2, size=n)

    pipeline = Pipeline(steps=[("preprocessor", build_preprocessor()), ("model", LogisticRegression())])
    pipeline.fit(X, y)

    version, version_dir = registry.new_version_dir(MODEL_NAME)
    import joblib

    joblib.dump(pipeline, version_dir / "model.pkl")
    # Phase 16: every prediction now generates a SHAP local explanation in
    # the same transaction (app/ml/explainability/shap_explainer.py needs
    # this background sample on disk, or the prediction 503s).
    registry.write_background_sample(version_dir, X.sample(n=20, random_state=1).reset_index(drop=True))
    registry.mark_current(MODEL_NAME, version_dir)

    return version


def test_diabetes_prediction_succeeds_and_persists(client, registered_diabetes_model):
    headers = _register_and_login(client)
    client.patch("/api/v1/patients/me", json={"date_of_birth": "1985-01-01"}, headers=headers)
    visit_id = _create_diabetes_visit(client, headers)

    client.post(
        "/api/v1/symptoms",
        json={"visit_id": visit_id, "raw_text": "excessive thirst", "source": "text"},
        headers=headers,
    )
    client.post(
        "/api/v1/laboratory",
        json={
            "visit_id": visit_id,
            "results": [
                {"test_name": "Fasting Glucose Test", "value": "110"},
                {"test_name": "Pregnancy History (Count)", "value": "2"},
            ],
        },
        headers=headers,
    )

    response = client.post("/api/v1/predictions", json={"visit_id": visit_id}, headers=headers)
    assert response.status_code == 201
    body = response.json()
    assert body["prediction"] in ("diabetes_present", "no_diabetes")
    assert body["model_version"] == registered_diabetes_model
    # Age, Glucose, Pregnancies available; BloodPressure/SkinThickness/
    # Insulin/BMI/DiabetesPedigreeFunction not submitted in this test.
    assert set(body["missing_features"]) == {
        "BloodPressure",
        "SkinThickness",
        "Insulin",
        "BMI",
        "DiabetesPedigreeFunction",
    }
    # feature_completeness here is 3/8 = 0.375, well below
    # COMPLETENESS_THRESHOLD_INSUFFICIENT (0.75 default) — unlike
    # heart_disease (where the "all recommended tests valid" gate caps
    # missingness at Age/Sex alone, 2/11, always above the threshold), a
    # single diabetes symptom can recommend only a handful of the 8 total
    # lab-derived features, so this is a real, deterministic path to
    # INSUFFICIENT_INFORMATION rather than a hypothetical one.
    assert body["feature_completeness"] == 3 / 8
    assert body["confidence_label"] == "INSUFFICIENT_INFORMATION"
    assert body["uncertainty_state"] == "INSUFFICIENT_INFORMATION"


def test_heart_disease_and_diabetes_models_stay_independent(client, registered_diabetes_model):
    """The multi-disease registry bug this session caught and fixed
    (model_registry_service scoping "superseded" by model_name): a
    registered diabetes model must not make heart_disease predictions
    start returning a diabetes model's output, and vice versa — they
    should simply remain independently absent/present."""
    from app.ml.inference import predict as predict_module

    assert predict_module.current_model_version("diabetes") == registered_diabetes_model
    with pytest.raises(predict_module.NoTrainedModelError):
        predict_module.current_model_version("heart_disease")
