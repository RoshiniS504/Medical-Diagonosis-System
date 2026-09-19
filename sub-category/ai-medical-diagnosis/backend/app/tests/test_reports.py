"""POST/GET /api/v1/reports/{visit_id} (Phase 20, master prompt §47).
Fixture setup mirrors test_risk.py's heart_disease `registered_model`
fixture (this project's convention is one self-contained setup per test
file).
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

    rng = np.random.default_rng(17)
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


@pytest.fixture(autouse=True)
def _report_media_dir(tmp_path, monkeypatch):
    """Redirect generated PDFs into pytest's own tmp_path rather than the
    real backend/app/media/reports/ directory, matching how the registry
    fixture above never touches the real model registry either."""
    from app.services import report_service

    media_root = tmp_path / "report_media"
    monkeypatch.setattr(report_service, "MEDIA_ROOT", media_root)
    monkeypatch.setattr(report_service, "MEDIA_DIR", media_root / "media" / "reports")
    yield


def test_generate_report_requires_a_prediction_first(client):
    headers = _register_and_login(client)
    visit_id = _visit_ready_for_prediction(client, headers)

    response = client.post(f"/api/v1/reports/{visit_id}", headers=headers)
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "NO_PREDICTION_YET"


def test_generate_report_succeeds_after_a_prediction_exists(client, registered_model):
    headers = _register_and_login(client)
    visit_id = _visit_ready_for_prediction(client, headers)
    prediction_id = client.post(
        "/api/v1/predictions", json={"visit_id": visit_id}, headers=headers
    ).json()["id"]

    response = client.post(f"/api/v1/reports/{visit_id}", headers=headers)
    assert response.status_code == 201
    body = response.json()
    assert body["visit_id"] == visit_id
    assert body["prediction_id"] == prediction_id
    assert "generated_at" in body


def test_download_report_returns_a_real_pdf(client, registered_model):
    headers = _register_and_login(client)
    visit_id = _visit_ready_for_prediction(client, headers)
    client.post("/api/v1/predictions", json={"visit_id": visit_id}, headers=headers)
    client.post(f"/api/v1/reports/{visit_id}", headers=headers)

    response = client.get(f"/api/v1/reports/{visit_id}", headers=headers)
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    # The standard PDF file-magic header — a real, minimal correctness
    # check that ReportLab actually produced a valid PDF, not just that a
    # 200 came back.
    assert response.content[:5] == b"%PDF-"


def test_download_report_before_generation_returns_404(client):
    headers = _register_and_login(client)
    visit_id = _visit_ready_for_prediction(client, headers)

    response = client.get(f"/api/v1/reports/{visit_id}", headers=headers)
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NO_REPORT_YET"


def test_regenerating_a_report_creates_a_new_row_not_an_overwrite(client, db_session, registered_model):
    from app.models.report import Report

    headers = _register_and_login(client)
    visit_id = _visit_ready_for_prediction(client, headers)
    client.post("/api/v1/predictions", json={"visit_id": visit_id}, headers=headers)

    first = client.post(f"/api/v1/reports/{visit_id}", headers=headers).json()
    second = client.post(f"/api/v1/reports/{visit_id}", headers=headers).json()
    assert first["id"] != second["id"]

    all_reports = db_session.query(Report).filter(Report.visit_id == visit_id).all()
    assert len(all_reports) == 2

    # GET always serves the latest one.
    download = client.get(f"/api/v1/reports/{visit_id}", headers=headers)
    assert download.status_code == 200


def test_report_generation_rejects_a_visit_owned_by_another_patient(client, registered_model):
    headers_a = _register_and_login(client, email="a@example.com")
    visit_id = _visit_ready_for_prediction(client, headers_a)
    client.post("/api/v1/predictions", json={"visit_id": visit_id}, headers=headers_a)

    headers_b = _register_and_login(client, email="b@example.com")
    response = client.post(f"/api/v1/reports/{visit_id}", headers=headers_b)
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "VISIT_NOT_FOUND"


def test_report_download_rejects_a_visit_owned_by_another_patient(client, registered_model):
    headers_a = _register_and_login(client, email="a@example.com")
    visit_id = _visit_ready_for_prediction(client, headers_a)
    client.post("/api/v1/predictions", json={"visit_id": visit_id}, headers=headers_a)
    client.post(f"/api/v1/reports/{visit_id}", headers=headers_a)

    headers_b = _register_and_login(client, email="b@example.com")
    response = client.get(f"/api/v1/reports/{visit_id}", headers=headers_b)
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "VISIT_NOT_FOUND"


def test_generating_a_report_writes_an_audit_log_entry(client, db_session, registered_model):
    from app.models.audit_log import AuditLog

    headers = _register_and_login(client)
    visit_id = _visit_ready_for_prediction(client, headers)
    client.post("/api/v1/predictions", json={"visit_id": visit_id}, headers=headers)
    report_id = client.post(f"/api/v1/reports/{visit_id}", headers=headers).json()["id"]

    entries = db_session.query(AuditLog).filter(AuditLog.action == "report_generated").all()
    assert len(entries) == 1
    assert str(entries[0].resource_id) == report_id
    assert entries[0].resource_type == "report"
