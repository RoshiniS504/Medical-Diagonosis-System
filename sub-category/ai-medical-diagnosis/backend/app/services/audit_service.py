"""Audit-log writer used by every other service (master prompt §53).

Records that a security-sensitive action happened — never the medical
content involved. Callers add the entry to the session and commit it as
part of their own transaction (see docs/04-database-design.md "Transaction
boundary"); this module never commits on its own.
"""
import uuid

from sqlalchemy.orm import Session

from app.models.audit_log import AuditLog


def log_action(
    db: Session,
    *,
    user_id: uuid.UUID | None,
    action: str,
    resource_type: str | None = None,
    resource_id: uuid.UUID | None = None,
    ip_address: str | None = None,
) -> None:
    db.add(
        AuditLog(
            user_id=user_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            ip_address=ip_address,
        )
    )
