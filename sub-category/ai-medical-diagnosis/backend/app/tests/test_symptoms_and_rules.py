"""Phase 7-8: symptom capture/normalization + rule engine for
condition_type=heart_disease (docs/14-testing.md, FR-005/006/007/008/009,
master prompt §39 emergency layer). Visit creation defaults to
condition_type="heart_disease" (schemas/visit.py), so these tests don't
need to pass it explicitly."""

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


def _create_visit(client, headers) -> str:
    response = client.post("/api/v1/visits", headers=headers)
    assert response.status_code == 201
    return response.json()["id"]


def test_visit_creation_requires_authentication(client):
    response = client.post("/api/v1/visits")
    assert response.status_code == 401


def test_visit_not_accessible_to_other_patient(client):
    headers_a = _register_and_login(client, email="a@example.com")
    visit_id = _create_visit(client, headers_a)

    headers_b = _register_and_login(client, email="b@example.com")
    response = client.get(f"/api/v1/visits/{visit_id}", headers=headers_b)
    assert response.status_code == 404


def test_submit_symptoms_normalizes_and_recommends_tests(client):
    headers = _register_and_login(client)
    visit_id = _create_visit(client, headers)

    response = client.post(
        "/api/v1/symptoms",
        json={"visit_id": visit_id, "raw_text": "I have chest pain for 3 days", "source": "text"},
        headers=headers,
    )
    assert response.status_code == 201
    body = response.json()

    symptom_names = {s["name"] for s in body["symptoms"]}
    assert "chest pain" in symptom_names
    chest_pain = next(s for s in body["symptoms"] if s["name"] == "chest pain")
    assert chest_pain["duration"] == "3 days"
    assert chest_pain["source"] == "text"

    test_names = {r["test_name"] for r in body["test_recommendations"]}
    assert "Resting Electrocardiogram (ECG)" in test_names
    ecg = next(r for r in body["test_recommendations"] if r["test_name"] == "Resting Electrocardiogram (ECG)")
    assert ecg["rule_id"] == "RULE-H05"
    assert "chest pain" in ecg["triggering_symptoms"]

    assert body["emergency"] is None
    assert body["requires_professional_review"] is False


def test_symptoms_endpoint_rejects_visit_owned_by_another_patient(client):
    headers_a = _register_and_login(client, email="a@example.com")
    visit_id = _create_visit(client, headers_a)

    headers_b = _register_and_login(client, email="b@example.com")
    response = client.post(
        "/api/v1/symptoms",
        json={"visit_id": visit_id, "raw_text": "fever", "source": "text"},
        headers=headers_b,
    )
    assert response.status_code == 404


def test_severe_chest_pain_triggers_emergency_and_professional_review(client):
    headers = _register_and_login(client)
    visit_id = _create_visit(client, headers)

    response = client.post(
        "/api/v1/symptoms",
        json={"visit_id": visit_id, "raw_text": "I have severe chest pain", "source": "text"},
        headers=headers,
    )
    body = response.json()

    assert body["emergency"] is not None
    assert body["emergency"]["pattern_id"] == "EMERGENCY-001"
    assert body["requires_professional_review"] is True

    visit = client.get(f"/api/v1/visits/{visit_id}", headers=headers).json()
    assert visit["requires_professional_review"] is True


def test_recommendations_regenerate_rather_than_accumulate_on_resubmission(client):
    headers = _register_and_login(client)
    visit_id = _create_visit(client, headers)

    client.post(
        "/api/v1/symptoms",
        json={"visit_id": visit_id, "raw_text": "chest pain", "source": "text"},
        headers=headers,
    )
    second = client.post(
        "/api/v1/symptoms",
        json={"visit_id": visit_id, "raw_text": "chest pain", "source": "text"},
        headers=headers,
    )

    # RULE-H01..H05 all fire on "chest pain"; resubmitting the same symptom
    # must not duplicate rows for the same rule.
    rule_ids = [r["rule_id"] for r in second.json()["test_recommendations"]]
    assert len(rule_ids) == len(set(rule_ids))


def test_get_recommendations_reads_back_persisted_rows(client):
    headers = _register_and_login(client)
    visit_id = _create_visit(client, headers)

    client.post(
        "/api/v1/symptoms",
        json={"visit_id": visit_id, "raw_text": "fever", "source": "text"},
        headers=headers,
    )

    response = client.get(f"/api/v1/tests/recommendations?visit_id={visit_id}", headers=headers)
    assert response.status_code == 200
    test_names = {r["test_name"] for r in response.json()}
    assert "Complete Blood Count (CBC)" in test_names


def test_no_recognized_symptoms_yields_no_recommendations(client):
    headers = _register_and_login(client)
    visit_id = _create_visit(client, headers)

    response = client.post(
        "/api/v1/symptoms",
        json={"visit_id": visit_id, "raw_text": "I feel generally unwell today", "source": "text"},
        headers=headers,
    )
    body = response.json()
    assert body["symptoms"] == []
    assert body["test_recommendations"] == []
    assert body["emergency"] is None
