"""Visit history list (§45) and comparison (§46), Phase 19. Fixture setup
mirrors test_risk.py's heart_disease `registered_model` fixture (this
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


def _create_visit(client, headers, condition_type="heart_disease") -> str:
    return client.post("/api/v1/visits", headers=headers, json={"condition_type": condition_type}).json()["id"]


def _visit_ready_for_prediction(client, headers, raw_text="chest pain during exercise") -> str:
    visit_id = _create_visit(client, headers)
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

    rng = np.random.default_rng(13)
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


# --- GET /api/v1/visits (list) ---


def test_list_visits_is_empty_for_a_new_patient(client):
    headers = _register_and_login(client)
    response = client.get("/api/v1/visits", headers=headers)
    assert response.status_code == 200
    body = response.json()
    assert body == {"items": [], "total": 0, "page": 1, "page_size": 20, "total_pages": 0}


def test_list_visits_only_returns_this_patient_own_visits(client):
    headers_a = _register_and_login(client, email="a@example.com")
    headers_b = _register_and_login(client, email="b@example.com")
    _create_visit(client, headers_a)
    _create_visit(client, headers_b)

    response = client.get("/api/v1/visits", headers=headers_a)
    body = response.json()
    assert body["total"] == 1


def test_list_visits_filters_by_condition_type(client):
    headers = _register_and_login(client)
    _create_visit(client, headers, condition_type="heart_disease")
    _create_visit(client, headers, condition_type="diabetes")

    response = client.get("/api/v1/visits?condition_type=diabetes", headers=headers)
    body = response.json()
    assert body["total"] == 1
    assert body["items"][0]["condition_type"] == "diabetes"


def test_list_visits_filters_by_date_range_excludes_out_of_range(client):
    headers = _register_and_login(client)
    _create_visit(client, headers)

    far_future = "2099-01-01"
    response = client.get(f"/api/v1/visits?date_from={far_future}", headers=headers)
    assert response.json()["total"] == 0


def test_list_visits_search_matches_symptom_name(client):
    headers = _register_and_login(client)
    _visit_ready_for_prediction(client, headers, raw_text="chest pain during exercise")
    _create_visit(client, headers)  # a second, symptom-free visit

    response = client.get("/api/v1/visits?search=chest%20pain", headers=headers)
    body = response.json()
    assert body["total"] == 1


def test_list_visits_pagination_and_sorting(client):
    headers = _register_and_login(client)
    first_visit_id = _create_visit(client, headers)
    second_visit_id = _create_visit(client, headers)

    desc = client.get("/api/v1/visits?page=1&page_size=1&sort=created_at_desc", headers=headers).json()
    assert desc["total"] == 2
    assert desc["total_pages"] == 2
    assert len(desc["items"]) == 1
    assert desc["items"][0]["id"] == second_visit_id  # most recent first

    asc = client.get("/api/v1/visits?page=1&page_size=1&sort=created_at_asc", headers=headers).json()
    assert asc["items"][0]["id"] == first_visit_id  # oldest first


def test_list_visits_filters_by_prediction_confidence_and_risk(client, registered_model):
    headers = _register_and_login(client)
    visit_id = _visit_ready_for_prediction(client, headers)
    prediction = client.post("/api/v1/predictions", json={"visit_id": visit_id}, headers=headers).json()
    _create_visit(client, headers)  # a second visit with no prediction at all

    by_prediction = client.get(
        f"/api/v1/visits?predicted_class={prediction['prediction']}", headers=headers
    ).json()
    assert by_prediction["total"] == 1
    assert by_prediction["items"][0]["id"] == visit_id
    assert by_prediction["items"][0]["latest_prediction"]["predicted_class"] == prediction["prediction"]
    assert by_prediction["items"][0]["latest_prediction"]["risk_level"] is not None

    by_confidence = client.get(
        f"/api/v1/visits?confidence_label={prediction['confidence_label']}", headers=headers
    ).json()
    assert by_confidence["total"] == 1

    by_nonexistent_prediction = client.get(
        "/api/v1/visits?predicted_class=no_such_class", headers=headers
    ).json()
    assert by_nonexistent_prediction["total"] == 0


def test_list_visits_rejects_invalid_sort(client):
    headers = _register_and_login(client)
    response = client.get("/api/v1/visits?sort=bogus", headers=headers)
    assert response.status_code == 422


# --- GET /api/v1/visits/compare ---


def test_compare_visits_orders_earlier_and_later_regardless_of_query_order(client, registered_model):
    headers = _register_and_login(client)
    first_visit_id = _visit_ready_for_prediction(client, headers, raw_text="chest pain during exercise")
    client.post("/api/v1/predictions", json={"visit_id": first_visit_id}, headers=headers)
    second_visit_id = _create_visit(client, headers)

    # Pass the *later* visit as "a" and the *earlier* as "b" — the response
    # must still label them earlier/later by actual created_at, not by
    # which query-string slot each id was passed in.
    response = client.get(
        f"/api/v1/visits/compare?a={second_visit_id}&b={first_visit_id}", headers=headers
    )
    assert response.status_code == 200
    body = response.json()
    assert body["earlier"]["id"] == first_visit_id
    assert body["later"]["id"] == second_visit_id


def test_compare_visits_shows_symptom_and_lab_differences_never_an_improvement_claim(client, registered_model):
    headers = _register_and_login(client)
    visit_a = _visit_ready_for_prediction(client, headers, raw_text="chest pain during exercise")
    client.post("/api/v1/predictions", json={"visit_id": visit_a}, headers=headers)

    visit_b = _create_visit(client, headers)
    client.post(
        "/api/v1/symptoms",
        json={"visit_id": visit_b, "raw_text": "shortness of breath", "source": "text"},
        headers=headers,
    )
    client.post(
        "/api/v1/laboratory",
        json={
            "visit_id": visit_b,
            "results": [{"test_name": "Lipid Panel (Serum Cholesterol)", "value": "250"}],
        },
        headers=headers,
    )

    response = client.get(f"/api/v1/visits/compare?a={visit_a}&b={visit_b}", headers=headers)
    body = response.json()

    assert "chest pain" in body["earlier"]["symptoms"]
    assert "shortness of breath" in body["symptom_differences"]["only_in_later"]
    assert "chest pain" in body["symptom_differences"]["only_in_earlier"]

    cholesterol_diff = next(
        d for d in body["lab_differences"] if d["test_name"] == "Lipid Panel (Serum Cholesterol)"
    )
    assert cholesterol_diff["value_earlier"] == "210"
    assert cholesterol_diff["value_later"] == "250"

    # §46: only raw facts, never an "improved"/"worsened" interpretation
    # anywhere in the response.
    assert "improved" not in str(body).lower()
    assert "worsened" not in str(body).lower()


def test_compare_visits_rejects_the_same_visit_twice(client):
    headers = _register_and_login(client)
    visit_id = _create_visit(client, headers)

    response = client.get(f"/api/v1/visits/compare?a={visit_id}&b={visit_id}", headers=headers)
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "SAME_VISIT_COMPARISON"


def test_compare_visits_rejects_a_visit_owned_by_another_patient(client):
    headers_a = _register_and_login(client, email="a@example.com")
    visit_a = _create_visit(client, headers_a)

    headers_b = _register_and_login(client, email="b@example.com")
    visit_b = _create_visit(client, headers_b)

    response = client.get(f"/api/v1/visits/compare?a={visit_a}&b={visit_b}", headers=headers_b)
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "VISIT_NOT_FOUND"


def test_compare_route_is_reachable_and_not_shadowed_by_the_visit_id_route(client):
    """Regression guard for the routing-order pitfall described in this
    module's docstring — if /compare were registered after /{visit_id}, this
    request would 422 on UUID parsing of the literal string "compare"
    instead of reaching the compare handler."""
    headers = _register_and_login(client)
    visit_id = _create_visit(client, headers)

    response = client.get(f"/api/v1/visits/compare?a={visit_id}&b={visit_id}", headers=headers)
    assert response.status_code != 422


# --- Visit state machine (audit finding G-01) ---


def test_visit_starts_in_draft_status(client):
    headers = _register_and_login(client)
    visit_id = _create_visit(client, headers)

    response = client.get(f"/api/v1/visits/{visit_id}", headers=headers)
    assert response.json()["status"] == "draft"


def test_visit_moves_to_data_collection_after_symptoms(client):
    headers = _register_and_login(client)
    visit_id = _create_visit(client, headers)
    client.post(
        "/api/v1/symptoms",
        json={"visit_id": visit_id, "raw_text": "chest pain during exercise", "source": "text"},
        headers=headers,
    )

    response = client.get(f"/api/v1/visits/{visit_id}", headers=headers)
    assert response.json()["status"] == "data_collection"


def test_visit_moves_to_ready_for_prediction_once_labs_are_valid(client):
    headers = _register_and_login(client)
    visit_id = _visit_ready_for_prediction(client, headers)

    response = client.get(f"/api/v1/visits/{visit_id}", headers=headers)
    assert response.json()["status"] == "ready_for_prediction"


def test_visit_moves_back_to_data_collection_when_a_new_symptom_adds_an_unmet_test(client):
    """Not a one-way ratchet: a follow-up symptom submission that
    recommends one more, not-yet-entered test correctly regresses the
    visit's status — visit_state.py's own documented design, exercised
    end-to-end here rather than only at the pure-function level."""
    headers = _register_and_login(client)
    visit_id = _visit_ready_for_prediction(client, headers)
    assert client.get(f"/api/v1/visits/{visit_id}", headers=headers).json()["status"] == "ready_for_prediction"

    # A second, different symptom recommends a test not yet entered.
    client.post(
        "/api/v1/symptoms",
        json={"visit_id": visit_id, "raw_text": "shortness of breath", "source": "text"},
        headers=headers,
    )

    response = client.get(f"/api/v1/visits/{visit_id}", headers=headers)
    assert response.json()["status"] == "data_collection"


def _synthetic_vowel_wav_bytes() -> bytes:
    """Same construction as test_voice_feature_extraction.py's
    `_write_synthetic_vowel_wav` (duplicated locally, not imported — this
    project's stated convention is one self-contained setup per test
    file): a tone with harmonics + jitter, since pure silence or white
    noise fails pitch/jitter/shimmer analysis outright."""
    import io
    import wave

    sample_rate = 44100
    duration_seconds = 2.0
    f0_hz = 120.0
    t = np.linspace(0, duration_seconds, int(sample_rate * duration_seconds), endpoint=False)
    signal = (
        0.6 * np.sin(2 * np.pi * f0_hz * t)
        + 0.3 * np.sin(2 * np.pi * f0_hz * 2 * t)
        + 0.1 * np.sin(2 * np.pi * f0_hz * 3 * t)
    )
    rng = np.random.default_rng(42)
    signal = signal * (1 + 0.01 * rng.normal(size=signal.shape))
    samples = (signal * 0.8 * 32767).astype(np.int16)

    buf = io.BytesIO()
    with wave.open(buf, "wb") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(sample_rate)
        wav_file.writeframes(samples.tobytes())
    return buf.getvalue()


def test_voice_upload_moves_a_parkinsons_visit_toward_ready_for_prediction_or_stays_at_data_collection(client):
    """Whichever way `voice_feature_extraction` resolves on a synthetic
    tone (best-effort, not guaranteed — see test_voice_feature_extraction.py),
    the visit's status must be one of these two, never left at "draft"
    (proving the transition fired at all) and never "ready_for_prediction"
    on an *invalid* sample — this test asserts the state-machine wiring,
    not extraction accuracy, which the dedicated extraction test suite
    already covers."""
    headers = _register_and_login(client)
    visit_id = _create_visit(client, headers, condition_type="parkinsons")

    client.post(
        "/api/v1/voice-samples",
        data={"visit_id": visit_id},
        files={"audio": ("sample.wav", _synthetic_vowel_wav_bytes(), "audio/wav")},
        headers=headers,
    )

    status = client.get(f"/api/v1/visits/{visit_id}", headers=headers).json()["status"]
    assert status in ("data_collection", "ready_for_prediction")


def test_visit_moves_to_predicted_after_a_successful_prediction(client, registered_model):
    headers = _register_and_login(client)
    visit_id = _visit_ready_for_prediction(client, headers)

    client.post("/api/v1/predictions", json={"visit_id": visit_id}, headers=headers)

    response = client.get(f"/api/v1/visits/{visit_id}", headers=headers)
    assert response.json()["status"] == "predicted"


# --- POST /api/v1/visits/{id}/cancel ---


def test_cancel_visit_succeeds_from_draft(client):
    headers = _register_and_login(client)
    visit_id = _create_visit(client, headers)

    response = client.post(f"/api/v1/visits/{visit_id}/cancel", headers=headers)
    assert response.status_code == 200
    assert response.json()["status"] == "cancelled"


def test_cancel_visit_is_idempotent(client):
    headers = _register_and_login(client)
    visit_id = _create_visit(client, headers)
    client.post(f"/api/v1/visits/{visit_id}/cancel", headers=headers)

    response = client.post(f"/api/v1/visits/{visit_id}/cancel", headers=headers)
    assert response.status_code == 200
    assert response.json()["status"] == "cancelled"


def test_cancel_visit_rejected_once_predicted(client, registered_model):
    headers = _register_and_login(client)
    visit_id = _visit_ready_for_prediction(client, headers)
    client.post("/api/v1/predictions", json={"visit_id": visit_id}, headers=headers)

    response = client.post(f"/api/v1/visits/{visit_id}/cancel", headers=headers)
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "VISIT_ALREADY_PREDICTED"


def test_cancel_visit_rejects_a_visit_owned_by_another_patient(client):
    headers_a = _register_and_login(client, email="a@example.com")
    visit_id = _create_visit(client, headers_a)

    headers_b = _register_and_login(client, email="b@example.com")
    response = client.post(f"/api/v1/visits/{visit_id}/cancel", headers=headers_b)
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "VISIT_NOT_FOUND"


# --- Audit logging (finding G-07) ---


def test_creating_a_visit_writes_an_audit_log_entry(client, db_session):
    from app.models.audit_log import AuditLog

    headers = _register_and_login(client)
    visit_id = _create_visit(client, headers)

    entries = db_session.query(AuditLog).filter(AuditLog.action == "visit_created").all()
    assert len(entries) == 1
    assert str(entries[0].resource_id) == visit_id
    assert entries[0].resource_type == "visit"
    assert entries[0].user_id is not None


def test_generating_a_prediction_writes_an_audit_log_entry(client, db_session, registered_model):
    from app.models.audit_log import AuditLog

    headers = _register_and_login(client)
    visit_id = _visit_ready_for_prediction(client, headers)
    prediction_id = client.post(
        "/api/v1/predictions", json={"visit_id": visit_id}, headers=headers
    ).json()["id"]

    entries = db_session.query(AuditLog).filter(AuditLog.action == "prediction_generated").all()
    assert len(entries) == 1
    assert str(entries[0].resource_id) == prediction_id
    assert entries[0].resource_type == "prediction"


def test_cancelling_a_visit_writes_an_audit_log_entry(client, db_session):
    from app.models.audit_log import AuditLog

    headers = _register_and_login(client)
    visit_id = _create_visit(client, headers)
    client.post(f"/api/v1/visits/{visit_id}/cancel", headers=headers)

    entries = db_session.query(AuditLog).filter(AuditLog.action == "visit_cancelled").all()
    assert len(entries) == 1
    assert str(entries[0].resource_id) == visit_id
