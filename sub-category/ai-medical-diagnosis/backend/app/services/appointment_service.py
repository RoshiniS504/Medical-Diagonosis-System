"""Appointment booking (master prompt §35-37). Consuming a slot and
creating the Appointment row happen in one transaction — the same
transactional discipline docs/04-database-design.md applies to visit
creation — so a slot can never end up "booked" without a matching
Appointment, or vice versa. `appointment_slots.id` being unique on
`appointments.slot_id` (migration 0015) backstops the row lock below
against any double-booking race.
"""
import uuid
from datetime import datetime, timezone

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.core.exceptions import AppError
from app.models.appointment import Appointment
from app.models.appointment_slot import AppointmentSlot
from app.models.doctor import Doctor
from app.models.patient import Patient
from app.services import audit_service, doctor_service, visit_service


def book_appointment(
    db: Session,
    patient: Patient,
    *,
    doctor_id: uuid.UUID,
    scheduled_at: datetime,
    visit_id: uuid.UUID | None,
    notes: str | None,
    shared_data_categories: list[str],
    ip_address: str | None,
) -> Appointment:
    """Booking is keyed by `scheduled_at` (a slot's start time), not a raw
    slot id the client would have to track — resolved back to a real
    `AppointmentSlot` row here and consumed atomically (`with_for_update`),
    so the slot-integrity/race-safety of a real bookable-slot model is
    preserved even though the API surface never exposes a slot id."""
    doctor_service.get_doctor(db, doctor_id)  # 404 if the doctor doesn't exist or is inactive

    if visit_id is not None:
        visit_service.get_owned_visit(db, patient, visit_id)  # ownership check, 404 if not this patient's

    slot = (
        db.query(AppointmentSlot)
        .filter(AppointmentSlot.doctor_id == doctor_id, AppointmentSlot.start_at == scheduled_at)
        .with_for_update()
        .first()
    )
    if slot is None:
        raise AppError("SLOT_NOT_FOUND", "Appointment slot not found.", 404)
    if slot.status != "available" or slot.start_at <= datetime.now(timezone.utc):
        # Either a genuine race (another patient booked it first) or a
        # stale/expired slot — never presented as a fabricated success
        # either way (§54-55).
        raise AppError("SLOT_NO_LONGER_AVAILABLE", "This appointment slot is no longer available.", 409)

    appointment = Appointment(
        patient_id=patient.id,
        doctor_id=doctor_id,
        slot_id=slot.id,
        visit_id=visit_id,
        status="scheduled",
        notes=notes,
        shared_data_categories=shared_data_categories,
        consented_at=datetime.now(timezone.utc) if shared_data_categories else None,
    )
    try:
        slot.status = "booked"
        db.add(appointment)
        db.flush()  # assigns appointment.id before the audit row below references it
        audit_service.log_action(
            db,
            user_id=patient.user_id,
            action="appointment_booked",
            resource_type="appointment",
            resource_id=appointment.id,
            ip_address=ip_address,
        )
        db.commit()
    except IntegrityError:
        db.rollback()
        raise AppError("SLOT_NO_LONGER_AVAILABLE", "This appointment slot is no longer available.", 409)
    except Exception:
        db.rollback()
        raise
    db.refresh(appointment)
    return appointment


def list_patient_appointments(db: Session, patient: Patient) -> list[Appointment]:
    return (
        db.query(Appointment)
        .options(joinedload(Appointment.doctor).joinedload(Doctor.specialty), joinedload(Appointment.slot))
        .filter(Appointment.patient_id == patient.id)
        .order_by(Appointment.created_at.desc())
        .all()
    )


def get_owned_appointment(db: Session, patient: Patient, appointment_id: uuid.UUID) -> Appointment:
    appointment = (
        db.query(Appointment)
        .options(joinedload(Appointment.doctor).joinedload(Doctor.specialty), joinedload(Appointment.slot))
        .filter(Appointment.id == appointment_id, Appointment.patient_id == patient.id)
        .first()
    )
    if appointment is None:
        # 404, not 403 — never confirm to the caller that another patient's
        # appointment exists (docs/12-security.md, master prompt §11).
        raise AppError("APPOINTMENT_NOT_FOUND", "Appointment not found.", 404)
    return appointment


def cancel_appointment(db: Session, patient: Patient, appointment_id: uuid.UUID, ip_address: str | None) -> Appointment:
    appointment = get_owned_appointment(db, patient, appointment_id)
    if appointment.status in ("cancelled", "completed"):
        return appointment  # idempotent, same spirit as visit_state.cancel
    try:
        appointment.status = "cancelled"
        slot = db.get(AppointmentSlot, appointment.slot_id)
        if slot is not None and slot.status == "booked":
            slot.status = "available"  # frees the slot back up — never left permanently stuck
        audit_service.log_action(
            db,
            user_id=patient.user_id,
            action="appointment_cancelled",
            resource_type="appointment",
            resource_id=appointment.id,
            ip_address=ip_address,
        )
        db.commit()
    except Exception:
        db.rollback()
        raise
    db.refresh(appointment)
    return appointment


# --- doctor-side ---


def get_owned_appointment_for_doctor(db: Session, doctor: Doctor, appointment_id: uuid.UUID) -> Appointment:
    appointment = (
        db.query(Appointment)
        .options(joinedload(Appointment.doctor).joinedload(Doctor.specialty), joinedload(Appointment.slot))
        .filter(Appointment.id == appointment_id, Appointment.doctor_id == doctor.id)
        .first()
    )
    if appointment is None:
        raise AppError("APPOINTMENT_NOT_FOUND", "Appointment not found.", 404)
    return appointment


def list_doctor_appointments(db: Session, doctor: Doctor) -> list[Appointment]:
    """Every non-cancelled appointment for this doctor, ordered by its
    slot's start time. Deliberately returns the full list rather than
    accepting a 'today'/'upcoming' filter server-side — same Python-side
    filtering precedent already documented in visit_service.list_visits
    (always scoped to one doctor's own appointments, never the whole
    table); the frontend splits today's vs. upcoming from `slot.start_at`."""
    return (
        db.query(Appointment)
        .options(joinedload(Appointment.doctor).joinedload(Doctor.specialty), joinedload(Appointment.slot))
        .join(AppointmentSlot, Appointment.slot_id == AppointmentSlot.id)
        .filter(Appointment.doctor_id == doctor.id, Appointment.status != "cancelled")
        .order_by(AppointmentSlot.start_at)
        .all()
    )
