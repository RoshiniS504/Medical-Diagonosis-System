"""Schemas for POST/GET /api/v1/conversation/{visit_id}/messages (master
prompt §40-43, Phase 18, FR-019)."""
import uuid
from datetime import datetime

from pydantic import BaseModel, field_validator

from app.core.config import settings


class SendMessageRequest(BaseModel):
    message: str

    @field_validator("message")
    @classmethod
    def _not_blank_and_within_length(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("message must not be blank.")
        if len(stripped) > settings.conversation_message_max_length:
            raise ValueError(
                f"message must be at most {settings.conversation_message_max_length} characters."
            )
        return stripped


class ChatMessageOut(BaseModel):
    role: str
    content: str
    # "llm" | "safety_template" | null (role="user") — see
    # app/models/chat_message.py. Exposed so the frontend can, if it
    # chooses, distinguish a real model reply from the deterministic
    # emergency-warning template the same way the rest of this project
    # surfaces traceability (rule ids, model versions) rather than hiding it.
    content_source: str | None
    created_at: datetime


class ConversationResponse(BaseModel):
    # None only when no message has ever been sent for this visit yet
    # (GET before the first POST) — see conversation_service.get_or_create_session.
    session_id: uuid.UUID | None
    visit_id: uuid.UUID
    messages: list[ChatMessageOut]
    # True when this reply was the deterministic emergency-safety template
    # (the message just sent matched a configured emergency pattern) rather
    # than a real LLM call — the frontend uses this to render the same
    # emergency banner style as /symptoms and /risk (§39).
    emergency_warning: bool
