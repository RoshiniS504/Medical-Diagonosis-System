"""Structured laboratory result entry (master prompt §17). `value` is text,
not numeric: real diagnostic results include categorical readings (e.g. an
ECG reading), and numeric parsing/encoding into the ML feature space happens
during preprocessing (Phase 11), not at storage time. Append-only — a
corrected resubmission adds a new row rather than overwriting the prior one,
preserving provenance of what was actually entered and when."""
import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.db.database import Base


class LaboratoryResult(Base):
    __tablename__ = "laboratory_results"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    visit_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("visits.id"), nullable=False, index=True)
    test_name: Mapped[str] = mapped_column(String(100), nullable=False)
    value: Mapped[str | None] = mapped_column(String(100), nullable=True)
    unit: Mapped[str | None] = mapped_column(String(50), nullable=True)
    reference_range: Mapped[str | None] = mapped_column(String(100), nullable=True)
    validation_status: Mapped[str] = mapped_column(String(20), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    visit: Mapped["Visit"] = relationship()
