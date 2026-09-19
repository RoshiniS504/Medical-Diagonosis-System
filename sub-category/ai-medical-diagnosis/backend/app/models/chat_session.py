"""Chat session: one conversational thread attached to a visit (master
prompt §40-43, Phase 18, docs/04-database-design.md ER diagram). The ER
design allows a visit to have many sessions (VISITS ||--o{ CHAT_SESSIONS),
but in practice `conversation_service.get_or_create_session` always reuses
the visit's most recent session rather than the frontend having to track a
session id itself — a fresh session is only ever created the first time a
patient sends a message for a given visit, mirroring how `visit_service`
already treats Visit as the one aggregate root everything else attaches to.
"""
import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.db.database import Base


class ChatSession(Base):
    __tablename__ = "chat_sessions"
    __table_args__ = (Index("ix_chat_sessions_visit_id_created_at", "visit_id", "created_at"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    visit_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("visits.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    visit: Mapped["Visit"] = relationship()
    messages: Mapped[list["ChatMessage"]] = relationship(
        back_populates="chat_session", cascade="all, delete-orphan", order_by="ChatMessage.created_at"
    )
