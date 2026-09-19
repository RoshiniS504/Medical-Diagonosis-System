"""Appointment booking schemas (master prompt §35-37). Booking is keyed by
`scheduled_at` (a specific slot's start time) rather than a raw slot id —
the service layer resolves it back to a real `AppointmentSlot` row and
consumes it atomically (app/services/appointment_service.py), so the
race-safety of a real bookable-slot model is preserved even though the
client never has to know a slot id exists."""
import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class BookAppointmentRequest(BaseModel):
    doctor_id: uuid.UUID
    scheduled_at: datetime
    visit_id: uuid.UUID | None = None
    notes: str | None = Field(default=None, max_length=2000)
    # What the patient explicitly agreed to share with the doctor (§37) —
    # e.g. ["symptoms", "test_results", "prediction", "risk",
    # "shap_explanation"]. Optional/empty until a consent-screen UI sets
    # it — never defaulted to "everything."
    shared_data_categories: list[str] = Field(default_factory=list)


class AppointmentOut(BaseModel):
    id: uuid.UUID
    doctor_name: str
    scheduled_at: datetime
    patient_id: uuid.UUID
    visit_id: uuid.UUID | None
    # "pending" | "scheduled" | "cancelled" | "completed" | "expired"
    status: str
    notes: str | None
    shared_data_categories: list[str]
    created_at: datetime
