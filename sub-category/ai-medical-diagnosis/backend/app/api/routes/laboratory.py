import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_patient
from app.db.database import get_db
from app.models.patient import Patient
from app.models.visit import Visit
from app.schemas.laboratory import LaboratoryResultOut, LaboratoryResultsResponse, LaboratoryResultsSubmission
from app.services import laboratory_service, visit_service

router = APIRouter(prefix="/api/v1/laboratory", tags=["laboratory"])


def _to_response(db: Session, visit: Visit) -> LaboratoryResultsResponse:
    all_results = laboratory_service.get_results_for_visit(db, visit)
    ready = laboratory_service.recommended_tests_all_valid(db, visit)
    return LaboratoryResultsResponse(
        results=[
            LaboratoryResultOut(
                id=r.id,
                test_name=r.test_name,
                value=r.value,
                unit=r.unit,
                reference_range=r.reference_range,
                validation_status=r.validation_status,
                created_at=r.created_at,
            )
            for r in all_results
        ],
        all_recommended_tests_valid=ready,
    )


@router.post("", response_model=LaboratoryResultsResponse, status_code=201)
def submit_results(
    payload: LaboratoryResultsSubmission,
    db: Session = Depends(get_db),
    patient: Patient = Depends(get_current_patient),
) -> LaboratoryResultsResponse:
    visit = visit_service.get_owned_visit(db, patient, payload.visit_id)
    laboratory_service.save_results(db, visit, payload.results)
    return _to_response(db, visit)


@router.get("", response_model=LaboratoryResultsResponse)
def get_results(
    visit_id: uuid.UUID = Query(...),
    db: Session = Depends(get_db),
    patient: Patient = Depends(get_current_patient),
) -> LaboratoryResultsResponse:
    visit = visit_service.get_owned_visit(db, patient, visit_id)
    return _to_response(db, visit)
