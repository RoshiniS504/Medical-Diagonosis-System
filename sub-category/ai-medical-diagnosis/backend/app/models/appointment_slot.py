"""A real, doctor-owned block of bookable time (master prompt §33/§54-55:
"never fabricate availability"). Rows are created only by
app/scripts/seed_demo_doctors.py — never invented client-side. Booking an
appointment flips `status` to "booked" in the same transaction as creating
the Appointment row (app/services/appointment_service.py), the same
transactional discipline docs/04-database-design.md already applies to
visit creation."""
import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.db.database import Base


class AppointmentSlot(Base):
    __tablename__ = "appointment_slots"
    __table_args__ = (Index("ix_appointment_slots_doctor_id_start_at", "doctor_id", "start_at"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    doctor_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("doctors.id"), nullable=False)
    start_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    # "available" | "booked" | "expired" — DB CHECK-enforced (see the
    # migration), same "no impossible state" discipline as visits.status
    # (migration 0012).
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="available")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    doctor: Mapped["Doctor"] = relationship()
