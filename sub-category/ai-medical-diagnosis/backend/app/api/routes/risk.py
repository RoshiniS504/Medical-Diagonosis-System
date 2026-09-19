"""GET /api/v1/risk/{prediction_id} (master prompt §37-39, FR-017, Phase
17). Pure read of the risk assessment generated synchronously alongside
the prediction itself (prediction_service.run_prediction) — never
recomputed here, same "GET must not have side effects" discipline as
every other resource route in this project.
"""
import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_patient
from app.core.exceptions import AppError
from app.db.database import get_db
from app.models.patient import Patient
from app.schemas.risk import RiskAssessmentResponse
from app.services import prediction_service, risk_service

router = APIRouter(prefix="/api/v1/risk", tags=["risk"])


@router.get("/{prediction_id}", response_model=RiskAssessmentResponse)
def get_risk_assessment(
    prediction_id: uuid.UUID,
    db: Session = Depends(get_db),
    patient: Patient = Depends(get_current_patient),
) -> RiskAssessmentResponse:
    prediction = prediction_service.get_owned_prediction(db, patient, prediction_id)

    risk_assessment = risk_service.get_risk_assessment(db, prediction.id)
    if risk_assessment is None:
        # Practically unreachable — see docs/19-risk-register.md — since
        # run_prediction generates this row in the same transaction as the
        # Prediction itself.
        raise AppError("NO_RISK_ASSESSMENT_YET", "No risk assessment has been generated for this prediction yet.", 404)

    return RiskAssessmentResponse(
        prediction_id=prediction.id,
        risk_level=risk_assessment.risk_level,
        requires_professional_review=risk_assessment.requires_professional_review,
        reason=risk_assessment.reason,
        created_at=risk_assessment.created_at,
    )
