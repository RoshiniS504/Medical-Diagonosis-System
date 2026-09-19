"""POST/GET /api/v1/conversation/{visit_id}/messages (master prompt §40-43,
Phase 18, FR-019). The master prompt's own API table (docs/05-api-design.md)
only lists the POST route; GET is a natural, minimal addition so the
frontend can render an existing transcript on load without resending a
message — the same "pull a minimal read forward" rationale Phase 7 used for
`GET /api/v1/visits/{id}` (docs/05-api-design.md's note on that route).
"""
import uuid

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.api.deps import client_ip, get_current_patient
from app.core.rate_limit import chat_rate_limiter
from app.db.database import get_db
from app.models.chat_message import ChatMessage
from app.models.chat_session import ChatSession
from app.models.patient import Patient
from app.schemas.conversation import ChatMessageOut, ConversationResponse, SendMessageRequest
from app.services import conversation_service, visit_service

router = APIRouter(prefix="/api/v1/conversation", tags=["conversation"])


def _to_response(
    visit_id: uuid.UUID, session: ChatSession | None, messages: list[ChatMessage], emergency_warning: bool
) -> ConversationResponse:
    return ConversationResponse(
        session_id=session.id if session else None,
        visit_id=visit_id,
        messages=[
            ChatMessageOut(
                role=m.role, content=m.content, content_source=m.content_source, created_at=m.created_at
            )
            for m in messages
        ],
        emergency_warning=emergency_warning,
    )


@router.post(
    "/{visit_id}/messages",
    response_model=ConversationResponse,
    status_code=201,
    dependencies=[Depends(chat_rate_limiter)],
)
def send_message(
    visit_id: uuid.UUID,
    payload: SendMessageRequest,
    request: Request,
    db: Session = Depends(get_db),
    patient: Patient = Depends(get_current_patient),
) -> ConversationResponse:
    visit = visit_service.get_owned_visit(db, patient, visit_id)
    result = conversation_service.send_message(db, patient, visit, payload.message, client_ip(request))
    messages = conversation_service.list_messages(db, result.session)
    return _to_response(visit.id, result.session, messages, result.emergency_warning)


@router.get("/{visit_id}/messages", response_model=ConversationResponse)
def get_messages(
    visit_id: uuid.UUID,
    db: Session = Depends(get_db),
    patient: Patient = Depends(get_current_patient),
) -> ConversationResponse:
    visit = visit_service.get_owned_visit(db, patient, visit_id)
    session = conversation_service.get_session_for_visit(db, visit)
    messages = conversation_service.list_messages(db, session) if session else []
    return _to_response(visit.id, session, messages, False)
