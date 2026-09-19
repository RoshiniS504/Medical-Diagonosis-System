"""POST/GET /api/v1/conversation/{visit_id}/messages (Phase 18, master
prompt §40-43, FR-019, NFR-016, docs/14-testing.md "Conversational safety
test cases"). `conversation_service._call_llm` is monkeypatched throughout
— this sandbox has no network access and a real API key would cost real
money; the point of these tests is the surrounding contract (auth, fail-
closed behavior, the deterministic emergency short-circuit, persistence),
not the Anthropic SDK itself.
"""
import pytest

from app.core.config import settings
from app.services import conversation_service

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


def _create_visit(client, headers) -> str:
    return client.post("/api/v1/visits", headers=headers).json()["id"]


@pytest.fixture
def fake_llm_reply(monkeypatch):
    """Canned, deterministic reply — see module docstring."""
    calls: list[tuple[str, list[dict]]] = []

    def _fake(system_prompt: str, turns: list[dict]) -> str:
        calls.append((system_prompt, turns))
        return "This is a canned test reply explaining your prediction and confidence."

    monkeypatch.setattr(conversation_service, "_call_llm", _fake)
    return calls


def test_send_message_without_api_key_fails_closed(client, monkeypatch):
    monkeypatch.setattr(settings, "anthropic_api_key", None)
    headers = _register_and_login(client)
    visit_id = _create_visit(client, headers)

    response = client.post(
        f"/api/v1/conversation/{visit_id}/messages",
        json={"message": "What does my prediction mean?"},
        headers=headers,
    )
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "CONVERSATION_NOT_CONFIGURED"


def test_send_message_calls_llm_and_persists_transcript(client, monkeypatch, fake_llm_reply):
    monkeypatch.setattr(settings, "anthropic_api_key", "test-key")
    headers = _register_and_login(client)
    visit_id = _create_visit(client, headers)

    response = client.post(
        f"/api/v1/conversation/{visit_id}/messages",
        json={"message": "What does my prediction mean?"},
        headers=headers,
    )
    assert response.status_code == 201
    body = response.json()
    assert body["session_id"] is not None
    assert body["visit_id"] == visit_id
    assert body["emergency_warning"] is False
    assert [m["role"] for m in body["messages"]] == ["user", "assistant"]
    assert body["messages"][0]["content"] == "What does my prediction mean?"
    assert body["messages"][0]["content_source"] is None
    assert body["messages"][1]["content_source"] == "llm"
    assert "canned test reply" in body["messages"][1]["content"]

    # The context block sent to the LLM must never be the raw user text
    # standing in for instructions — it's assembled server-side and scoped
    # to this one visit (§41/NFR-016).
    system_prompt, turns = fake_llm_reply[0]
    assert "VISIT CONTEXT" in system_prompt
    assert "heart_disease" in system_prompt
    assert turns == [{"role": "user", "content": "What does my prediction mean?"}]

    get_response = client.get(f"/api/v1/conversation/{visit_id}/messages", headers=headers)
    assert get_response.status_code == 200
    get_body = get_response.json()
    assert get_body["session_id"] == body["session_id"]
    assert len(get_body["messages"]) == 2


def test_send_message_short_circuits_on_emergency_without_calling_llm(client, monkeypatch):
    monkeypatch.setattr(settings, "anthropic_api_key", "test-key")

    def _fail_if_called(system_prompt, turns):
        raise AssertionError("The LLM must never be called for a message matching an emergency pattern.")

    monkeypatch.setattr(conversation_service, "_call_llm", _fail_if_called)

    headers = _register_and_login(client)
    visit_id = _create_visit(client, headers)

    # "severe" (recognized severity keyword) + "chest pain" (recognized
    # symptom phrase) matches EMERGENCY-001 in app/rules/emergency_patterns.json
    # — same pattern test_risk.py's emergency test uses at symptom intake.
    response = client.post(
        f"/api/v1/conversation/{visit_id}/messages",
        json={"message": "I am having severe chest pain right now"},
        headers=headers,
    )
    assert response.status_code == 201
    body = response.json()
    assert body["emergency_warning"] is True
    assert body["messages"][1]["content_source"] == "safety_template"
    assert "emergency" in body["messages"][1]["content"].lower()

    visit_response = client.get(f"/api/v1/visits/{visit_id}", headers=headers)
    assert visit_response.json()["requires_professional_review"] is True


def test_send_message_rejects_blank_message(client, monkeypatch):
    monkeypatch.setattr(settings, "anthropic_api_key", "test-key")
    headers = _register_and_login(client)
    visit_id = _create_visit(client, headers)

    response = client.post(
        f"/api/v1/conversation/{visit_id}/messages", json={"message": "   "}, headers=headers
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_send_message_rejects_visit_owned_by_another_patient(client, monkeypatch):
    monkeypatch.setattr(settings, "anthropic_api_key", "test-key")
    headers_a = _register_and_login(client, email="a@example.com")
    visit_id = _create_visit(client, headers_a)

    headers_b = _register_and_login(client, email="b@example.com")
    response = client.post(
        f"/api/v1/conversation/{visit_id}/messages",
        json={"message": "hello"},
        headers=headers_b,
    )
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "VISIT_NOT_FOUND"


def test_conversation_context_never_includes_another_patient_s_history(client, monkeypatch, fake_llm_reply):
    """NFR-016: "relevant history" (§41) is scoped to this same patient's
    own other visits only — a second patient's visit, even with the exact
    same (absent) prediction state, must never appear in the context sent
    to the LLM."""
    monkeypatch.setattr(settings, "anthropic_api_key", "test-key")
    headers_a = _register_and_login(client, email="a@example.com")
    headers_b = _register_and_login(client, email="b@example.com")

    # Patient A: one earlier visit (no prediction run yet) plus the current one.
    _create_visit(client, headers_a)
    current_visit_id = _create_visit(client, headers_a)
    # Patient B's own visit — same "no prediction generated" summary text —
    # must never be counted into patient A's relevant-history section.
    _create_visit(client, headers_b)

    response = client.post(
        f"/api/v1/conversation/{current_visit_id}/messages",
        json={"message": "What does my history show?"},
        headers=headers_a,
    )
    assert response.status_code == 201

    system_prompt, _turns = fake_llm_reply[0]
    # Exactly one relevant-history entry (patient A's own earlier visit) —
    # two would mean patient B's visit leaked into patient A's context.
    assert system_prompt.count("no prediction generated") == 1


def test_get_messages_before_any_sent_returns_empty(client):
    headers = _register_and_login(client)
    visit_id = _create_visit(client, headers)

    response = client.get(f"/api/v1/conversation/{visit_id}/messages", headers=headers)
    assert response.status_code == 200
    body = response.json()
    assert body["session_id"] is None
    assert body["messages"] == []
    assert body["emergency_warning"] is False
