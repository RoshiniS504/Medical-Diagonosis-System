import uuid
from datetime import datetime

from pydantic import BaseModel


class PredictionRequest(BaseModel):
    visit_id: uuid.UUID


class PredictionResponse(BaseModel):
    # The prediction row's own id — needed by the frontend to link to
    # GET /api/v1/explanations/{id} (Phase 16), which is keyed by
    # prediction id, not visit_id like this response itself is.
    id: uuid.UUID
    visit_id: uuid.UUID
    # Wording rule (master prompt §33/§91): the frontend must render this as
    # "the model predicts X with an estimated probability of Y%" — never
    # "you definitely have X." Enforced in UI copy, not just here.
    prediction: str
    probability: float
    # Phase 15 (app/services/confidence_service.py) — distinct labels for
    # distinct wording registers (§26/§27), never derived from one another
    # client-side: confidence_label is HIGH/MODERATE/LOW/INSUFFICIENT_INFORMATION,
    # uncertainty_state is the same classification in CONFIDENT/MODERATE_CONFIDENCE/
    # UNCERTAIN/INSUFFICIENT_INFORMATION wording. Neither is medical certainty.
    confidence_label: str
    uncertainty_state: str
    model_version: str
    feature_completeness: float
    missing_features: list[str]
    requires_professional_review: bool
    created_at: datetime
