"""POST/GET /api/v1/reports/{visit_id} (master prompt §47, Phase 20)."""
import uuid

from fastapi import APIRouter, Depends, Request
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.api.deps import client_ip, get_current_patient
from app.core.exceptions import AppError
from app.core.rate_limit import report_rate_limiter
from app.db.database import get_db
from app.models.patient import Patient
from app.schemas.report import ReportOut
from app.services import report_service, visit_service

router = APIRouter(prefix="/api/v1/reports", tags=["reports"])


@router.post(
    "/{visit_id}",
    response_model=ReportOut,
    status_code=201,
    dependencies=[Depends(report_rate_limiter)],
)
def create_report(
    visit_id: uuid.UUID,
    request: Request,
    db: Session = Depends(get_db),
    patient: Patient = Depends(get_current_patient),
) -> ReportOut:
    visit = visit_service.get_owned_visit(db, patient, visit_id)
    report = report_service.generate_report(db, visit, patient, client_ip(request))
    return ReportOut.model_validate(report, from_attributes=True)


@router.get("/{visit_id}")
def download_report(
    visit_id: uuid.UUID,
    db: Session = Depends(get_db),
    patient: Patient = Depends(get_current_patient),
) -> FileResponse:
    visit = visit_service.get_owned_visit(db, patient, visit_id)
    report = report_service.get_latest_report(db, visit)
    if report is None:
        raise AppError("NO_REPORT_YET", "No report has been generated for this visit yet.", 404)

    path = report_service.resolve_report_path(report)
    if not path.exists():
        # The DB row survived but the file didn't (e.g. a wiped media
        # volume) — a clear 404, never a silently empty/corrupt download.
        raise AppError("REPORT_FILE_MISSING", "The report file could not be found on the server.", 404)

    return FileResponse(
        path,
        media_type="application/pdf",
        filename=f"visit-{visit.id}-report.pdf",
    )
