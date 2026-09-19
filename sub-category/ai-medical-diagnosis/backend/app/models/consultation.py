"""Doctor-authored consultation record (master prompt §41-42) — clearly
separated from AI-generated content in every API shape it appears in, never
merged into Prediction/RiskAssessment responses. One consultation per
appointment (1:1, `appointment_id` unique), updated in place as the doctor
adds notes/assessment/follow-up over the course of a case, unlike the
patient-facing append-only tables (predictions/laboratory_results/reports)
— a consultation is one evolving professional record, not a series of
independent submissions."""
import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.db.database import Base


class Consultation(Base):
    __tablename__ = "consultations"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    appointment_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("appointments.id"), nullable=False, unique=True
    )
    doctor_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("doctors.id"), nullable=False)
    patient_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("patients.id"), nullable=False, index=True
    )
    clinical_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    assessment: Mapped[str | None] = mapped_column(Text, nullable=True)
    follow_up_recommendation: Mapped[str | None] = mapped_column(Text, nullable=True)
    # "draft" | "completed" — DB CHECK-enforced (see the migration).
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="draft")
    # "agrees" | "disagrees" | "uncertain" — DB CHECK-enforced (migration
    # 0016). The doctor's own explicit judgment of whether their clinical
    # assessment agrees with the AI prediction shown for this visit, used by
    # model_audit_service.py to surface real-world model accuracy. Nullable:
    # absence means "not assessed", never "disagreed".
    ai_agreement: Mapped[str | None] = mapped_column(String(20), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    appointment: Mapped["Appointment"] = relationship(back_populates="consultation")
    doctor: Mapped["Doctor"] = relationship()
    patient: Mapped["Patient"] = relationship()
