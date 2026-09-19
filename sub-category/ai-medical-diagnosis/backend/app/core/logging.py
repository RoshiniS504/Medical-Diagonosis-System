"""Application-wide logging configuration.

Deliberately does not log medical content (symptoms, lab values, chat
messages, SHAP payloads) — see docs/12-security.md "Audit logging". Only
structural events (request path, status code, timing, request_id) are logged
here; audit-specific security events are recorded to the `audit_logs` table
by the relevant service, not through this logger.
"""
import logging

from app.core.config import settings


def configure_logging() -> None:
    logging.basicConfig(
        level=settings.log_level.upper(),
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )


logger = logging.getLogger("medical_diagnosis")
