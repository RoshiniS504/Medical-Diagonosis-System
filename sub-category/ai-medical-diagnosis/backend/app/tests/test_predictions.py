"""Prediction API for condition_type=heart_disease (docs/14-testing.md,
FR-012).

`registered_model` trains a tiny pipeline on synthetic data (not the real
heart.csv) so this suite runs fully offline — it validates the prediction
*pathway* (feature mapping → pipeline invocation → persistence → API
response), never the real model's accuracy. That's docs/09-model-evaluation.md,
filled in only once `train_heart_disease.py` actually runs against the real
data (backend/app/ml/README.md).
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
from app.services.confidence_service import CONFIDENCE_LABELS, UNCERTAINTY_STATES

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


def _visit_ready_for_prediction(client, headers, complete_profile: bool = False) -> str:
    """A visit reporting "chest pain during exercise" — matching both the
    "chest pain" and "exercise induced angina" symptom phrases in one
    submission (app/rules/heart_disease/symptom_synonyms.json), so all 8
    of RULE-H01..H08 fire. All 8 corresponding lab tests are entered with
    valid values. If `complete_profile`, also fills in date_of_birth/sex,
    reaching every one of the 11 features — demonstrating this dataset has
    no permanently-unmappable feature, unlike the earlier UCI-file design
    (PROGRESS.md, docs/19-risk-register.md)."""
    if complete_profile:
        client.patch(
            "/api/v1/patients/me",
            json={"date_of_birth": "1970-01-01", "sex": "male"},
            headers=headers,
        )

    visit_id = client.post("/api/v1/visits", headers=headers).json()["id"]
    client.post(
        "/api/v1/symptoms",
        json={"visit_id": visit_id, "raw_text": "chest pain during exercise", "source": "text"},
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
    # Phase 16: prediction_service.run_prediction now generates a SHAP
    # local explanation in the same transaction as every prediction, which
    # needs this background sample on disk (app/ml/explainability/shap_explainer.py)
    # — without it every prediction in this file would 503 NO_SHAP_BACKGROUND.
    registry.write_background_sample(version_dir, X.sample(n=20, random_state=1).reset_index(drop=True))
    registry.mark_current(MODEL_NAME, version_dir)

    return version


def test_prediction_fails_closed_when_no_model_registered(client, tmp_path, monkeypatch):
    from app.ml.registry import registry

    monkeypatch.setattr(registry, "REGISTRY_DIR", tmp_path)
    monkeypatch.setattr(registry, "_CURRENT_POINTER", tmp_path / "current.json")

    headers = _register_and_login(client)
    visit_id = _visit_ready_for_prediction(client, headers)

    response = client.post("/api/v1/predictions", json={"visit_id": visit_id}, headers=headers)
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "NO_TRAINED_MODEL"


def test_prediction_requires_all_recommended_labs_valid(client):
    headers = _register_and_login(client)
    visit_id = client.post("/api/v1/visits", headers=headers).json()["id"]
    client.post(
        "/api/v1/symptoms",
        json={"visit_id": visit_id, "raw_text": "chest pain", "source": "text"},
        headers=headers,
    )
    # No lab results submitted at all — 5 tests recommended, 0 valid.
    response = client.post("/api/v1/predictions", json={"visit_id": visit_id}, headers=headers)
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "LABORATORY_DATA_INCOMPLETE"


def test_prediction_succeeds_and_persists(client, registered_model):
    headers = _register_and_login(client)
    visit_id = _visit_ready_for_prediction(client, headers)

    response = client.post("/api/v1/predictions", json={"visit_id": visit_id}, headers=headers)
    assert response.status_code == 201
    body = response.json()

    # Phase 16: the response's own row id (needed to call
    # GET /api/v1/explanations/{id}, which — unlike this endpoint — is
    # keyed by prediction id, not visit_id).
    assert body["id"]
    assert body["prediction"] in ("heart_disease_present", "no_heart_disease")
    assert 0.0 <= body["probability"] <= 1.0
    assert body["model_version"] == registered_model
    # This test's patient profile has no date_of_birth/sex set, so Age/Sex
    # are missing — but nothing else should be (unlike the earlier
    # UCI-file design, this dataset has no permanently-unmappable feature).
    assert set(body["missing_features"]) == {"Age", "Sex"}
    assert body["feature_completeness"] == 9 / 11
    # feature_completeness (9/11 ≈ 0.818) clears COMPLETENESS_THRESHOLD_INSUFFICIENT
    # (0.75 default), so a real HIGH/MODERATE/LOW label is expected here —
    # the exact one depends on this fixture's randomly-fit LogisticRegression
    # probability, which this offline suite can't predict without running it,
    # so only membership + label/state consistency is asserted (Phase 15,
    # app/services/confidence_service.py).
    assert body["confidence_label"] in CONFIDENCE_LABELS
    assert body["confidence_label"] != "INSUFFICIENT_INFORMATION"
    assert body["uncertainty_state"] in UNCERTAINTY_STATES

    fetched = client.get(f"/api/v1/predictions/{visit_id}", headers=headers)
    assert fetched.status_code == 200
    assert fetched.json()["prediction"] == body["prediction"]
    assert fetched.json()["confidence_label"] == body["confidence_label"]


def test_prediction_reaches_full_completeness_with_complete_profile(client, registered_model):
    headers = _register_and_login(client)
    visit_id = _visit_ready_for_prediction(client, headers, complete_profile=True)

    response = client.post("/api/v1/predictions", json={"visit_id": visit_id}, headers=headers)
    body = response.json()
    assert body["missing_features"] == []
    assert body["feature_completeness"] == 1.0


def test_prediction_rejects_visit_owned_by_another_patient(client, registered_model):
    headers_a = _register_and_login(client, email="a@example.com")
    visit_id = _visit_ready_for_prediction(client, headers_a)

    headers_b = _register_and_login(client, email="b@example.com")
    response = client.post("/api/v1/predictions", json={"visit_id": visit_id}, headers=headers_b)
    assert response.status_code == 404


def test_get_prediction_before_any_exists_returns_404(client, registered_model):
    headers = _register_and_login(client)
    visit_id = client.post("/api/v1/visits", headers=headers).json()["id"]
    response = client.get(f"/api/v1/predictions/{visit_id}", headers=headers)
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NO_PREDICTION_YET"
