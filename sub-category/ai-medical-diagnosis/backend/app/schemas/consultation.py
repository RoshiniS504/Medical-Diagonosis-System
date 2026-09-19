"""Doctor consultation schemas (master prompt §41-43). Every field here is
professional, doctor-entered content — never rendered merged with an
AI-Assisted Prediction/SHAP/risk response (§41)."""
import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class ConsultationOut(BaseModel):
    id: uuid.UUID
    appointment_id: uuid.UUID
    clinical_notes: str | None
    assessment: str | None
    follow_up_recommendation: str | None
    # "draft" | "completed"
    status: str
    # "agrees" | "disagrees" | "uncertain" | None (not yet assessed) — the
    # doctor's own judgment against the AI prediction shown for this visit.
    ai_agreement: str | None
    created_at: datetime
    updated_at: datetime


class ConsultationUpdateRequest(BaseModel):
    clinical_notes: str | None = Field(default=None, max_length=8000)
    assessment: str | None = Field(default=None, max_length=8000)
    follow_up_recommendation: str | None = Field(default=None, max_length=8000)
    status: str | None = None
    ai_agreement: str | None = None


class TestRequestCreate(BaseModel):
    test_name: str = Field(min_length=1, max_length=100)
    # Optional — a doctor may order a test without typing a reason; stored
    # as a sensible fallback string rather than left blank, so the
    # existing TestRecommendation.explanation (never-empty per its schema)
    # still reads clearly wherever it's displayed (§43, §61 reuse).
    reason: str | None = Field(default=None, max_length=1000)


class TestRequestOut(BaseModel):
    test_name: str
    priority: str
    explanation: str
    # Always AI-interpretation-flagged the same way as any other
    # recommendation (master prompt §43: the AI model does not control the
    # doctor's test selection, but the platform still discloses whether
    # AI interpretation exists for it).
    ai_interpretation_available: bool
    created_at: datetime
