"""Patient profile management and account security (FR-004, FR-026,
master prompt §55)."""
import uuid
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.core.security import hash_password, verify_password
from app.models.patient import Patient
from app.models.user import User
from app.schemas.auth import ChangePasswordRequest
from app.schemas.patient import PatientProfileUpdate
from app.services import audit_service


def update_profile(db: Session, patient: Patient, payload: PatientProfileUpdate) -> Patient:
    if payload.full_name is not None:
        patient.full_name = payload.full_name
    if payload.date_of_birth is not None:
        patient.date_of_birth = payload.date_of_birth
    if payload.sex is not None:
        patient.sex = payload.sex

    try:
        db.commit()
    except Exception:
        db.rollback()
        raise
    db.refresh(patient)
    return patient


def change_password(db: Session, user: User, payload: ChangePasswordRequest, ip_address: str | None) -> None:
    if not verify_password(payload.current_password, user.password_hash):
        raise AppError("INVALID_CREDENTIALS", "Current password is incorrect.", 401)

    try:
        user.password_hash = hash_password(payload.new_password)
        user.token_version += 1  # invalidates every previously issued token
        audit_service.log_action(db, user_id=user.id, action="password_changed", ip_address=ip_address)
        db.commit()
    except Exception:
        db.rollback()
        raise


def logout_all_sessions(db: Session, user: User, ip_address: str | None) -> None:
    try:
        user.token_version += 1
        audit_service.log_action(db, user_id=user.id, action="logout_all_sessions", ip_address=ip_address)
        db.commit()
    except Exception:
        db.rollback()
        raise


def request_account_deletion(db: Session, patient: Patient, user_id: uuid.UUID, ip_address: str | None) -> None:
    try:
        patient.deleted_at = datetime.now(timezone.utc)
        audit_service.log_action(
            db,
            user_id=user_id,
            action="account_deletion_requested",
            resource_type="patient",
            resource_id=patient.id,
            ip_address=ip_address,
        )
        db.commit()
    except Exception:
        db.rollback()
        raise
