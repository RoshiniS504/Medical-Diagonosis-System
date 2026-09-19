"""Doctor directory (master prompt §33-34) — read-only over doctors
provisioned by app/scripts/seed_demo_doctors.py. Never fabricates a doctor
or an availability slot; every value returned here traces to a real row
(§54-55)."""
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone

from sqlalchemy.orm import Session, joinedload

from app.core.exceptions import AppError
from app.models.appointment_slot import AppointmentSlot
from app.models.doctor import Doctor
from app.models.specialty import Specialty


@dataclass(frozen=True)
class DoctorWithAvailability:
    doctor: Doctor
    next_available_slot_at: datetime | None


def next_available_slot(db: Session, doctor_id: uuid.UUID) -> AppointmentSlot | None:
    """Public (also used by app/api/routes/appointments.py to enrich an
    already-booked appointment's embedded doctor card, not just the
    directory listing below)."""
    return (
        db.query(AppointmentSlot)
        .filter(
            AppointmentSlot.doctor_id == doctor_id,
            AppointmentSlot.status == "available",
            AppointmentSlot.start_at > datetime.now(timezone.utc),
        )
        .order_by(AppointmentSlot.start_at)
        .first()
    )


def list_doctors(db: Session, specialty_slug: str | None = None) -> list[DoctorWithAvailability]:
    query = (
        db.query(Doctor)
        .options(joinedload(Doctor.specialty))
        .filter(Doctor.is_active.is_(True), Doctor.deleted_at.is_(None))
    )
    if specialty_slug is not None:
        query = query.join(Specialty, Doctor.specialty_id == Specialty.id).filter(Specialty.slug == specialty_slug)
    doctors = query.order_by(Doctor.full_name).all()

    result: list[DoctorWithAvailability] = []
    for doctor in doctors:
        slot = next_available_slot(db, doctor.id)
        result.append(DoctorWithAvailability(doctor=doctor, next_available_slot_at=slot.start_at if slot else None))
    return result


def get_doctor(db: Session, doctor_id: uuid.UUID) -> Doctor:
    doctor = (
        db.query(Doctor)
        .options(joinedload(Doctor.specialty))
        .filter(Doctor.id == doctor_id, Doctor.is_active.is_(True), Doctor.deleted_at.is_(None))
        .first()
    )
    if doctor is None:
        raise AppError("DOCTOR_NOT_FOUND", "Doctor not found.", 404)
    return doctor


def list_available_slots(
    db: Session,
    doctor_id: uuid.UUID,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
) -> list[AppointmentSlot]:
    get_doctor(db, doctor_id)  # 404s if the doctor doesn't exist or is inactive
    query = db.query(AppointmentSlot).filter(
        AppointmentSlot.doctor_id == doctor_id,
        AppointmentSlot.status == "available",
        AppointmentSlot.start_at > datetime.now(timezone.utc),
    )
    if date_from is not None:
        query = query.filter(AppointmentSlot.start_at >= date_from)
    if date_to is not None:
        query = query.filter(AppointmentSlot.start_at <= date_to)
    return query.order_by(AppointmentSlot.start_at).all()
