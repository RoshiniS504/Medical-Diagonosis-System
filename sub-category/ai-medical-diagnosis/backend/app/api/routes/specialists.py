from fastapi import APIRouter, Depends, Query

from app.api.deps import get_current_patient
from app.models.patient import Patient
from app.schemas.specialist import SuggestedSpecialtyOut
from app.schemas.visit import ConditionType
from app.services import specialist_service

router = APIRouter(prefix="/api/v1/specialists", tags=["specialists"])


@router.get("/suggested", response_model=SuggestedSpecialtyOut)
def get_suggested_specialty(
    condition_type: ConditionType = Query(...),
    patient: Patient = Depends(get_current_patient),
) -> SuggestedSpecialtyOut:
    """Master prompt §32: a suggested specialty for a visit's condition,
    never a definitive referral. Not visit-scoped — purely a config lookup
    on `condition_type`, so the frontend can call it as soon as a
    condition/risk pathway is known, before or after any escalation
    decision."""
    result = specialist_service.suggest_specialty(condition_type)
    return SuggestedSpecialtyOut(**result)
