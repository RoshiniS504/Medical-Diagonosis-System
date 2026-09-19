"""Test catalog (§11, §17-19) + the recommended_tests_all_valid gate fix
that rides along with it (§18/§26 — a non-ML-mapped recommended test must
never block prediction readiness) + suggested-specialist lookup (§32)."""
from app.services import specialist_service, test_catalog_service

STRONG_PASSWORD = "a-strong-password-1"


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
    token = login.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def _create_visit(client, headers, condition_type: str | None = None) -> str:
    payload = {"condition_type": condition_type} if condition_type else {}
    response = client.post("/api/v1/visits", json=payload, headers=headers)
    assert response.status_code == 201
    return response.json()["id"]


# --- service-level unit tests ---


def test_heart_disease_cbc_is_not_ai_interpretable():
    assert test_catalog_service.is_ai_interpretable("heart_disease", "Complete Blood Count (CBC)") is False


def test_heart_disease_ecg_is_ai_interpretable():
    assert test_catalog_service.is_ai_interpretable("heart_disease", "Resting Electrocardiogram (ECG)") is True


def test_diabetes_every_catalog_test_is_ai_interpretable():
    # Unlike heart_disease, every diabetes lab test the rule engine can
    # recommend is one of the model's own features (docs/06-dataset.md).
    entries = test_catalog_service.get_catalog("diabetes")
    assert entries
    assert all(e.ai_interpretation_available for e in entries)


def test_parkinsons_catalog_is_single_ai_interpretable_entry():
    entries = test_catalog_service.get_catalog("parkinsons")
    assert len(entries) == 1
    assert entries[0].test_name == test_catalog_service.PARKINSONS_TEST_NAME
    assert entries[0].ai_interpretation_available is True


def test_conditions_for_test_name_matches_and_misses():
    assert test_catalog_service.conditions_for_test_name("Fasting Glucose Test") == ["diabetes"]
    assert test_catalog_service.conditions_for_test_name("Chest X-Ray") == []


def test_suggest_specialty_known_and_fallback():
    assert specialist_service.suggest_specialty("heart_disease")["slug"] == "cardiology"
    assert specialist_service.suggest_specialty("diabetes")["slug"] == "endocrinology"
    assert specialist_service.suggest_specialty("parkinsons")["slug"] == "neurology"
    assert specialist_service.suggest_specialty("unknown_condition")["slug"] == "general_practice"


# --- API-level tests ---


def test_symptom_response_flags_ai_interpretation_per_test(client):
    headers = _register_and_login(client)
    visit_id = _create_visit(client, headers)

    response = client.post(
        "/api/v1/symptoms",
        json={"visit_id": visit_id, "raw_text": "I have chest pain and fever", "source": "text"},
        headers=headers,
    )
    body = response.json()
    by_name = {r["test_name"]: r for r in body["test_recommendations"]}
    assert by_name["Resting Electrocardiogram (ECG)"]["ai_interpretation_available"] is True
    assert by_name["Complete Blood Count (CBC)"]["ai_interpretation_available"] is False


def test_fever_only_visit_is_prediction_ready_without_any_lab_entry(client):
    """Regression test for the recommended_tests_all_valid gate fix: a
    visit whose only recommendation is a non-ML-mapped test (CBC, for
    fever) must not be stuck requiring that test forever."""
    headers = _register_and_login(client)
    visit_id = _create_visit(client, headers)

    symptoms_response = client.post(
        "/api/v1/symptoms",
        json={"visit_id": visit_id, "raw_text": "fever", "source": "text"},
        headers=headers,
    )
    test_names = {r["test_name"] for r in symptoms_response.json()["test_recommendations"]}
    assert test_names == {"Complete Blood Count (CBC)"}

    lab_response = client.get(f"/api/v1/laboratory?visit_id={visit_id}", headers=headers)
    assert lab_response.status_code == 200
    assert lab_response.json()["all_recommended_tests_valid"] is True
    assert lab_response.json()["results"] == []


def test_chest_pain_visit_still_requires_its_ml_mapped_tests(client):
    """The fix narrows the gate to ML-mapped tests, but must not remove the
    gate for a visit that does have ML-mapped recommendations."""
    headers = _register_and_login(client)
    visit_id = _create_visit(client, headers)

    client.post(
        "/api/v1/symptoms",
        json={"visit_id": visit_id, "raw_text": "chest pain", "source": "text"},
        headers=headers,
    )
    lab_response = client.get(f"/api/v1/laboratory?visit_id={visit_id}", headers=headers)
    assert lab_response.json()["all_recommended_tests_valid"] is False


def test_get_test_catalog_for_condition(client):
    headers = _register_and_login(client)
    response = client.get("/api/v1/tests/catalog?condition_type=heart_disease", headers=headers)
    assert response.status_code == 200
    by_name = {e["test_name"]: e for e in response.json()}
    assert by_name["Complete Blood Count (CBC)"]["ai_interpretation_available"] is False
    assert all(e["condition_type"] == "heart_disease" for e in by_name.values())


def test_get_full_test_catalog_spans_all_conditions(client):
    headers = _register_and_login(client)
    response = client.get("/api/v1/tests/catalog", headers=headers)
    assert response.status_code == 200
    condition_types = {e["condition_type"] for e in response.json()}
    assert condition_types == {"heart_disease", "diabetes", "parkinsons"}


def test_catalog_match_returns_matching_conditions(client):
    headers = _register_and_login(client)
    response = client.get(
        "/api/v1/tests/catalog/match?test_name=Fasting Glucose Test",
        headers=headers,
    )
    assert response.status_code == 200
    assert response.json()["condition_types"] == ["diabetes"]


def test_catalog_match_returns_empty_for_unsupported_test(client):
    headers = _register_and_login(client)
    response = client.get("/api/v1/tests/catalog/match?test_name=Chest X-Ray", headers=headers)
    assert response.json()["condition_types"] == []


def test_catalog_requires_authentication(client):
    response = client.get("/api/v1/tests/catalog")
    assert response.status_code == 401


def test_suggested_specialist_endpoint(client):
    headers = _register_and_login(client)
    response = client.get("/api/v1/specialists/suggested?condition_type=heart_disease", headers=headers)
    assert response.status_code == 200
    body = response.json()
    assert body["specialty"] == "Cardiologist"
    assert body["slug"] == "cardiology"
