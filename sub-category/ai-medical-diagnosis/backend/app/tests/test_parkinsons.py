"""Multi-disease expansion Sub-phase C: symptom capture, rule engine, voice
upload, and prediction for condition_type=parkinsons (docs/14-testing.md).

Voice upload requires ffmpeg + parselmouth to actually run (present in the
Docker image, docs/14-testing.md's "run inside the container" instructions
— not necessarily in whatever bare environment executes this file). A
plain WAV upload is used here (not webm/opus) since ffmpeg trivially
passes/re-encodes WAV — this still exercises the real conversion +
extraction code path, not a mock.
"""
import wave

import numpy as np
import pytest
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

from app.ml.preprocessing.pipeline_parkinsons import FEATURE_COLUMNS, NUMERIC_FEATURES, build_preprocessor
from app.services.confidence_service import CONFIDENCE_LABELS, UNCERTAINTY_STATES

STRONG_PASSWORD = "a-strong-password-1"
MODEL_NAME = "parkinsons"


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


def _create_parkinsons_visit(client, headers) -> str:
    response = client.post("/api/v1/visits", json={"condition_type": "parkinsons"}, headers=headers)
    assert response.status_code == 201
    assert response.json()["condition_type"] == "parkinsons"
    return response.json()["id"]


def _synthetic_wav_bytes(duration_seconds: float = 2.0, f0_hz: float = 120.0) -> bytes:
    sample_rate = 44100
    t = np.linspace(0, duration_seconds, int(sample_rate * duration_seconds), endpoint=False)
    signal = 0.6 * np.sin(2 * np.pi * f0_hz * t) + 0.2 * np.sin(2 * np.pi * f0_hz * 2 * t)
    rng = np.random.default_rng(7)
    signal = signal * (1 + 0.01 * rng.normal(size=signal.shape))
    samples = (signal * 0.8 * 32767).astype(np.int16)

    import io

    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(sample_rate)
        wav_file.writeframes(samples.tobytes())
    return buffer.getvalue()


def test_parkinsons_symptom_triggers_voice_analysis_rule(client):
    headers = _register_and_login(client)
    visit_id = _create_parkinsons_visit(client, headers)

    response = client.post(
        "/api/v1/symptoms",
        json={"visit_id": visit_id, "raw_text": "I have a tremor in my hand", "source": "text"},
        headers=headers,
    )
    assert response.status_code == 201
    body = response.json()

    assert "tremor" in {s["name"] for s in body["symptoms"]}
    test_names = {r["test_name"] for r in body["test_recommendations"]}
    assert test_names == {"Voice Acoustic Analysis"}
    rec = body["test_recommendations"][0]
    assert rec["rule_id"] == "RULE-P01"
    assert rec["triggering_symptoms"] == ["tremor"]


def test_voice_upload_rejected_for_non_parkinsons_visit(client):
    headers = _register_and_login(client)
    visit_id = client.post("/api/v1/visits", json={"condition_type": "heart_disease"}, headers=headers).json()["id"]

    response = client.post(
        "/api/v1/voice-samples",
        data={"visit_id": visit_id},
        files={"audio": ("test.wav", _synthetic_wav_bytes(), "audio/wav")},
        headers=headers,
    )
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "CONDITION_MISMATCH"


