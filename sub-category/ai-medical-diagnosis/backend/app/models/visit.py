"""Visit: the transactional aggregate root every other clinical record
attaches to (master prompt §44, docs/04-database-design.md "Transaction
boundary"). Creation, ownership-scoped fetch, history list/filter/sort/
pagination, and comparison are all real (Phase 7 + Phase 19, §44-46) — this
is the minimal column set every intervening phase (symptoms, labs,
prediction, risk, conversation, reports) attaches to."""
import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.db.database import Base


class Visit(Base):
    __tablename__ = "visits"
    __table_args__ = (Index("ix_visits_patient_id_created_at", "patient_id", "created_at"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    patient_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("patients.id"), nullable=False)
    # "heart_disease" | "diabetes" | "parkinsons" — determines which
    # symptom vocabulary, rule set, lab config, and trained model apply.
    # All three are fully wired up (multi-disease expansion Sub-phases A/B/C).
    condition_type: Mapped[str] = mapped_column(String(30), nullable=False, default="heart_disease")
    # "draft" | "data_collection" | "ready_for_prediction" | "predicted" |
    # "cancelled" — see app/services/visit_state.py for the full state
    # machine and every transition's guard. The literal default here has to
    # match visit_state.DRAFT exactly (can't import it directly — that
    # module imports this one, and this project's dependency direction is
    # always models -> services, never the reverse); a migration also
    # enforces this exact five-value set at the database level (0012).
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="draft")
    model_version: Mapped[str | None] = mapped_column(String(50), nullable=True)
    requires_professional_review: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    patient: Mapped["Patient"] = relationship()
    visit_symptoms: Mapped[list["VisitSymptom"]] = relationship(
        back_populates="visit", cascade="all, delete-orphan"
    )
    test_recommendations: Mapped[list["TestRecommendation"]] = relationship(
        back_populates="visit", cascade="all, delete-orphan"
    )
