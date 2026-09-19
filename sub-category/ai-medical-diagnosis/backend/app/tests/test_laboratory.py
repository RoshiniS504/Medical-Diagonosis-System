"""Phase 9: laboratory result entry + validation for
condition_type=heart_disease (docs/14-testing.md, FR-010/011, master
prompt §17)."""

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
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


def _visit_with_chest_pain(client, headers) -> str:
    visit_id = client.post("/api/v1/visits", headers=headers).json()["id"]
    client.post(
        "/api/v1/symptoms",
        json={"visit_id": visit_id, "raw_text": "chest pain", "source": "text"},
        headers=headers,
    )
    return visit_id


def test_laboratory_requires_authentication(client):
    response = client.get("/api/v1/laboratory?visit_id=00000000-0000-0000-0000-000000000000")
    assert response.status_code == 401


def test_numeric_result_within_plausible_range_is_valid(client):
    headers = _register_and_login(client)
    visit_id = _visit_with_chest_pain(client, headers)

    response = client.post(
        "/api/v1/laboratory",
        json={
            "visit_id": visit_id,
            "results": [{"test_name": "Lipid Panel (Serum Cholesterol)", "value": "210", "unit": "mg/dL"}],
        },
        headers=headers,
    )
    assert response.status_code == 201
    result = response.json()["results"][0]
    assert result["validation_status"] == "valid"
    assert result["reference_range"] == "125-200"


def test_numeric_result_outside_plausible_range_is_invalid(client):
    headers = _register_and_login(client)
    visit_id = _visit_with_chest_pain(client, headers)

    response = client.post(
        "/api/v1/laboratory",
        json={
            "visit_id": visit_id,
            "results": [{"test_name": "Lipid Panel (Serum Cholesterol)", "value": "9000", "unit": "mg/dL"}],
        },
        headers=headers,
    )
    result = response.json()["results"][0]
    assert result["validation_status"] == "invalid"


def test_non_numeric_value_for_numeric_test_is_invalid(client):
    headers = _register_and_login(client)
    visit_id = _visit_with_chest_pain(client, headers)

    response = client.post(
        "/api/v1/laboratory",
        json={
            "visit_id": visit_id,
            "results": [{"test_name": "Lipid Panel (Serum Cholesterol)", "value": "not a number"}],
        },
        headers=headers,
    )
    assert response.json()["results"][0]["validation_status"] == "invalid"


def test_categorical_result_validated_against_allowed_values(client):
    headers = _register_and_login(client)
    visit_id = _visit_with_chest_pain(client, headers)

    valid = client.post(
        "/api/v1/laboratory",
        json={
            "visit_id": visit_id,
            "results": [{"test_name": "Resting Electrocardiogram (ECG)", "value": "Normal"}],
        },
        headers=headers,
    ).json()["results"][0]
    assert valid["validation_status"] == "valid"

    invalid = client.post(
        "/api/v1/laboratory",
        json={
            "visit_id": visit_id,
            "results": [{"test_name": "Resting Electrocardiogram (ECG)", "value": "definitely broken"}],
        },
        headers=headers,
    ).json()["results"][-1]
    assert invalid["validation_status"] == "invalid"


def test_missing_value_is_recorded_not_rejected(client):
    headers = _register_and_login(client)
    visit_id = _visit_with_chest_pain(client, headers)

    response = client.post(
        "/api/v1/laboratory",
        json={"visit_id": visit_id, "results": [{"test_name": "Fasting Blood Sugar", "value": None}]},
        headers=headers,
    )
    assert response.status_code == 201
    assert response.json()["results"][0]["validation_status"] == "missing"


def test_unknown_test_name_is_accepted_as_valid_unchecked(client):
    headers = _register_and_login(client)
    visit_id = _visit_with_chest_pain(client, headers)

    response = client.post(
        "/api/v1/laboratory",
        json={"visit_id": visit_id, "results": [{"test_name": "Some Custom Test", "value": "42"}]},
        headers=headers,
    )
    result = response.json()["results"][0]
    assert result["validation_status"] == "valid"
    assert result["reference_range"] is None


def test_laboratory_rejects_visit_owned_by_another_patient(client):
    headers_a = _register_and_login(client, email="a@example.com")
    visit_id = _visit_with_chest_pain(client, headers_a)

    headers_b = _register_and_login(client, email="b@example.com")
    response = client.post(
        "/api/v1/laboratory",
        json={"visit_id": visit_id, "results": [{"test_name": "Fasting Blood Sugar", "value": "true"}]},
        headers=headers_b,
    )
    assert response.status_code == 404


def test_all_recommended_tests_valid_gates_on_full_coverage(client):
    headers = _register_and_login(client)
    visit_id = _visit_with_chest_pain(client, headers)
    # "chest pain" triggers RULE-H01..H05: Chest Pain Type Assessment, BP,
    # Cholesterol, Fasting Blood Sugar, ECG.

    partial = client.post(
        "/api/v1/laboratory",
        json={
            "visit_id": visit_id,
            "results": [{"test_name": "Lipid Panel (Serum Cholesterol)", "value": "180"}],
        },
        headers=headers,
    ).json()
    assert partial["all_recommended_tests_valid"] is False

    complete = client.post(
        "/api/v1/laboratory",
        json={
            "visit_id": visit_id,
            "results": [
                {"test_name": "Chest Pain Type Assessment", "value": "typical angina"},
                {"test_name": "Resting Electrocardiogram (ECG)", "value": "normal"},
                {"test_name": "Fasting Blood Sugar", "value": "false"},
                {"test_name": "Resting Blood Pressure Measurement", "value": "118"},
            ],
        },
        headers=headers,
    ).json()
    assert complete["all_recommended_tests_valid"] is True


def test_get_laboratory_reads_back_persisted_results(client):
    headers = _register_and_login(client)
    visit_id = _visit_with_chest_pain(client, headers)

    client.post(
        "/api/v1/laboratory",
        json={"visit_id": visit_id, "results": [{"test_name": "Fasting Blood Sugar", "value": "false"}]},
        headers=headers,
    )

    response = client.get(f"/api/v1/laboratory?visit_id={visit_id}", headers=headers)
    assert response.status_code == 200
    values = {r["test_name"]: r["value"] for r in response.json()["results"]}
    assert values["Fasting Blood Sugar"] == "false"
