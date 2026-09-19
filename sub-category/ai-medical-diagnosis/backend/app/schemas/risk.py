"""Schema for GET /api/v1/risk/{prediction_id} (master prompt §37-39,
Phase 17). `risk_level`/`requires_professional_review` mirror what's
already folded into PredictionResponse.requires_professional_review since
Phase 17 (`app/api/routes/predictions.py::_to_response`) — this endpoint
is where the *reason* and the raw `risk_level` category become visible,
matching how `/explanations/{id}` is a separate fetch from `/predictions`.
"""
import uuid
from datetime import datetime

from pydantic import BaseModel


class RiskAssessmentResponse(BaseModel):
    prediction_id: uuid.UUID
    risk_level: str
    requires_professional_review: bool
    reason: str
    created_at: datetime
