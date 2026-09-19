"""ML prediction record (master prompt §28, §33). Append-only — a visit can
be predicted more than once as more lab data arrives; the latest row is
authoritative (same pattern as laboratory_results). `confidence_label` and
`uncertainty_state` (Phase 15, `app/services/confidence_service.py`) are
always computed alongside `probability` in `prediction_service.run_prediction`
— never left NULL or backfilled with a placeholder (migration 0008 tightened
both columns to NOT NULL once that became true)."""
import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Numeric, String
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.db.database import Base


class Prediction(Base):
    __tablename__ = "predictions"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    visit_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("visits.id"), nullable=False, index=True)
    # Nullable: train.py degrades gracefully if Postgres isn't reachable at
    # training time, so a model can be in active use (file registry) without
    # a matching model_versions row yet. model_version (string) is always
    # populated regardless, so traceability never depends on the FK existing.
    model_version_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("model_versions.id"), nullable=True)
    model_version: Mapped[str] = mapped_column(String(50), nullable=False)
    predicted_class: Mapped[str] = mapped_column(String(50), nullable=False)
    probability: Mapped[float] = mapped_column(Numeric(5, 4), nullable=False)
    # Every class's probability, not just the winning one — added for cbc
    # (9-way Diagnosis), the one multi-class condition in this system (see
    # app/ml/inference/predict.py). Doctor-facing only, same as SHAP.
    class_probabilities: Mapped[dict[str, float]] = mapped_column(JSONB, nullable=False, default=dict)
    feature_completeness: Mapped[float] = mapped_column(Numeric(4, 3), nullable=False)
    missing_features: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    # Phase 15 — app/services/confidence_service.py. confidence_label is
    # HIGH/MODERATE/LOW/INSUFFICIENT_INFORMATION (§36); uncertainty_state is
    # the same classification in §27's wording (CONFIDENT/MODERATE_CONFIDENCE/
    # UNCERTAIN/INSUFFICIENT_INFORMATION) — kept as separate columns, not one
    # derived from the other in the API layer, so §26's "never conflate raw
    # probability with confidence" separation extends to these two labels too.
    confidence_label: Mapped[str] = mapped_column(String(30), nullable=False)
    uncertainty_state: Mapped[str] = mapped_column(String(30), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    visit: Mapped["Visit"] = relationship()
