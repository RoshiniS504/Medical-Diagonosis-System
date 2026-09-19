import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel

# All four are lab-based (POST /api/v1/laboratory) — no voice/acoustic
# condition in this system. `cbc` is the one multi-class condition (9-way
# Diagnosis) — see app/ml/inference/predict.py.
ConditionType = Literal["diabetes", "liver", "thyroid", "cbc"]


class VisitCreate(BaseModel):
    condition_type: ConditionType = "diabetes"


class VisitOut(BaseModel):
    id: uuid.UUID
    patient_id: uuid.UUID
    condition_type: str
    status: str
    model_version: str | None
    requires_professional_review: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# --- Phase 19: visit history (§45) and comparison (§46) ---


class LatestPredictionSummary(BaseModel):
    """The visit's latest Prediction (+ its RiskAssessment, if generated) —
    'latest' because predictions are append-only (§28); this is never a
    separate computation, only a summary of what Phase 14/17 already
    produced."""

    predicted_class: str
    probability: float
    confidence_label: str
    risk_level: str | None


class VisitListItem(BaseModel):
    id: uuid.UUID
    condition_type: str
    status: str
    created_at: datetime
    requires_professional_review: bool
    latest_prediction: LatestPredictionSummary | None


class VisitListResponse(BaseModel):
    items: list[VisitListItem]
    total: int
    page: int
    page_size: int
    total_pages: int


class VisitCompareSide(BaseModel):
    id: uuid.UUID
    condition_type: str
    created_at: datetime
    # Sorted symptom names present on this visit — never the raw duration/
    # severity detail, which stays visible on the visit's own /symptoms page;
    # comparison is a summary view, not a second copy of the full record.
    symptoms: list[str]
    # Latest value per distinct test name (a corrected resubmission's most
    # recent row wins, same "latest is authoritative" rule
    # laboratory_service.recommended_tests_all_valid already applies).
    lab_results: dict[str, str | None]
    predicted_class: str | None
    probability: float | None
    confidence_label: str | None
    risk_level: str | None


class SymptomDiff(BaseModel):
    only_in_earlier: list[str]
    only_in_later: list[str]
    in_both: list[str]


class LabValueDiff(BaseModel):
    test_name: str
    value_earlier: str | None
    value_later: str | None


class VisitComparisonResponse(BaseModel):
    """§46: 'do not automatically claim improvement' — every field here is a
    plain fact about what changed (or a raw value pair), never an
    interpretation of whether that change is better or worse. `earlier`/
    `later` are assigned by `created_at`, not by which query-string
    position (`a`/`b`) the caller passed each id in."""

    earlier: VisitCompareSide
    later: VisitCompareSide
    symptom_differences: SymptomDiff
    lab_differences: list[LabValueDiff]
    prediction_changed: bool
    confidence_changed: bool
    risk_changed: bool
