"""GET /api/v1/explanations/{prediction_id} and .../global (Phase 16,
docs/05-api-design.md, FR-015/FR-016). Prediction-pathway setup mirrors
test_predictions.py's heart_disease fixtures (this project's convention is
one self-contained setup per test file, not cross-file imports — see
test_diabetes.py/test_parkinsons.py for the same pattern).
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


def _visit_ready_for_prediction(client, headers) -> str:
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
    registry.write_background_sample(version_dir, X.sample(n=20, random_state=1).reset_index(drop=True))
    registry.mark_current(MODEL_NAME, version_dir)

    return version, registry, version_dir


def test_local_explanation_available_immediately_after_prediction(client, registered_model):
    headers = _register_and_login(client)
    visit_id = _visit_ready_for_prediction(client, headers)

    prediction_response = client.post("/api/v1/predictions", json={"visit_id": visit_id}, headers=headers)
    assert prediction_response.status_code == 201
    prediction_id = prediction_response.json()["id"]

    response = client.get(f"/api/v1/explanations/{prediction_id}", headers=headers)
    assert response.status_code == 200
    body = response.json()
    assert body["prediction_id"] == prediction_id
    assert isinstance(body["base_value"], float)
    assert set(body["shap_values"].keys()) == set(FEATURE_COLUMNS)
    assert isinstance(body["top_positive_contributors"], list)
    assert isinstance(body["top_negative_contributors"], list)


def test_local_explanation_rejects_visit_owned_by_another_patient(client, registered_model):
    headers_a = _register_and_login(client, email="a@example.com")
    visit_id = _visit_ready_for_prediction(client, headers_a)
    prediction_response = client.post("/api/v1/predictions", json={"visit_id": visit_id}, headers=headers_a)
    prediction_id = prediction_response.json()["id"]

    headers_b = _register_and_login(client, email="b@example.com")
    response = client.get(f"/api/v1/explanations/{prediction_id}", headers=headers_b)
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "PREDICTION_NOT_FOUND"


def test_local_explanation_for_unknown_prediction_id_returns_404(client, registered_model):
    headers = _register_and_login(client)
    response = client.get(
        "/api/v1/explanations/00000000-0000-0000-0000-000000000000", headers=headers
    )
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "PREDICTION_NOT_FOUND"


def test_global_explanation_fails_closed_without_trained_model(client, tmp_path, monkeypatch):
    from app.ml.registry import registry

    monkeypatch.setattr(registry, "REGISTRY_DIR", tmp_path)
    monkeypatch.setattr(registry, "_CURRENT_POINTER", tmp_path / "current.json")

    headers = _register_and_login(client)
    response = client.get(
        "/api/v1/explanations/global", params={"condition_type": "heart_disease"}, headers=headers
    )
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "NO_TRAINED_MODEL"


def test_global_explanation_returns_precomputed_ranking(client, registered_model):
    _version, registry, version_dir = registered_model
    written = {"feature_importance_ranking": [{"feature": "Age", "mean_abs_shap": 0.2}]}
    registry.write_global_explanation(version_dir, written)

    headers = _register_and_login(client)
    response = client.get(
        "/api/v1/explanations/global", params={"condition_type": "heart_disease"}, headers=headers
    )
    assert response.status_code == 200
    body = response.json()
    assert body["condition_type"] == "heart_disease"
    assert body["feature_importance_ranking"] == written["feature_importance_ranking"]


def test_global_explanation_requires_condition_type_query_param(client, registered_model):
    headers = _register_and_login(client)
    response = client.get("/api/v1/explanations/global", headers=headers)
    assert response.status_code == 422
