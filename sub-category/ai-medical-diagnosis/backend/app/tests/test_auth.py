"""Phase 5-6: authentication + patient profile (docs/14-testing.md,
FR-001/002/003/004/024/026)."""

VALID_CONSENT = {"notice_version": "1.1", "acknowledged": True}
STRONG_PASSWORD = "a-strong-password-1"


def _register(client, email="patient@example.com", password=STRONG_PASSWORD, consent=VALID_CONSENT):
    return client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": password,
            "full_name": "Test Patient",
            "consent": consent,
        },
    )


def _login(client, email="patient@example.com", password=STRONG_PASSWORD):
    return client.post("/api/v1/auth/login", json={"email": email, "password": password})


def test_register_creates_patient_profile(client):
    response = _register(client)
    assert response.status_code == 201
    body = response.json()
    assert body["email"] == "patient@example.com"
    assert body["full_name"] == "Test Patient"
    assert "id" in body


def test_register_rejects_duplicate_email(client):
    _register(client)
    response = _register(client)
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "EMAIL_ALREADY_REGISTERED"


def test_register_requires_consent_acknowledgement(client):
    response = _register(client, consent={"notice_version": "1.1", "acknowledged": False})
    assert response.status_code == 422


def test_register_rejects_stale_consent_version(client):
    response = _register(client, consent={"notice_version": "0.9", "acknowledged": True})
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "CONSENT_VERSION_MISMATCH"


def test_login_succeeds_with_correct_credentials(client):
    _register(client)
    response = _login(client)
    assert response.status_code == 200
    assert "access_token" in response.json()


def test_login_fails_with_wrong_password(client):
    _register(client)
    response = _login(client, password="wrong-password")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "INVALID_CREDENTIALS"


def test_login_fails_for_unknown_email(client):
    response = _login(client, email="nobody@example.com")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "INVALID_CREDENTIALS"


def test_profile_requires_authentication(client):
    response = client.get("/api/v1/patients/me")
    assert response.status_code == 401


def test_profile_rejects_garbage_token(client):
    response = client.get("/api/v1/patients/me", headers={"Authorization": "Bearer not-a-real-token"})
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "INVALID_TOKEN"


def test_profile_accessible_with_valid_token(client):
    _register(client)
    token = _login(client).json()["access_token"]
    response = client.get("/api/v1/patients/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    assert response.json()["email"] == "patient@example.com"


def test_profile_update_persists(client):
    _register(client)
    token = _login(client).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    response = client.patch("/api/v1/patients/me", json={"full_name": "Updated Name"}, headers=headers)
    assert response.status_code == 200
    assert response.json()["full_name"] == "Updated Name"

    refetched = client.get("/api/v1/patients/me", headers=headers)
    assert refetched.json()["full_name"] == "Updated Name"


def test_change_password_invalidates_old_token_and_allows_relogin(client):
    _register(client)
    token = _login(client).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    change = client.post(
        "/api/v1/patients/me/change-password",
        json={"current_password": STRONG_PASSWORD, "new_password": "a-new-strong-password-2"},
        headers=headers,
    )
    assert change.status_code == 204

    stale = client.get("/api/v1/patients/me", headers=headers)
    assert stale.status_code == 401

    relogin = _login(client, password="a-new-strong-password-2")
    assert relogin.status_code == 200


def test_change_password_rejects_wrong_current_password(client):
    _register(client)
    token = _login(client).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    response = client.post(
        "/api/v1/patients/me/change-password",
        json={"current_password": "wrong-password", "new_password": "a-new-strong-password-2"},
        headers=headers,
    )
    assert response.status_code == 401


def test_revoke_all_sessions_invalidates_existing_token(client):
    _register(client)
    token = _login(client).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    revoke = client.post("/api/v1/patients/me/sessions/revoke-all", headers=headers)
    assert revoke.status_code == 204

    stale = client.get("/api/v1/patients/me", headers=headers)
    assert stale.status_code == 401


# --- POST /api/v1/auth/renew (R2-04: silent session renewal) ---


def test_renew_returns_a_usable_new_token(client):
    _register(client)
    token = _login(client).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    renew = client.post("/api/v1/auth/renew", headers=headers)
    assert renew.status_code == 200
    body = renew.json()
    assert "access_token" in body
    assert body["expires_in"] > 0

    new_headers = {"Authorization": f"Bearer {body['access_token']}"}
    profile = client.get("/api/v1/patients/me", headers=new_headers)
    assert profile.status_code == 200
    assert profile.json()["email"] == "patient@example.com"


def test_renew_requires_authentication(client):
    response = client.post("/api/v1/auth/renew")
    assert response.status_code == 401


def test_renew_rejects_a_garbage_token(client):
    response = client.post("/api/v1/auth/renew", headers={"Authorization": "Bearer not-a-real-token"})
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "INVALID_TOKEN"


def test_renew_rejects_a_token_made_stale_by_a_password_change(client):
    """token_version bumps on password change (docs/12-security.md) —
    renewal must honor that exactly like every other protected route, not
    provide a side channel that keeps a stale token's lineage alive."""
    _register(client)
    token = _login(client).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    client.post(
        "/api/v1/patients/me/change-password",
        json={"current_password": STRONG_PASSWORD, "new_password": "a-new-strong-password-2"},
        headers=headers,
    )

    response = client.post("/api/v1/auth/renew", headers=headers)
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "INVALID_TOKEN"
