"""Appointment booking (master prompt §35-37) — real slots, transactional
booking, ownership scoping, and the §54/§55 no-fabrication guarantees.
Booking is keyed by `scheduled_at` (a slot's start time), not a raw slot
id — app/services/appointment_service.py resolves it back to a real
`AppointmentSlot` row and consumes it atomically."""
from datetime import datetime, timedelta, timezone

from app.core.security import hash_password
from app.models.appointment_slot import AppointmentSlot
from app.models.doctor import Doctor
from app.models.specialty import Specialty
from app.models.user import User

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
    response = client.post("/api/v1/visits", json={}, headers=headers)
    assert response.status_code == 201
    return response.json()["id"]


def _create_doctor(db_session, email="doctor@example.com", specialty_slug="cardiology") -> Doctor:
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
    return doctor


def _create_slot(db_session, doctor: Doctor, hours_from_now: int = 24) -> AppointmentSlot:
    start = datetime.now(timezone.utc) + timedelta(hours=hours_from_now)
    slot = AppointmentSlot(doctor_id=doctor.id, start_at=start, end_at=start + timedelta(minutes=30))
    db_session.add(slot)
    db_session.commit()
    db_session.refresh(slot)
    return slot


def _iso(dt: datetime) -> str:
    return dt.isoformat()


def test_booking_requires_authentication(client):
    response = client.post(
        "/api/v1/appointments",
        json={
            "doctor_id": "00000000-0000-0000-0000-000000000000",
            "scheduled_at": _iso(datetime.now(timezone.utc)),
        },
    )
    assert response.status_code == 401


def test_book_appointment_confirms_and_consumes_the_slot(client, db_session):
    doctor = _create_doctor(db_session)
    slot = _create_slot(db_session, doctor)
    headers = _register_and_login(client)

    response = client.post(
        "/api/v1/appointments",
        json={
            "doctor_id": str(doctor.id),
            "scheduled_at": _iso(slot.start_at),
            "notes": "Follow-up on AI assessment.",
            "shared_data_categories": ["symptoms", "risk"],
        },
        headers=headers,
    )
    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "scheduled"
    assert body["notes"] == "Follow-up on AI assessment."
    assert body["shared_data_categories"] == ["symptoms", "risk"]
    assert body["visit_id"] is None
    assert body["doctor_name"] == "Dr. Test"

    # The slot is no longer offered as available.
    availability = client.get(f"/api/v1/doctors/{doctor.id}/availability", headers=headers)
    assert availability.json() == []


def test_book_appointment_without_notes_or_consent_still_works(client, db_session):
    """The current frontend doesn't collect a consent/data-sharing scope —
    booking must still succeed with just doctor_id + scheduled_at."""
    doctor = _create_doctor(db_session)
    slot = _create_slot(db_session, doctor)
    headers = _register_and_login(client)

    response = client.post(
        "/api/v1/appointments",
        json={"doctor_id": str(doctor.id), "scheduled_at": _iso(slot.start_at)},
        headers=headers,
    )
    assert response.status_code == 201
    assert response.json()["notes"] is None
    assert response.json()["shared_data_categories"] == []


def test_book_appointment_links_and_owns_the_visit(client, db_session):
    doctor = _create_doctor(db_session)
    slot = _create_slot(db_session, doctor)
    headers = _register_and_login(client)
    visit_id = _create_visit(client, headers)

    response = client.post(
        "/api/v1/appointments",
        json={"doctor_id": str(doctor.id), "scheduled_at": _iso(slot.start_at), "visit_id": visit_id},
        headers=headers,
    )
    assert response.status_code == 201
    assert response.json()["visit_id"] == visit_id


def test_book_appointment_rejects_another_patients_visit(client, db_session):
    doctor = _create_doctor(db_session)
    slot = _create_slot(db_session, doctor)
    headers_a = _register_and_login(client, email="a@example.com")
    visit_id = _create_visit(client, headers_a)

    headers_b = _register_and_login(client, email="b@example.com")
    response = client.post(
        "/api/v1/appointments",
        json={"doctor_id": str(doctor.id), "scheduled_at": _iso(slot.start_at), "visit_id": visit_id},
        headers=headers_b,
    )
    assert response.status_code == 404


