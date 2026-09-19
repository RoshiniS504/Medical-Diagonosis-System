from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.api.deps import get_current_patient, get_current_user
from app.core.rate_limit import password_rate_limiter
from app.db.database import get_db
from app.models.patient import Patient
from app.models.user import User
from app.schemas.auth import ChangePasswordRequest
from app.schemas.patient import PatientProfile, PatientProfileUpdate
from app.services import patient_service

router = APIRouter(prefix="/api/v1/patients", tags=["patients"])


def _client_ip(request: Request) -> str | None:
    return request.client.host if request.client else None


@router.get("/me", response_model=PatientProfile)
def get_my_profile(patient: Patient = Depends(get_current_patient)) -> PatientProfile:
    return PatientProfile(
        id=patient.id,
        email=patient.user.email,
        full_name=patient.full_name,
        date_of_birth=patient.date_of_birth,
        sex=patient.sex,
        created_at=patient.created_at,
    )


@router.patch("/me", response_model=PatientProfile)
def update_my_profile(
    payload: PatientProfileUpdate,
    db: Session = Depends(get_db),
    patient: Patient = Depends(get_current_patient),
) -> PatientProfile:
    updated = patient_service.update_profile(db, patient, payload)
    return PatientProfile(
        id=updated.id,
        email=updated.user.email,
        full_name=updated.full_name,
        date_of_birth=updated.date_of_birth,
        sex=updated.sex,
        created_at=updated.created_at,
    )


@router.post(
    "/me/change-password",
    status_code=204,
    dependencies=[Depends(password_rate_limiter)],
)
def change_password(
    payload: ChangePasswordRequest,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> None:
    patient_service.change_password(db, user, payload, _client_ip(request))
    return None


@router.post("/me/sessions/revoke-all", status_code=204)
def revoke_all_sessions(
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> None:
    patient_service.logout_all_sessions(db, user, _client_ip(request))
    return None


@router.post("/me/deletion-request", status_code=204)
def request_deletion(
    request: Request,
    db: Session = Depends(get_db),
    patient: Patient = Depends(get_current_patient),
    user: User = Depends(get_current_user),
) -> None:
    patient_service.request_account_deletion(db, patient, user.id, _client_ip(request))
    return None
