"""One turn of a conversation (master prompt §40-43, Phase 18). `role` is
`"user"` (the patient's own text, always treated as untrusted data — never
instructions, see app/services/conversation_service.py) or `"assistant"`
(the model's or a deterministic safety template's reply — see
`content_source` below). Append-only, same pattern as every other
per-visit clinical record (laboratory_results, predictions): a message is
never edited or deleted after being written, so the transcript stays a
faithful record of what was actually said.
"""
import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.db.database import Base


class ChatMessage(Base):
    __tablename__ = "chat_messages"
    __table_args__ = (Index("ix_chat_messages_chat_session_id_created_at", "chat_session_id", "created_at"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    chat_session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("chat_sessions.id"), nullable=False
    )
    role: Mapped[str] = mapped_column(String(20), nullable=False)  # "user" | "assistant"
    content: Mapped[str] = mapped_column(Text, nullable=False)
    # "llm" (a real Claude API reply) | "safety_template" (the deterministic
    # emergency-warning reply, never model-generated — see
    # conversation_service.EMERGENCY_REPLY_TEMPLATE) | null for role="user".
    # Kept distinct so it's always auditable which assistant replies came
    # from the LLM versus a hardcoded safety path (§39, §91).
    content_source: Mapped[str | None] = mapped_column(String(20), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    chat_session: Mapped["ChatSession"] = relationship(back_populates="messages")
