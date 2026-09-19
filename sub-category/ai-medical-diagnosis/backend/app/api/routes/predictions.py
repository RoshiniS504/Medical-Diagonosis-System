import uuid

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.api.deps import client_ip, get_current_patient
from app.core.exceptions import AppError
from app.db.database import get_db
from app.models.patient import Patient
from app.models.prediction import Prediction
from app.schemas.prediction import PredictionRequest, PredictionResponse
from app.services import prediction_service, risk_service, visit_service

router = APIRouter(prefix="/api/v1/predictions", tags=["predictions"])


def _to_response(db: Session, prediction: Prediction, visit_requires_professional_review: bool) -> PredictionResponse:
    # Phase 17: prefers the risk assessment's own requires_professional_review
    # (a strict refinement of the visit-level emergency flag — it's always
    # True whenever that flag was, plus more cases §37 flags on its own,
    # e.g. any positive prediction) over the raw visit flag directly.
    # Falls back to the visit flag only if no risk assessment exists yet
    # (shouldn't happen for any prediction created after Phase 17, since
    # generate_risk_assessment runs in the same transaction).
    risk_assessment = risk_service.get_risk_assessment(db, prediction.id)
    requires_professional_review = (
        risk_assessment.requires_professional_review if risk_assessment else visit_requires_professional_review
    )
    return PredictionResponse(
        id=prediction.id,
        visit_id=prediction.visit_id,
        prediction=prediction.predicted_class,
        probability=float(prediction.probability),
        confidence_label=prediction.confidence_label,
        uncertainty_state=prediction.uncertainty_state,
        model_version=prediction.model_version,
        feature_completeness=float(prediction.feature_completeness),
        missing_features=prediction.missing_features,
        requires_professional_review=requires_professional_review,
        created_at=prediction.created_at,
    )


@router.post("", response_model=PredictionResponse, status_code=201)
def create_prediction(
    request: Request,
    payload: PredictionRequest,
    db: Session = Depends(get_db),
    patient: Patient = Depends(get_current_patient),
) -> PredictionResponse:
    visit = visit_service.get_owned_visit(db, patient, payload.visit_id)
    prediction = prediction_service.run_prediction(db, visit, client_ip(request))
    return _to_response(db, prediction, visit.requires_professional_review)


@router.get("/{visit_id}", response_model=PredictionResponse)
def get_prediction(
    visit_id: uuid.UUID,
    db: Session = Depends(get_db),
    patient: Patient = Depends(get_current_patient),
) -> PredictionResponse:
    visit = visit_service.get_owned_visit(db, patient, visit_id)
    prediction = prediction_service.get_latest_prediction(db, visit)
    if prediction is None:
        raise AppError("NO_PREDICTION_YET", "No prediction has been generated for this visit yet.", 404)
    return _to_response(db, prediction, visit.requires_professional_review)
