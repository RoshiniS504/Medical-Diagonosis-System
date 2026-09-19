"""Doctor login, role boundaries, case review, and consultation (master
prompt §38-43). Doctor login reuses the same POST /api/v1/auth/login every
patient uses (decision: no parallel doctor auth endpoint) — the frontend
routes on the response's `role` field, tested here at the API level."""
from datetime import datetime, timedelta, timezone

from app.core.security import hash_password
from app.models.appointment_slot import AppointmentSlot
from app.models.doctor import Doctor
from app.models.specialty import Specialty
from app.models.user import User

STRONG_PASSWORD = "a-strong-password-1"


def _register_patient(client, email="patient@example.com") -> dict:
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
    return {"Authorization": f"Bearer {login.json()['access_token']}"}, login.json()


def _create_doctor_and_login(client, db_session, email="doctor@example.com", specialty_slug="cardiology"):
    specialty = db_session.query(Specialty).filter(Specialty.slug == specialty_slug).first()
    if specialty is None:
        specialty = Specialty(slug=specialty_slug, name=specialty_slug.title())
        db_session.add(specialty)
        db_session.flush()

    user = User(email=email, password_hash=hash_password(STRONG_PASSWORD), role="doctor")
    db_session.add(user)
    db_session.flush()
    doctor = Doctor(user_id=user.id, full_name="Dr. Test", specialty_id=specialty.id)
    db_session.add(doctor)
    db_session.commit()
    db_session.refresh(doctor)

    login = client.post("/api/v1/auth/login", json={"email": email, "password": STRONG_PASSWORD})
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    return doctor, headers, login.json()


def _create_slot(db_session, doctor: Doctor, hours_from_now: int = 24) -> AppointmentSlot:
    start = datetime.now(timezone.utc) + timedelta(hours=hours_from_now)
    slot = AppointmentSlot(doctor_id=doctor.id, start_at=start, end_at=start + timedelta(minutes=30))
    db_session.add(slot)
    db_session.commit()
    db_session.refresh(slot)
    return slot


def _book_appointment(client, patient_headers, doctor, slot, visit_id=None) -> dict:
    payload = {"doctor_id": str(doctor.id), "scheduled_at": slot.start_at.isoformat()}
    if visit_id:
        payload["visit_id"] = visit_id
    response = client.post("/api/v1/appointments", json=payload, headers=patient_headers)
    assert response.status_code == 201
    return response.json()


def test_login_response_reports_role_for_both_account_types(client, db_session):
    _, patient_login = _register_patient(client)
    assert patient_login["role"] == "patient"

    _, _, doctor_login = _create_doctor_and_login(client, db_session)
    assert doctor_login["role"] == "doctor"


def test_patient_token_cannot_reach_doctor_routes(client):
    patient_headers, _ = _register_patient(client)
    response = client.get("/api/v1/doctor/appointments", headers=patient_headers)
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "DOCTOR_NOT_FOUND"


def test_doctor_token_cannot_reach_patient_only_profile(client, db_session):
    _, doctor_headers, _ = _create_doctor_and_login(client, db_session)
    response = client.get("/api/v1/patients/me", headers=doctor_headers)
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "PATIENT_NOT_FOUND"


def test_doctor_profile_reports_specialty_and_hospital_affiliation(client, db_session):
    doctor, headers, _ = _create_doctor_and_login(client, db_session, specialty_slug="neurology")
    doctor.hospital_affiliation = "Cedar Grove Neurology Associates"
    db_session.add(doctor)
    db_session.commit()

    response = client.get("/api/v1/doctor/me", headers=headers)
    assert response.status_code == 200
    body = response.json()
    assert body["specialty"] == "neurology"
    assert body["hospital_affiliation"] == "Cedar Grove Neurology Associates"


def test_doctor_sees_own_appointments_only(client, db_session):
    doctor_a, headers_a, _ = _create_doctor_and_login(client, db_session, email="a@example.com")
    doctor_b, headers_b, _ = _create_doctor_and_login(
        client, db_session, email="b@example.com", specialty_slug="neurology"
    )
    patient_headers, _ = _register_patient(client)
    slot = _create_slot(db_session, doctor_a)
    _book_appointment(client, patient_headers, doctor_a, slot)

    response_a = client.get("/api/v1/doctor/appointments", headers=headers_a)
    assert len(response_a.json()) == 1
    assert response_a.json()[0]["status"] == "scheduled"

    response_b = client.get("/api/v1/doctor/appointments", headers=headers_b)
    assert response_b.json() == []


def test_doctor_cannot_view_another_doctors_case(client, db_session):
    doctor_a, headers_a, _ = _create_doctor_and_login(client, db_session, email="a@example.com")
    doctor_b, headers_b, _ = _create_doctor_and_login(
        client, db_session, email="b@example.com", specialty_slug="neurology"
    )
    patient_headers, _ = _register_patient(client)
    slot = _create_slot(db_session, doctor_a)
    appointment = _book_appointment(client, patient_headers, doctor_a, slot)

    response = client.get(f"/api/v1/doctor/appointments/{appointment['id']}/case", headers=headers_b)
    assert response.status_code == 404


