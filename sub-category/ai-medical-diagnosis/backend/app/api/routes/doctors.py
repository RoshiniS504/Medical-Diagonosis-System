import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_patient
from app.db.database import get_db
from app.models.patient import Patient
from app.schemas.doctor import AppointmentSlotOut, DoctorOut
from app.services import doctor_service

router = APIRouter(prefix="/api/v1/doctors", tags=["doctors"])


def _to_doctor_out(entry: doctor_service.DoctorWithAvailability) -> DoctorOut:
    doctor = entry.doctor
    return DoctorOut(
        id=doctor.id,
        full_name=doctor.full_name,
        specialty=doctor.specialty.slug,
        hospital_affiliation=doctor.hospital_affiliation,
        professional_bio=doctor.professional_bio,
        years_experience=doctor.years_experience,
        next_available_slot_at=entry.next_available_slot_at,
    )


@router.get("", response_model=list[DoctorOut])
def list_doctors(
    specialty: str | None = Query(default=None, description="Specialty slug to filter by."),
    db: Session = Depends(get_db),
    _patient: Patient = Depends(get_current_patient),
) -> list[DoctorOut]:
    """Master prompt §33-34: real doctors only, provisioned by
    app/scripts/seed_demo_doctors.py — an empty list here is a legitimate
    §54 'no suitable specialist is currently available' state, not an
    error, and the frontend must render it as such rather than retrying."""
    entries = doctor_service.list_doctors(db, specialty_slug=specialty)
    return [_to_doctor_out(e) for e in entries]


@router.get("/{doctor_id}", response_model=DoctorOut)
def get_doctor(
    doctor_id: uuid.UUID,
    db: Session = Depends(get_db),
    _patient: Patient = Depends(get_current_patient),
) -> DoctorOut:
    doctor = doctor_service.get_doctor(db, doctor_id)
    slot = doctor_service.next_available_slot(db, doctor_id)
    return DoctorOut(
        id=doctor.id,
        full_name=doctor.full_name,
        specialty=doctor.specialty.slug,
        hospital_affiliation=doctor.hospital_affiliation,
        professional_bio=doctor.professional_bio,
        years_experience=doctor.years_experience,
        next_available_slot_at=slot.start_at if slot else None,
    )


@router.get("/{doctor_id}/availability", response_model=list[AppointmentSlotOut])
def get_doctor_availability(
    doctor_id: uuid.UUID,
    date_from: datetime | None = Query(default=None),
    date_to: datetime | None = Query(default=None),
    db: Session = Depends(get_db),
    _patient: Patient = Depends(get_current_patient),
) -> list[AppointmentSlotOut]:
    """An empty list is a legitimate §55 'no available appointment slots'
    state for a real doctor who simply has none open in range — never
    fabricated to avoid showing an empty state."""
    slots = doctor_service.list_available_slots(db, doctor_id, date_from=date_from, date_to=date_to)
    return [AppointmentSlotOut(id=s.id, start_time=s.start_at, end_time=s.end_at) for s in slots]