def test_double_booking_the_same_slot_fails_for_the_second_patient(client, db_session):
    doctor = _create_doctor(db_session)
    slot = _create_slot(db_session, doctor)
    headers_a = _register_and_login(client, email="a@example.com")
    headers_b = _register_and_login(client, email="b@example.com")

    first = client.post(
        "/api/v1/appointments",
        json={"doctor_id": str(doctor.id), "scheduled_at": _iso(slot.start_at)},
        headers=headers_a,
    )
    assert first.status_code == 201

    second = client.post(
        "/api/v1/appointments",
        json={"doctor_id": str(doctor.id), "scheduled_at": _iso(slot.start_at)},
        headers=headers_b,
    )
    assert second.status_code == 409
    assert second.json()["error"]["code"] == "SLOT_NO_LONGER_AVAILABLE"


def test_booking_an_unlisted_timestamp_returns_404(client, db_session):
    doctor = _create_doctor(db_session)
    headers = _register_and_login(client)
    response = client.post(
        "/api/v1/appointments",
        json={"doctor_id": str(doctor.id), "scheduled_at": _iso(datetime.now(timezone.utc) + timedelta(hours=5))},
        headers=headers,
    )
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "SLOT_NOT_FOUND"


def test_cancel_appointment_frees_the_slot(client, db_session):
    doctor = _create_doctor(db_session)
    slot = _create_slot(db_session, doctor)
    headers = _register_and_login(client)

    booking = client.post(
        "/api/v1/appointments",
        json={"doctor_id": str(doctor.id), "scheduled_at": _iso(slot.start_at)},
        headers=headers,
    )
    appointment_id = booking.json()["id"]

    cancelled = client.post(f"/api/v1/appointments/{appointment_id}/cancel", headers=headers)
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"

    availability = client.get(f"/api/v1/doctors/{doctor.id}/availability", headers=headers)
    assert [s["id"] for s in availability.json()] == [str(slot.id)]


def test_cancel_is_idempotent(client, db_session):
    doctor = _create_doctor(db_session)
    slot = _create_slot(db_session, doctor)
    headers = _register_and_login(client)
    booking = client.post(
        "/api/v1/appointments",
        json={"doctor_id": str(doctor.id), "scheduled_at": _iso(slot.start_at)},
        headers=headers,
    )
    appointment_id = booking.json()["id"]

    client.post(f"/api/v1/appointments/{appointment_id}/cancel", headers=headers)
    second = client.post(f"/api/v1/appointments/{appointment_id}/cancel", headers=headers)
    assert second.status_code == 200
    assert second.json()["status"] == "cancelled"


def test_appointment_not_visible_to_another_patient(client, db_session):
    doctor = _create_doctor(db_session)
    slot = _create_slot(db_session, doctor)
    headers_a = _register_and_login(client, email="a@example.com")
    booking = client.post(
        "/api/v1/appointments",
        json={"doctor_id": str(doctor.id), "scheduled_at": _iso(slot.start_at)},
        headers=headers_a,
    )
    appointment_id = booking.json()["id"]

    headers_b = _register_and_login(client, email="b@example.com")
    response = client.get(f"/api/v1/appointments/{appointment_id}", headers=headers_b)
    assert response.status_code == 404


def test_list_appointments_returns_only_the_callers_own(client, db_session):
    doctor = _create_doctor(db_session)
    slot_a = _create_slot(db_session, doctor, hours_from_now=24)
    slot_b = _create_slot(db_session, doctor, hours_from_now=48)
    headers_a = _register_and_login(client, email="a@example.com")
    headers_b = _register_and_login(client, email="b@example.com")

    client.post(
        "/api/v1/appointments",
        json={"doctor_id": str(doctor.id), "scheduled_at": _iso(slot_a.start_at)},
        headers=headers_a,
    )
    client.post(
        "/api/v1/appointments",
        json={"doctor_id": str(doctor.id), "scheduled_at": _iso(slot_b.start_at)},
        headers=headers_b,
    )

    response = client.get("/api/v1/appointments", headers=headers_a)
    assert len(response.json()) == 1


def test_book_nonexistent_doctor_returns_404(client):
    headers = _register_and_login(client)
    response = client.post(
        "/api/v1/appointments",
        json={
            "doctor_id": "00000000-0000-0000-0000-000000000000",
            "scheduled_at": _iso(datetime.now(timezone.utc)),
        },
        headers=headers,
    )
    assert response.status_code == 404
