"""PDF report record (master prompt §47, Phase 20). Append-only, same
pattern as predictions/laboratory_results/voice_samples — a visit can be
re-reported as more data arrives (e.g. a regenerated prediction) rather
than overwriting a prior report; the latest row is authoritative. The PDF
itself is stored on disk (git-ignored, backend/app/media/reports/), never
in the database — same "large binary lives on disk, only its path and
metadata live in Postgres" pattern voice_service.py already established
for audio files."""
import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.db.database import Base


class Report(Base):
    __tablename__ = "reports"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    visit_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("visits.id"), nullable=False, index=True)
    # Relative to MEDIA_ROOT (backend/app/), same convention voice_service.py
    # uses for VoiceSample.audio_path — never an absolute host path.
    storage_path: Mapped[str] = mapped_column(String(500), nullable=False)
    # The prediction this report was generated against — lets a later,
    # regenerated prediction be distinguished from the one an existing PDF
    # actually describes, without needing to re-parse the PDF to find out.
    prediction_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("predictions.id"), nullable=False)
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    visit: Mapped["Visit"] = relationship()
