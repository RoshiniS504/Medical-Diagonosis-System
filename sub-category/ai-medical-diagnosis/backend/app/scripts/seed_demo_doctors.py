"""Provisions demo doctor accounts, their specialties, and a rolling window
of real bookable appointment slots (master prompt §33/§54-55: "never
fabricate availability" — every slot this creates is a genuine
`appointment_slots` row, not a client-side invention).

Doctors are never created through public self-registration (§38) — this
script is the only place `users.role="doctor"` rows come from in this
academic-deployment context, the same "provisioned, not open self-serve"
posture voice/lab reference data already has.

Idempotent: re-running never duplicates a doctor (matched by email) or a
day's slots for a doctor that already has some in range — safe to run again
to extend the rolling availability window.

Run from the `backend/` directory:

    python -m app.scripts.seed_demo_doctors
"""
from __future__ import annotations

import json
from datetime import datetime, time, timedelta, timezone
from pathlib import Path

from app.core.security import hash_password
from app.db.database import SessionLocal
from app.models.appointment_slot import AppointmentSlot
from app.models.doctor import Doctor
from app.models.specialty import Specialty
from app.models.user import User

_SPECIALIST_MAPPING_PATH = Path(__file__).resolve().parent.parent / "rules" / "specialist_mapping.json"

# One or two demo doctors per specialty this platform actually suggests
# (app/rules/specialist_mapping.json) so every §32 suggestion can resolve to
# a real, bookable doctor. Passwords are fixed, printed below, and meant
# only for local/academic demonstration — never used as real credentials.
_DEMO_PASSWORD = "demo-doctor-password-1"
_DOCTORS = [
    {
        "email": "dr.okafor@example.com",
        "full_name": "Dr. Chidi Okafor",
        "specialty_slug": "endocrinology",
        "hospital_affiliation": "Lakeside Endocrine & Diabetes Clinic",
        "professional_bio": "Endocrinologist specializing in diabetes and thyroid management.",
        "years_experience": 11,
    },
    {
        "email": "dr.patel@example.com",
        "full_name": "Dr. Anjali Patel",
        "specialty_slug": "hepatology",
        "hospital_affiliation": "Riverside Liver & Digestive Health Center",
        "professional_bio": "Hepatologist focused on liver function disorders and preventive screening.",
        "years_experience": 14,
    },
    {
        "email": "dr.nakamura@example.com",
        "full_name": "Dr. Sora Nakamura",
        "specialty_slug": "hematology",
        "hospital_affiliation": "Cedar Grove Blood Disorders Clinic",
        "professional_bio": "Hematologist with a focus on anemia and blood-cell disorders.",
        "years_experience": 9,
    },
    {
        "email": "dr.reyes@example.com",
        "full_name": "Dr. Marco Reyes",
        "specialty_slug": "general_practice",
        "hospital_affiliation": "Downtown Family Health Clinic",
        "professional_bio": "General physician providing primary care and referral coordination.",
        "years_experience": 18,
    },
]

# Business-hours 30-minute slots, for the next 14 days — a real, bounded
# calendar, not an unlimited/infinite one.
SLOT_DAYS_AHEAD = 14
SLOT_START_HOUR = 9
SLOT_END_HOUR = 17
SLOT_MINUTES = 30


def _load_specialties() -> dict[str, str]:
    """slug -> display name, from the same config
    app/services/specialist_service.py reads — never a second, drifting
    copy of the specialty list."""
    with open(_SPECIALIST_MAPPING_PATH, encoding="utf-8") as f:
        config = json.load(f)
    slugs = {entry["slug"]: entry["specialty"] for entry in config["mapping"].values()}
    slugs[config["fallback"]["slug"]] = config["fallback"]["specialty"]
    return slugs


def _get_or_create_specialty(db, slug: str, name: str) -> Specialty:
    specialty = db.query(Specialty).filter(Specialty.slug == slug).first()
    if specialty is not None:
        return specialty
    specialty = Specialty(slug=slug, name=name)
    db.add(specialty)
    db.flush()
    return specialty


def _get_or_create_doctor(db, spec: dict, specialty: Specialty) -> tuple[Doctor, bool]:
    """Returns (doctor, created)."""
    user = db.query(User).filter(User.email == spec["email"]).first()
    if user is not None:
        doctor = db.query(Doctor).filter(Doctor.user_id == user.id).first()
        if doctor is not None:
            return doctor, False

    if user is None:
        user = User(email=spec["email"], password_hash=hash_password(_DEMO_PASSWORD), role="doctor")
        db.add(user)
        db.flush()
    else:
        user.role = "doctor"

    doctor = Doctor(
        user_id=user.id,
        full_name=spec["full_name"],
        specialty_id=specialty.id,
        hospital_affiliation=spec["hospital_affiliation"],
        professional_bio=spec["professional_bio"],
        years_experience=spec["years_experience"],
    )
    db.add(doctor)
    db.flush()
    return doctor, True


def _ensure_slots(db, doctor: Doctor) -> int:
    """Adds this doctor's business-hours slots for any of the next
    SLOT_DAYS_AHEAD days that don't already have at least one slot —
    idempotent per day, so re-running extends the rolling window instead of
    duplicating today's/tomorrow's slots. Returns how many were created."""
    today = datetime.now(timezone.utc).date()
    created = 0
    for day_offset in range(SLOT_DAYS_AHEAD):
        day = today + timedelta(days=day_offset)
        existing = (
            db.query(AppointmentSlot)
            .filter(
                AppointmentSlot.doctor_id == doctor.id,
                AppointmentSlot.start_at >= datetime.combine(day, time.min, tzinfo=timezone.utc),
                AppointmentSlot.start_at < datetime.combine(day + timedelta(days=1), time.min, tzinfo=timezone.utc),
            )
            .first()
        )
        if existing is not None:
            continue

        current = datetime.combine(day, time(hour=SLOT_START_HOUR), tzinfo=timezone.utc)
        day_end = datetime.combine(day, time(hour=SLOT_END_HOUR), tzinfo=timezone.utc)
        while current < day_end:
            db.add(
                AppointmentSlot(
                    doctor_id=doctor.id,
                    start_at=current,
                    end_at=current + timedelta(minutes=SLOT_MINUTES),
                    status="available",
                )
            )
            created += 1
            current += timedelta(minutes=SLOT_MINUTES)
    return created


def main() -> None:
    specialty_names = _load_specialties()
    db = SessionLocal()
    try:
        doctors_created = 0
        slots_created = 0
        for spec in _DOCTORS:
            specialty = _get_or_create_specialty(db, spec["specialty_slug"], specialty_names[spec["specialty_slug"]])
            doctor, created = _get_or_create_doctor(db, spec, specialty)
            if created:
                doctors_created += 1
            slots_created += _ensure_slots(db, doctor)
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()

    print(f"Doctors created: {doctors_created} (of {len(_DOCTORS)} configured)")
    print(f"Appointment slots created: {slots_created}")
    print(f"Demo doctor password (all accounts): {_DEMO_PASSWORD}")
    print("Demo doctor emails: " + ", ".join(d["email"] for d in _DOCTORS))


if __name__ == "__main__":
    main()
