"""Risk assessment record (master prompt §37-39, Phase 17,
docs/11-confidence-risk.md). Exactly one row per prediction (`prediction_id`
is unique, not append-only like predictions/laboratory_results — a
prediction's risk assessment is generated once, alongside it, in the same
transaction; a *new* prediction from more data arriving gets its own new
risk assessment row, same as it gets its own new confidence label).
"""
import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.db.database import Base


class RiskAssessment(Base):
    __tablename__ = "risk_assessments"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    prediction_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("predictions.id"), nullable=False, unique=True, index=True
    )
    # LOW / MODERATE / HIGH / UNCERTAIN (§37) — see app/services/risk_service.py.
    risk_level: Mapped[str] = mapped_column(String(20), nullable=False)
    requires_professional_review: Mapped[bool] = mapped_column(Boolean, nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    prediction: Mapped["Prediction"] = relationship()
