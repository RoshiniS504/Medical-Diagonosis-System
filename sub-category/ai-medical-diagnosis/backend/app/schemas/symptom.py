import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class SymptomSubmission(BaseModel):
    visit_id: uuid.UUID
    raw_text: str = Field(min_length=1, max_length=2000)
    source: Literal["text", "voice"] = "text"


class StructuredSymptomOut(BaseModel):
    name: str
    duration: str | None
    severity: str | None
    source: str
    recorded_at: datetime


class TestRecommendationOut(BaseModel):
    rule_id: str
    rule_version: str
    test_name: str
    priority: str
    explanation: str
    triggering_symptoms: list[str]
    created_at: datetime
    # Master prompt §17-19: a test may be clinically recommended without the
    # ML model using it (e.g. heart_disease's RULE-H10 "Complete Blood
    # Count" for fever) — never restrict *recommendations* to ML-supported
    # tests, but always surface which are which. Computed by
    # app/services/test_catalog_service.py, not stored on the row itself.
    ai_interpretation_available: bool


class EmergencyWarningOut(BaseModel):
    pattern_id: str
    symptom: str
    message: str


class SymptomSubmissionResponse(BaseModel):
    symptoms: list[StructuredSymptomOut]
    test_recommendations: list[TestRecommendationOut]
    emergency: EmergencyWarningOut | None
    requires_professional_review: bool
