"""Voice-acoustic recording for condition_type=parkinsons (multi-disease
expansion Sub-phase C). Append-only, same pattern as laboratory_results —
a re-recording adds a new row rather than overwriting the old one. The
audio file itself is stored on disk (`audio_path`, git-ignored,
backend/app/media/) — never in the database and never committed; only the
extracted numeric features are persisted here."""
import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.db.database import Base


class VoiceSample(Base):
    __tablename__ = "voice_samples"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    visit_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("visits.id"), nullable=False, index=True)
    audio_path: Mapped[str] = mapped_column(String(500), nullable=False)
    original_filename: Mapped[str | None] = mapped_column(String(255), nullable=True)
    # One entry per model feature name; value is null for any feature not
    # extracted (either extraction failed for that specific measure, or —
    # for RPDE/spread1/spread2/PPE — extraction was never attempted at all,
    # see app/ml/inference/voice_feature_extraction.py).
    extracted_features: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    missing_features: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    # "valid": the audio was processable (real signal, adequate duration).
    # "invalid": conversion/loading failed, or the recording was too short
    # to analyze — never silently treated as a usable sample.
    validation_status: Mapped[str] = mapped_column(String(20), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    visit: Mapped["Visit"] = relationship()
