"""Doctor-facing case summary (master prompt §40-41) — composes existing
per-resource response shapes rather than redefining them, and keeps
AI-generated fields structurally separate from doctor-entered ones
(`consultation`), never merged (§41).

`latest_prediction` and `visit` are flattened, single-purpose views built
for this case screen specifically (rather than reusing PredictionResponse/
VisitOut verbatim) — `risk`/`explanation` are still included in full for a
richer case view (§40's confidence/risk/SHAP requirement) even though the
current UI only surfaces the flattened summary.
"""
import uuid
from datetime import datetime

from pydantic import BaseModel

from app.schemas.appointment import AppointmentOut
from app.schemas.consultation import ConsultationOut
from app.schemas.explanation import LocalExplanationResponse
from app.schemas.laboratory import LaboratoryResultOut
from app.schemas.patient import PatientProfile
from app.schemas.risk import RiskAssessmentResponse
from app.schemas.symptom import StructuredSymptomOut, TestRecommendationOut


class VisitCaseInfoOut(BaseModel):
    id: uuid.UUID
    condition_type: str
    status: str
    requires_professional_review: bool
    created_at: datetime


class LatestPredictionOut(BaseModel):
    id: uuid.UUID
    predicted_class: str
    prediction_probability: float
    # Every class's probability, not just the winning one — real
    # transparency for cbc's 9-way Diagnosis; a 2-entry dict for every
    # binary condition. Doctor-facing only.
    class_probabilities: dict[str, float]
    confidence_label: str
    uncertainty_state: str
    model_version: str
    risk_level: str | None
    created_at: datetime


class DoctorCaseSummaryOut(BaseModel):
    appointment: AppointmentOut
    consultation: ConsultationOut | None
    patient: PatientProfile
    visit: VisitCaseInfoOut | None
    symptoms: list[StructuredSymptomOut]
    test_recommendations: list[TestRecommendationOut]
    laboratory_results: list[LaboratoryResultOut]
    latest_prediction: LatestPredictionOut | None
    risk: RiskAssessmentResponse | None
    explanation: LocalExplanationResponse | None
    # How many other visits this patient has on file — a count only; any
    # other visit's raw content stays behind its own ownership-scoped
    # fetch, not folded in here.
    previous_visit_count: int
