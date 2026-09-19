"""SHAP explanation endpoints (master prompt §34-35, FR-015/FR-016, Phase
16). `/global` is registered before `/{prediction_id}` deliberately — if
the path-parameter route were registered first, a request to
`/api/v1/explanations/global` would be routed there and fail UUID parsing
instead of matching the literal `/global` path.
"""
import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_patient
from app.core.exceptions import AppError
from app.db.database import get_db
from app.models.patient import Patient
from app.schemas.explanation import GlobalExplanationResponse, LocalExplanationResponse
from app.schemas.visit import ConditionType
from app.services import prediction_service, shap_service

router = APIRouter(prefix="/api/v1/explanations", tags=["explanations"])


@router.get("/global", response_model=GlobalExplanationResponse)
def get_global_explanation(
    condition_type: ConditionType,
    _patient: Patient = Depends(get_current_patient),
) -> GlobalExplanationResponse:
    """Not ownership-scoped — a model-level artifact, not one patient's
    data (docs/10-xai-methodology.md) — but still requires authentication
    like every other route except /health and /auth/*."""
    explanation = shap_service.get_global_explanation(condition_type)
    return GlobalExplanationResponse(condition_type=condition_type, **explanation)


@router.get("/{prediction_id}", response_model=LocalExplanationResponse)
def get_local_explanation(
    prediction_id: uuid.UUID,
    db: Session = Depends(get_db),
    patient: Patient = Depends(get_current_patient),
) -> LocalExplanationResponse:
    prediction = prediction_service.get_owned_prediction(db, patient, prediction_id)

    explanation = shap_service.get_local_explanation(db, prediction.id)
    if explanation is None:
        # Practically unreachable — see docs/19-risk-register.md — since
        # run_prediction generates this row in the same transaction as the
        # Prediction itself.
        raise AppError("NO_EXPLANATION_YET", "No explanation has been generated for this prediction yet.", 404)

    return LocalExplanationResponse(
        prediction_id=prediction.id,
        created_at=explanation.created_at,
        **explanation.shap_values,
    )
