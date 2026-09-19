"""Phase 1–4 smoke test: the app boots and /health responds.

Business-logic tests (auth, symptoms, rule engine, ML, SHAP, confidence,
risk, reports, security) are added alongside each corresponding phase per
docs/14-testing.md — this file only proves the skeleton itself is sound.
"""
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_check_returns_ok_status():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
