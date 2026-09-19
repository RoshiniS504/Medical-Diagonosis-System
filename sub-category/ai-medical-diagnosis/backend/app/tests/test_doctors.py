"""Doctor directory (master prompt §33-34) — real doctors/specialties/slots
only, created directly via the ORM here (mirroring what
app/scripts/seed_demo_doctors.py does for a real environment) rather than
through any public doctor-registration endpoint, since none exists (§38)."""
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


def test_list_doctors_requires_authentication(client):
    response = client.get("/api/v1/doctors")
    assert response.status_code == 401


def test_list_doctors_returns_real_doctor_with_no_fabricated_availability(client, db_session):
    doctor = _create_doctor(db_session)
    headers = _register_and_login(client)

    response = client.get("/api/v1/doctors", headers=headers)
    assert response.status_code == 200
    body = response.json()
    assert len(body) == 1
    assert body[0]["id"] == str(doctor.id)
    assert body[0]["specialty"] == "cardiology"
    # No slots created yet — never a fabricated "next available" time.
    assert body[0]["next_available_slot_at"] is None


def test_list_doctors_filters_by_specialty(client, db_session):
    _create_doctor(db_session, email="cardio@example.com", specialty_slug="cardiology")
    _create_doctor(db_session, email="neuro@example.com", specialty_slug="neurology")
    headers = _register_and_login(client)

    response = client.get("/api/v1/doctors?specialty=neurology", headers=headers)
    body = response.json()
    assert len(body) == 1
    assert body[0]["specialty"] == "neurology"


def test_get_doctor_shows_next_available_slot_from_a_real_row(client, db_session):
    doctor = _create_doctor(db_session)
    slot = _create_slot(db_session, doctor)
    headers = _register_and_login(client)

    response = client.get(f"/api/v1/doctors/{doctor.id}", headers=headers)
    assert response.status_code == 200
    assert response.json()["next_available_slot_at"] is not None

    availability = client.get(f"/api/v1/doctors/{doctor.id}/availability", headers=headers)
    assert availability.status_code == 200
    assert [s["id"] for s in availability.json()] == [str(slot.id)]


def test_doctor_availability_empty_state_is_not_an_error(client, db_session):
    """A real doctor with no slots is a legitimate §55 empty state, not a
    fabricated slot and not an error response."""
    doctor = _create_doctor(db_session)
    headers = _register_and_login(client)

    response = client.get(f"/api/v1/doctors/{doctor.id}/availability", headers=headers)
    assert response.status_code == 200
    assert response.json() == []


def test_get_unknown_doctor_returns_404(client):
    headers = _register_and_login(client)
    response = client.get("/api/v1/doctors/00000000-0000-0000-0000-000000000000", headers=headers)
    assert response.status_code == 404


def test_suggested_specialist_resolves_to_a_real_bookable_doctor(client, db_session):
    """§32's suggestion slug must line up with a real, seeded specialty —
    regression check that the two never silently drift apart."""
    _create_doctor(db_session, specialty_slug="cardiology")
    headers = _register_and_login(client)

    suggestion = client.get("/api/v1/specialists/suggested?condition_type=heart_disease", headers=headers)
    slug = suggestion.json()["slug"]

    directory = client.get(f"/api/v1/doctors?specialty={slug}", headers=headers)
    assert len(directory.json()) == 1