def test_voice_upload_rejects_empty_file(client):
    headers = _register_and_login(client)
    visit_id = _create_parkinsons_visit(client, headers)

    response = client.post(
        "/api/v1/voice-samples",
        data={"visit_id": visit_id},
        files={"audio": ("test.wav", b"", "audio/wav")},
        headers=headers,
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "EMPTY_UPLOAD"


def test_voice_upload_extracts_features_and_persists(client):
    headers = _register_and_login(client)
    visit_id = _create_parkinsons_visit(client, headers)

    response = client.post(
        "/api/v1/voice-samples",
        data={"visit_id": visit_id},
        files={"audio": ("recording.wav", _synthetic_wav_bytes(), "audio/wav")},
        headers=headers,
    )
    assert response.status_code == 201
    body = response.json()
    assert body["has_valid_sample"] is True
    sample = body["samples"][0]
    assert sample["validation_status"] == "valid"
    assert sample["extracted_features"]["MDVP:Fo(Hz)"] is not None
    # RPDE/spread1/spread2/PPE are always missing (never implemented); DFA/D2
    # are usually computable but not guaranteed on every signal (nolds is
    # best-effort — see voice_feature_extraction.py), so this only asserts
    # the permanent gap, not that DFA/D2 necessarily succeeded here.
    assert {"RPDE", "spread1", "spread2", "PPE"}.issubset(set(sample["missing_features"]))

    fetched = client.get(f"/api/v1/voice-samples?visit_id={visit_id}", headers=headers)
    assert fetched.status_code == 200
    assert fetched.json()["has_valid_sample"] is True


def test_voice_samples_rejects_visit_owned_by_another_patient(client):
    headers_a = _register_and_login(client, email="a@example.com")
    visit_id = _create_parkinsons_visit(client, headers_a)

    headers_b = _register_and_login(client, email="b@example.com")
    response = client.get(f"/api/v1/voice-samples?visit_id={visit_id}", headers=headers_b)
    assert response.status_code == 404


@pytest.fixture
def registered_parkinsons_model(tmp_path, monkeypatch):
    from app.ml.registry import registry

    monkeypatch.setattr(registry, "REGISTRY_DIR", tmp_path)
    monkeypatch.setattr(registry, "_CURRENT_POINTER", tmp_path / "current.json")

    rng = np.random.default_rng(13)
    n = 60
    data = {name: rng.normal(size=n) for name in NUMERIC_FEATURES}
    import pandas as pd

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


def test_prediction_requires_a_valid_voice_sample(client):
    headers = _register_and_login(client)
    visit_id = _create_parkinsons_visit(client, headers)

    response = client.post("/api/v1/predictions", json={"visit_id": visit_id}, headers=headers)
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "VOICE_SAMPLE_REQUIRED"


def test_parkinsons_prediction_succeeds_and_persists(client, registered_parkinsons_model):
    headers = _register_and_login(client)
    visit_id = _create_parkinsons_visit(client, headers)

    client.post(
        "/api/v1/voice-samples",
        data={"visit_id": visit_id},
        files={"audio": ("recording.wav", _synthetic_wav_bytes(), "audio/wav")},
        headers=headers,
    )

    response = client.post("/api/v1/predictions", json={"visit_id": visit_id}, headers=headers)
    assert response.status_code == 201
    body = response.json()
    assert body["prediction"] in ("parkinsons_present", "no_parkinsons")
    assert body["model_version"] == registered_parkinsons_model
    assert {"RPDE", "spread1", "spread2", "PPE"}.issubset(set(body["missing_features"]))
    assert body["feature_completeness"] <= (len(FEATURE_COLUMNS) - 4) / len(FEATURE_COLUMNS)
    # Whether nolds' best-effort DFA/D2 succeed on this synthetic tone isn't
    # guaranteed (same rationale as the two assertions above), so the exact
    # confidence_label can't be pinned down here — but the two fields must
    # always be a valid, *consistent* pair (Phase 15,
    # app/services/confidence_service.py): INSUFFICIENT_INFORMATION exactly
    # when feature_completeness fell below COMPLETENESS_THRESHOLD_INSUFFICIENT
    # (0.75 default) — the documented parkinsons DFA/D2-both-fail case,
    # 16/22 ≈ 0.727 (docs/19-risk-register.md) — never otherwise.
    assert body["confidence_label"] in CONFIDENCE_LABELS
    assert body["uncertainty_state"] in UNCERTAINTY_STATES
    if body["feature_completeness"] < 0.75:
        assert body["confidence_label"] == "INSUFFICIENT_INFORMATION"
        assert body["uncertainty_state"] == "INSUFFICIENT_INFORMATION"
    else:
        assert body["confidence_label"] != "INSUFFICIENT_INFORMATION"
        assert body["uncertainty_state"] != "INSUFFICIENT_INFORMATION"
