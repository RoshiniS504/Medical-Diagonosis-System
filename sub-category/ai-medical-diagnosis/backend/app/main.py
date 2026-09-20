"""FastAPI application entrypoint.

Mounts every route module under app/api/routes/ as it's implemented
phase-by-phase (see PROGRESS.md). Phase 5-6 added auth + patient profile;
Phase 7-8 added visits (minimal), symptoms, and rule-based test
recommendations; Phase 9 added laboratory result entry + validation;
Phase 14 added the ML prediction endpoint. Multi-disease expansion
Sub-phase C adds voice-sample upload (condition_type=parkinsons). Phase 16
adds SHAP local/global explanations. Phase 17 adds the risk engine. Phase 18
adds the Claude-API-backed conversational assistant. Phase 20 adds
ReportLab PDF report generation.
"""
from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.routes import (
    appointments,
    auth,
    conversation,
    doctor_portal,
    doctors,
    explanations,
    laboratory,
    patients,
    predictions,
    reports,
    risk,
    simulation,
    specialists,
    symptoms,
    tests,
    visits,
    voice_samples,
    multi_agent,
)
from app.core.config import settings
from app.core.exceptions import (
    AppError,
    app_error_handler,
    http_exception_handler,
    unhandled_exception_handler,
    validation_exception_handler,
)
from app.core.logging import configure_logging
from app.core.middleware import SecureHeadersMiddleware
from app.db.database import engine

configure_logging()

app = FastAPI(
    title="AI Medical Diagnosis Decision-Support System",
    version="0.1.0",
    description=(
        "Decision-support/academic demonstration system. Not an autonomous "
        "doctor or a substitute for professional medical care."
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1)(:[0-9]+)?$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(SecureHeadersMiddleware)

app.add_exception_handler(AppError, app_error_handler)
app.add_exception_handler(StarletteHTTPException, http_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(Exception, unhandled_exception_handler)

app.include_router(auth.router)
app.include_router(patients.router)
app.include_router(visits.router)
app.include_router(symptoms.router)
app.include_router(tests.router)
app.include_router(laboratory.router)
app.include_router(voice_samples.router)
app.include_router(predictions.router)
app.include_router(simulation.router)
app.include_router(explanations.router)
app.include_router(risk.router)
app.include_router(conversation.router)
app.include_router(reports.router)
app.include_router(specialists.router)
app.include_router(doctors.router)
app.include_router(appointments.router)
app.include_router(doctor_portal.router)
app.include_router(multi_agent.router)


@app.get("/health")
def health_check() -> dict:
    """Liveness + DB-connectivity check. No auth required."""
    db_status = "ok"
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception:
        db_status = "unavailable"
    return {"status": "ok", "database": db_status}
