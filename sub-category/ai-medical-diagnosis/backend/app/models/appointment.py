"""A booked appointment: one patient, one doctor, one consumed slot (master
prompt §35-37). `shared_data_categories` records exactly what the patient
consented to share with the doctor at booking time (§37) — never assumed to
be "everything."."""
import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.db.database import Base


class Appointment(Base):
    __tablename__ = "appointments"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    patient_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("patients.id"), nullable=False, index=True
    )
    doctor_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("doctors.id"), nullable=False, index=True
    )
    slot_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("appointment_slots.id"), nullable=False, unique=True
    )
    # The visit whose escalation prompted this booking, if any — nullable
    # since a slot could in principle be booked without an active visit;
    # every M6 booking sets it.
    visit_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("visits.id"), nullable=True)
    # "pending" | "scheduled" | "cancelled" | "completed" | "expired" —
    # DB CHECK-enforced (see the migration).
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="scheduled")
    # Free-text reason-for-visit/notes the patient enters at booking time
    # (distinct from the doctor's own `consultations.clinical_notes`).
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Which categories of the visit's data the patient consented to share
    # (§37) — e.g. ["symptoms", "test_results", "prediction", "risk",
    # "shap_explanation"]. Always exactly what was consented, never assumed;
    # optional/empty until a consent-screen UI sets it.
    shared_data_categories: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    consented_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    patient: Mapped["Patient"] = relationship()
    doctor: Mapped["Doctor"] = relationship()
    slot: Mapped["AppointmentSlot"] = relationship()
    visit: Mapped["Visit"] = relationship()
    consultation: Mapped["Consultation"] = relationship(back_populates="appointment", uselist=False)
