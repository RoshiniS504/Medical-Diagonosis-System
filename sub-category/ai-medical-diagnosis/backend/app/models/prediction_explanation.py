"""SHAP explanation record (master prompt §34-35, Phase 16,
docs/10-xai-methodology.md). One table, two roles distinguished by
`explanation_type`:

- `'local'` — explains one specific prediction. `prediction_id` set,
  `model_version_id` NULL. Computed synchronously inside
  `prediction_service.run_prediction` (NFR-014 groups prediction +
  confidence + SHAP into one transactional write) and never recomputed —
  `GET /api/v1/explanations/{prediction_id}` is a pure read of this row.
- `'global'` — model-level, computed once per trained model version at
  training time (`train_<condition>.py`), independent of any single
  patient. `model_version_id` set, `prediction_id` NULL. This row is a
  traceability mirror only (same best-effort "still fine if Postgres
  wasn't reachable at training time" pattern as `model_versions` itself)
  — the file artifact `shap_global.json` in that version's registry
  directory is the actual source of truth `GET /api/v1/explanations/global`
  reads from, mirroring how `model.pkl` is read directly rather than
  through this table.

A DB `CHECK` constraint enforces the local/global ↔ FK pairing at the
database level, not just in application code — a global explanation is
never mistakenly tied to one patient's prediction, and vice versa.
"""
import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.db.database import Base


class PredictionExplanation(Base):
    __tablename__ = "prediction_explanations"
    __table_args__ = (
        CheckConstraint(
            "(explanation_type = 'local' AND prediction_id IS NOT NULL AND model_version_id IS NULL) OR "
            "(explanation_type = 'global' AND model_version_id IS NOT NULL AND prediction_id IS NULL)",
            name="ck_prediction_explanations_type_matches_reference",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    prediction_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("predictions.id"), nullable=True, index=True
    )
    model_version_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("model_versions.id"), nullable=True, index=True
    )
    explanation_type: Mapped[str] = mapped_column(String(20), nullable=False)
    # 'local': {"base_value", "shap_values", "top_positive_contributors",
    # "top_negative_contributors"}. 'global': {"feature_importance_ranking"}.
    # See app/ml/explainability/shap_explainer.py.
    shap_values: Mapped[dict] = mapped_column(JSONB, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    prediction: Mapped["Prediction | None"] = relationship()
    model_version: Mapped["ModelVersion | None"] = relationship()
