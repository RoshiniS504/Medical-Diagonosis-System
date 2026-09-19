"""Registration and login (master prompt §10-12, FR-001/FR-002).

Registration writes users + patients + consent_records as one transaction
(rollback on any failure — docs/04-database-design.md "Transaction
boundary", the same pattern the Visit aggregate will use from Phase 19).
"""
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.config import CURRENT_CONSENT_NOTICE_VERSION
from app.core.exceptions import AppError
from app.core.security import create_access_token, hash_password, verify_password
from app.models.consent import ConsentRecord
from app.models.patient import Patient
from app.models.user import User
from app.schemas.auth import LoginRequest, RegisterRequest
from app.services import audit_service


def register_patient(db: Session, payload: RegisterRequest, ip_address: str | None) -> Patient:
    if payload.consent.notice_version != CURRENT_CONSENT_NOTICE_VERSION:
        raise AppError(
            "CONSENT_VERSION_MISMATCH",
            f"Please re-acknowledge the current privacy notice (v{CURRENT_CONSENT_NOTICE_VERSION}).",
            409,
        )

    existing = db.query(User).filter(User.email == payload.email).first()
    if existing is not None:
        raise AppError("EMAIL_ALREADY_REGISTERED", "An account with this email already exists.", 409)

    try:
        user = User(email=payload.email, password_hash=hash_password(payload.password))
        db.add(user)
        db.flush()  # populate user.id before it's used as a foreign key below

        patient = Patient(user_id=user.id, full_name=payload.full_name)
        db.add(patient)
        db.flush()

        db.add(
            ConsentRecord(
                patient_id=patient.id,
                notice_version=payload.consent.notice_version,
                acknowledged=payload.consent.acknowledged,
            )
        )

        audit_service.log_action(
            db, user_id=user.id, action="register", resource_type="user", resource_id=user.id, ip_address=ip_address
        )
        db.commit()
    except Exception:
        db.rollback()
        raise

    db.refresh(patient)
    return patient


def authenticate(db: Session, payload: LoginRequest, ip_address: str | None) -> tuple[str, int, str]:
    """Returns (access_token, expires_in, role). One shared login endpoint
    for both patients and doctors (master prompt §38's "separate secure
    authentication experience" is a frontend routing/URL decision —
    `/doctor/login` vs `/login` — not a reason to fork JWT issuance or
    rate-limiting; see docs/05-api-design.md). The JWT payload itself never
    carries a role claim (app/core/security.py) — every protected route
    re-derives it from `users.role` in the database on each request."""
    user = db.query(User).filter(User.email == payload.email).first()

    if user is None or not verify_password(payload.password, user.password_hash):
        if user is not None:
            try:
                audit_service.log_action(db, user_id=user.id, action="login_failed", ip_address=ip_address)
                db.commit()
            except Exception:
                db.rollback()
                raise
        raise AppError("INVALID_CREDENTIALS", "Invalid email or password.", 401)

    try:
        user.last_login_at = datetime.now(timezone.utc)
        action = "doctor_login" if user.role == "doctor" else "login"
        audit_service.log_action(db, user_id=user.id, action=action, ip_address=ip_address)
        db.commit()
    except Exception:
        db.rollback()
        raise

    access_token, expires_in = create_access_token(str(user.id), user.token_version)
    return access_token, expires_in, user.role


def renew_token(user: User) -> tuple[str, int, str]:
    """Silent session renewal (R2-04, §45's "session security UX": warn
    before expiry, never suddenly log out without explanation). The caller
    already proved they hold a currently-valid, not-yet-expired token —
    enforced by `get_current_user`, the same dependency every other
    protected route uses — before this is ever reached; it just re-signs a
    fresh token for the same identity and `token_version`, extending the
    session without asking for the password again. No database write, so
    unlike `authenticate` this isn't audited (§53's list is login itself,
    not routine continuation of an already-authenticated session).

    **Documented security tradeoff, not an oversight**: this has no cap on
    how many times a single continuously-active session can renew itself,
    so `JWT_EXPIRATION_MINUTES` no longer bounds the *total* lifetime a
    leaked, actively-renewed token stays valid — only how long it survives
    once renewal stops. See `docs/19-risk-register.md`.
    """
    access_token, expires_in = create_access_token(str(user.id), user.token_version)
    return access_token, expires_in, user.role