def test_case_summary_without_a_linked_visit_is_empty_but_not_an_error(client, db_session):
    doctor, doctor_headers, _ = _create_doctor_and_login(client, db_session)
    patient_headers, _ = _register_patient(client)
    slot = _create_slot(db_session, doctor)
    appointment = _book_appointment(client, patient_headers, doctor, slot)  # no visit_id

    response = client.get(f"/api/v1/doctor/appointments/{appointment['id']}/case", headers=doctor_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["visit"] is None
    assert body["symptoms"] == []
    assert body["latest_prediction"] is None
    assert body["consultation"] is None
    assert body["appointment"]["patient_id"] is not None


def test_case_summary_reflects_the_linked_visits_ai_generated_data(client, db_session):
    doctor, doctor_headers, _ = _create_doctor_and_login(client, db_session)
    patient_headers, _ = _register_patient(client)
    visit_id = client.post("/api/v1/visits", json={}, headers=patient_headers).json()["id"]
    client.post(
        "/api/v1/symptoms",
        json={"visit_id": visit_id, "raw_text": "chest pain", "source": "text"},
        headers=patient_headers,
    )
    slot = _create_slot(db_session, doctor)
    appointment = _book_appointment(client, patient_headers, doctor, slot, visit_id=visit_id)

    response = client.get(f"/api/v1/doctor/appointments/{appointment['id']}/case", headers=doctor_headers)
    body = response.json()
    assert body["visit"]["id"] == visit_id
    assert body["visit"]["condition_type"] == "heart_disease"
    assert {s["name"] for s in body["symptoms"]} == {"chest pain"}
    assert any(t["test_name"] == "Resting Electrocardiogram (ECG)" for t in body["test_recommendations"])
    assert body["laboratory_results"] == []


def test_doctor_can_update_consultation_notes(client, db_session):
    doctor, doctor_headers, _ = _create_doctor_and_login(client, db_session)
    patient_headers, _ = _register_patient(client)
    slot = _create_slot(db_session, doctor)
    appointment = _book_appointment(client, patient_headers, doctor, slot)

    response = client.post(
        f"/api/v1/doctor/appointments/{appointment['id']}/consultation",
        json={"clinical_notes": "Patient reports improvement.", "assessment": "Stable.", "status": "completed"},
        headers=doctor_headers,
    )
    assert response.status_code == 200
    body = response.json()
    assert body["clinical_notes"] == "Patient reports improvement."
    assert body["assessment"] == "Stable."
    assert body["status"] == "completed"

    case = client.get(f"/api/v1/doctor/appointments/{appointment['id']}/case", headers=doctor_headers)
    assert case.json()["consultation"]["clinical_notes"] == "Patient reports improvement."


def test_doctor_requested_test_appears_for_the_patient_and_survives_resubmission(client, db_session):
    """Regression test for the rule_engine_service.py fix: a doctor-requested
    TestRecommendation (source='doctor_requested') must not be deleted when
    the patient later resubmits symptoms (master prompt §43)."""
    doctor, doctor_headers, _ = _create_doctor_and_login(client, db_session)
    patient_headers, _ = _register_patient(client)
    visit_id = client.post("/api/v1/visits", json={}, headers=patient_headers).json()["id"]
    client.post(
        "/api/v1/symptoms",
        json={"visit_id": visit_id, "raw_text": "chest pain", "source": "text"},
        headers=patient_headers,
    )
    slot = _create_slot(db_session, doctor)
    appointment = _book_appointment(client, patient_headers, doctor, slot, visit_id=visit_id)

    request_response = client.post(
        f"/api/v1/doctor/appointments/{appointment['id']}/test-requests",
        json={"test_name": "Chest X-Ray", "reason": "Rule out structural causes."},
        headers=doctor_headers,
    )
    assert request_response.status_code == 201
    assert request_response.json()["ai_interpretation_available"] is False

    # The patient resubmits symptoms — must not wipe out the doctor's request.
    resubmit = client.post(
        "/api/v1/symptoms",
        json={"visit_id": visit_id, "raw_text": "chest pain", "source": "text"},
        headers=patient_headers,
    )
    test_names = {r["test_name"] for r in resubmit.json()["test_recommendations"]}
    assert "Chest X-Ray" in test_names

    recommendations = client.get(f"/api/v1/tests/recommendations?visit_id={visit_id}", headers=patient_headers)
    assert any(r["test_name"] == "Chest X-Ray" for r in recommendations.json())


def test_test_request_reason_is_optional(client, db_session):
    """The current frontend allows ordering a test with no typed reason."""
    doctor, doctor_headers, _ = _create_doctor_and_login(client, db_session)
    patient_headers, _ = _register_patient(client)
    visit_id = client.post("/api/v1/visits", json={}, headers=patient_headers).json()["id"]
    slot = _create_slot(db_session, doctor)
    appointment = _book_appointment(client, patient_headers, doctor, slot, visit_id=visit_id)

    response = client.post(
        f"/api/v1/doctor/appointments/{appointment['id']}/test-requests",
        json={"test_name": "Echocardiogram"},
        headers=doctor_headers,
    )
    assert response.status_code == 201
    assert response.json()["explanation"]  # never blank


def test_test_request_requires_a_visit_linked_appointment(client, db_session):
    doctor, doctor_headers, _ = _create_doctor_and_login(client, db_session)
    patient_headers, _ = _register_patient(client)
    slot = _create_slot(db_session, doctor)
    appointment = _book_appointment(client, patient_headers, doctor, slot)  # no visit_id

    response = client.post(
        f"/api/v1/doctor/appointments/{appointment['id']}/test-requests",
        json={"test_name": "Chest X-Ray", "reason": "Screening."},
        headers=doctor_headers,
    )
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "NO_VISIT_LINKED"
