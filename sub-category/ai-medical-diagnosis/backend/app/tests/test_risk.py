"""GET /api/v1/risk/{prediction_id} (Phase 17, docs/05-api-design.md,
FR-017). Setup mirrors test_explanations.py's heart_disease fixtures (this
project's convention is one self-contained setup per test file).
"""
import numpy as np
import pandas as pd
import pytest
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

from app.ml.preprocessing.pipeline_heart_disease import (
    CATEGORICAL_FEATURES,
    FEATURE_COLUMNS,
    NUMERIC_FEATURES,
    build_preprocessor,
)
from app.services.risk_service import RISK_LEVELS

STRONG_PASSWORD = "a-strong-password-1"
MODEL_NAME = "heart_disease"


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


def _visit_ready_for_prediction(client, headers, raw_text="chest pain during exercise") -> str:
    visit_id = client.post("/api/v1/visits", headers=headers).json()["id"]
    client.post(
        "/api/v1/symptoms",
        json={"visit_id": visit_id, "raw_text": raw_text, "source": "text"},
        headers=headers,
    )
    client.post(
        "/api/v1/laboratory",
        json={
            "visit_id": visit_id,
            "results": [
                {"test_name": "Chest Pain Type Assessment", "value": "typical angina"},
                {"test_name": "Resting Electrocardiogram (ECG)", "value": "normal"},
                {"test_name": "Lipid Panel (Serum Cholesterol)", "value": "210"},
                {"test_name": "Fasting Blood Sugar", "value": "false"},
                {"test_name": "Resting Blood Pressure Measurement", "value": "130"},
                {"test_name": "Exercise ST Depression (Oldpeak)", "value": "1.0"},
                {"test_name": "Exercise ST Segment Slope", "value": "up"},
                {"test_name": "Maximum Heart Rate Assessment", "value": "150"},
            ],
        },
        headers=headers,
    )
    return visit_id


@pytest.fixture
def registered_model(tmp_path, monkeypatch):
    from app.ml.registry import registry

    monkeypatch.setattr(registry, "REGISTRY_DIR", tmp_path)
    monkeypatch.setattr(registry, "_CURRENT_POINTER", tmp_path / "current.json")

    rng = np.random.default_rng(7)
    n = 60
    data = {name: rng.normal(size=n) for name in NUMERIC_FEATURES}
    for name in CATEGORICAL_FEATURES:
        data[name] = rng.choice(["a", "b"], size=n)
    X = pd.DataFrame(data)[FEATURE_COLUMNS]
    y = rng.integers(0, 2, size=n)

    pipeline = Pipeline(steps=[("preprocessor", build_preprocessor()), ("model", LogisticRegression())])
    pipeline.fit(X, y)

    version, version_dir = registry.new_version_dir(MODEL_NAME)
    import joblib

    joblib.dump(pipeline, version_dir / "model.pkl")
    registry.write_background_sample(version_dir, X.sample(n=20, random_state=1).reset_index(drop=True))
    registry.mark_current(MODEL_NAME, version_dir)

    return version


def test_risk_assessment_available_immediately_after_prediction(client, registered_model):
    headers = _register_and_login(client)
    visit_id = _visit_ready_for_prediction(client, headers)

    prediction_response = client.post("/api/v1/predictions", json={"visit_id": visit_id}, headers=headers)
    assert prediction_response.status_code == 201
    prediction_id = prediction_response.json()["id"]

    response = client.get(f"/api/v1/risk/{prediction_id}", headers=headers)
    assert response.status_code == 200
    body = response.json()
    assert body["prediction_id"] == prediction_id
    assert body["risk_level"] in RISK_LEVELS
    assert isinstance(body["requires_professional_review"], bool)
    assert isinstance(body["reason"], str) and body["reason"]

    # requires_professional_review on the prediction response itself now
    # reflects this same risk assessment (Phase 17), not just the raw
    # visit-level emergency flag directly.
    assert prediction_response.json()["requires_professional_review"] == body["requires_professional_review"]


def test_risk_assessment_is_high_when_emergency_flagged(client, registered_model):
    headers = _register_and_login(client)
    # "severe" (a recognized severity keyword, symptom_service.py) +
    # "chest pain" (a recognized symptom phrase, symptom_synonyms.json)
    # together match EMERGENCY-001 (min_severity "severe") in
    # app/rules/emergency_patterns.json.
    visit_id = _visit_ready_for_prediction(client, headers, raw_text="severe chest pain")

    prediction_response = client.post("/api/v1/predictions", json={"visit_id": visit_id}, headers=headers)
    assert prediction_response.json()["requires_professional_review"] is True
    prediction_id = prediction_response.json()["id"]

    response = client.get(f"/api/v1/risk/{prediction_id}", headers=headers)
    body = response.json()
    assert body["risk_level"] == "HIGH"
    assert body["requires_professional_review"] is True
    assert "emergency" in body["reason"].lower()


def test_risk_assessment_rejects_visit_owned_by_another_patient(client, registered_model):
    headers_a = _register_and_login(client, email="a@example.com")
    visit_id = _visit_ready_for_prediction(client, headers_a)
    prediction_response = client.post("/api/v1/predictions", json={"visit_id": visit_id}, headers=headers_a)
    prediction_id = prediction_response.json()["id"]

    headers_b = _register_and_login(client, email="b@example.com")
    response = client.get(f"/api/v1/risk/{prediction_id}", headers=headers_b)
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "PREDICTION_NOT_FOUND"


def test_risk_assessment_for_unknown_prediction_id_returns_404(client, registered_model):
    headers = _register_and_login(client)
    response = client.get("/api/v1/risk/00000000-0000-0000-0000-000000000000", headers=headers)
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "PREDICTION_NOT_FOUND"
