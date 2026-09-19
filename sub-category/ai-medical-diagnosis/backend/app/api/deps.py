"""Shared FastAPI dependencies: current-user/current-patient resolution.

Authorization is enforced here, once, and reused by every protected route —
no route resolves "whose data is this" on its own (master prompt §11,
docs/12-security.md). A missing/invalid/expired/stale (post-password-change
or post-logout-all-sessions) token always yields 401, never a silent pass.
"""
import uuid
from typing import Annotated

from fastapi import Depends, Header, Request
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.core.security import decode_access_token
from app.db.database import get_db
from app.models.doctor import Doctor
from app.models.patient import Patient
from app.models.user import User


def client_ip(request: Request) -> str | None:
    """Shared across every route that writes an audit-log entry (§53) —
    previously duplicated locally in routes/auth.py only; centralized here
    once prediction/visit/conversation routes needed the same two lines."""
    return request.client.host if request.client else None


def get_current_user(
    authorization: Annotated[str | None, Header()] = None,
    db: Session = Depends(get_db),
) -> User:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise AppError("NOT_AUTHENTICATED", "Missing or invalid authorization header.", 401)

    token = authorization.split(" ", 1)[1]
    payload = decode_access_token(token)
    if payload is None:
        raise AppError("INVALID_TOKEN", "Token is invalid or expired.", 401)

    try:
        user_id = uuid.UUID(str(payload.get("sub")))
    except (TypeError, ValueError):
        raise AppError("INVALID_TOKEN", "Token is invalid or expired.", 401)

    user = db.get(User, user_id)
    if user is None or user.token_version != payload.get("tv"):
        # token_version mismatch = token issued before a password change or
        # "log out all sessions" — treat exactly like an expired token.
        raise AppError("INVALID_TOKEN", "Token is invalid or expired.", 401)

    return user


def get_current_patient(
    user: Annotated[User, Depends(get_current_user)],
    db: Session = Depends(get_db),
) -> Patient:
    patient = (
        db.query(Patient)
        .filter(Patient.user_id == user.id, Patient.deleted_at.is_(None))
        .first()
    )
    if patient is None:
        raise AppError("PATIENT_NOT_FOUND", "Patient profile not found.", 404)
    return patient


def get_current_doctor(
    user: Annotated[User, Depends(get_current_user)],
    db: Session = Depends(get_db),
) -> Doctor:
    """Doctor-side mirror of get_current_patient (master prompt §38-39).
    `user.role` is checked here, freshly, on every request — never trusted
    from the JWT payload (it carries no role claim at all, see
    app/core/security.py) — so a role change or deactivation takes effect
    immediately without needing token rotation. A patient's token hitting a
    doctor-only route 404s identically to a missing doctor profile, never
    confirming which case it was (same "404, not 403" discipline as
    get_owned_visit — docs/12-security.md)."""
    if user.role != "doctor":
        raise AppError("DOCTOR_NOT_FOUND", "Doctor profile not found.", 404)
    doctor = (
        db.query(Doctor)
        .filter(Doctor.user_id == user.id, Doctor.deleted_at.is_(None), Doctor.is_active.is_(True))
        .first()
    )
    if doctor is None:
        raise AppError("DOCTOR_NOT_FOUND", "Doctor profile not found.", 404)
    return doctor
