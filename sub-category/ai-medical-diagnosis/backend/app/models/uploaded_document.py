"""A test-report file the patient uploaded that the system cannot interpret
(master prompt §8: "store the document securely and ask the patient to
enter the relevant values manually" — there is no OCR/document-extraction
capability, and none is ever claimed). Storage mirrors voice_samples.py's
on-disk pattern: the file itself lives under app/media/documents/,
git-ignored, never in the database — only this metadata row is."""
import uuid
from datetime import datetime

from sqlalchemy import BigInteger, DateTime, ForeignKey, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.db.database import Base


class UploadedDocument(Base):
    __tablename__ = "uploaded_documents"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    visit_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("visits.id"), nullable=False, index=True)
    storage_path: Mapped[str] = mapped_column(String(500), nullable=False)
    original_filename: Mapped[str | None] = mapped_column(String(255), nullable=True)
    content_type: Mapped[str | None] = mapped_column(String(100), nullable=True)
    size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    # "stored" (accepted, never interpreted) | "unsupported_format" — never
    # "processed"/"parsed": this system never claims OCR/document
    # extraction it doesn't have (§8).
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="stored")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    visit: Mapped["Visit"] = relationship()
