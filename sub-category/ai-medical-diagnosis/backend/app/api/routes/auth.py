from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.api.deps import client_ip, get_current_user
from app.core.rate_limit import login_rate_limiter, register_rate_limiter, renew_rate_limiter
from app.db.database import get_db
from app.models.user import User
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse
from app.schemas.patient import PatientProfile
from app.services import authentication_service

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


@router.post(
    "/register",
    response_model=PatientProfile,
    status_code=201,
    dependencies=[Depends(register_rate_limiter)],
)
def register(payload: RegisterRequest, request: Request, db: Session = Depends(get_db)) -> PatientProfile:
    patient = authentication_service.register_patient(db, payload, client_ip(request))
    return PatientProfile(
        id=patient.id,
        email=patient.user.email,
        full_name=patient.full_name,
        date_of_birth=patient.date_of_birth,
        sex=patient.sex,
        created_at=patient.created_at,
    )


@router.post(
    "/login",
    response_model=TokenResponse,
    dependencies=[Depends(login_rate_limiter)],
)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)) -> TokenResponse:
    access_token, expires_in, role = authentication_service.authenticate(db, payload, client_ip(request))
    return TokenResponse(access_token=access_token, expires_in=expires_in, role=role)


@router.post(
    "/renew",
    response_model=TokenResponse,
    dependencies=[Depends(renew_rate_limiter)],
)
def renew(user: User = Depends(get_current_user)) -> TokenResponse:
    """Silent session renewal (R2-04) — `get_current_user` already rejects
    a missing/expired/stale token with 401 before this body ever runs, so
    reaching here proves the caller holds a currently-valid one."""
    access_token, expires_in, role = authentication_service.renew_token(user)
    return TokenResponse(access_token=access_token, expires_in=expires_in, role=role)


@router.post("/logout", status_code=204)
def logout() -> None:
    """JWT access tokens are stateless: there is nothing to invalidate
    server-side for a single session short of a full revocation list, so
    logout is a client-side token discard. Use
    POST /api/v1/patients/me/sessions/revoke-all to invalidate every issued
    token instead (e.g. "log out everywhere")."""
    return None
