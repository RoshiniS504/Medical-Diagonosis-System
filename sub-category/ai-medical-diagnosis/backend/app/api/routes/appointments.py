import uuid

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.api.deps import client_ip, get_current_patient
from app.db.database import get_db
from app.models.appointment import Appointment
from app.models.patient import Patient
from app.schemas.appointment import AppointmentOut, BookAppointmentRequest
from app.services import appointment_service

router = APIRouter(prefix="/api/v1/appointments", tags=["appointments"])


def _to_appointment_out(appointment: Appointment) -> AppointmentOut:
    return AppointmentOut(
        id=appointment.id,
        doctor_name=appointment.doctor.full_name,
        scheduled_at=appointment.slot.start_at,
        patient_id=appointment.patient_id,
        visit_id=appointment.visit_id,
        status=appointment.status,
        notes=appointment.notes,
        shared_data_categories=appointment.shared_data_categories,
        created_at=appointment.created_at,
    )


@router.post("", response_model=AppointmentOut, status_code=201)
def book_appointment(
    payload: BookAppointmentRequest,
    request: Request,
    db: Session = Depends(get_db),
    patient: Patient = Depends(get_current_patient),
) -> AppointmentOut:
    appointment = appointment_service.book_appointment(
        db,
        patient,
        doctor_id=payload.doctor_id,
        scheduled_at=payload.scheduled_at,
        visit_id=payload.visit_id,
        notes=payload.notes,
        shared_data_categories=payload.shared_data_categories,
        ip_address=client_ip(request),
    )
    return _to_appointment_out(appointment)


@router.get("", response_model=list[AppointmentOut])
def list_appointments(
    db: Session = Depends(get_db),
    patient: Patient = Depends(get_current_patient),
) -> list[AppointmentOut]:
    appointments = appointment_service.list_patient_appointments(db, patient)
    return [_to_appointment_out(a) for a in appointments]


@router.get("/{appointment_id}", response_model=AppointmentOut)
def get_appointment(
    appointment_id: uuid.UUID,
    db: Session = Depends(get_db),
    patient: Patient = Depends(get_current_patient),
) -> AppointmentOut:
    appointment = appointment_service.get_owned_appointment(db, patient, appointment_id)
    return _to_appointment_out(appointment)


@router.post("/{appointment_id}/cancel", response_model=AppointmentOut)
def cancel_appointment(
    appointment_id: uuid.UUID,
    request: Request,
    db: Session = Depends(get_db),
    patient: Patient = Depends(get_current_patient),
) -> AppointmentOut:
    appointment = appointment_service.cancel_appointment(db, patient, appointment_id, client_ip(request))
    return _to_appointment_out(appointment)
