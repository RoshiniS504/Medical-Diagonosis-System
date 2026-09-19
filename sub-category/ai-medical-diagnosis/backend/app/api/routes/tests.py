import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_patient
from app.db.database import get_db
from app.models.patient import Patient
from app.models.test_recommendation import TestRecommendation
from app.schemas.symptom import TestRecommendationOut
from app.schemas.test_catalog import TestCatalogEntryOut, TestCatalogMatchOut
from app.schemas.visit import ConditionType
from app.services import test_catalog_service, visit_service

router = APIRouter(prefix="/api/v1/tests", tags=["tests"])


@router.get("/recommendations", response_model=list[TestRecommendationOut])
def get_recommendations(
    visit_id: uuid.UUID = Query(...),
    db: Session = Depends(get_db),
    patient: Patient = Depends(get_current_patient),
) -> list[TestRecommendationOut]:
    """Read-only: recommendations are computed as a side effect of
    POST /api/v1/symptoms, not by this endpoint (a GET must not have side
    effects) — this just re-displays what's already been recorded."""
    visit = visit_service.get_owned_visit(db, patient, visit_id)  # ownership check, 404 if not owned/found

    records = (
        db.query(TestRecommendation)
        .filter(TestRecommendation.visit_id == visit.id)
        .order_by(TestRecommendation.created_at)
        .all()
    )
    return [
        TestRecommendationOut(
            rule_id=r.rule_id,
            rule_version=r.rule_version,
            test_name=r.test_name,
            priority=r.priority,
            explanation=r.explanation,
            triggering_symptoms=r.triggering_symptoms,
            created_at=r.created_at,
            ai_interpretation_available=test_catalog_service.is_ai_interpretable(visit.condition_type, r.test_name),
        )
        for r in records
    ]


@router.get("/catalog", response_model=list[TestCatalogEntryOut])
def get_test_catalog(
    condition_type: ConditionType | None = Query(default=None),
    patient: Patient = Depends(get_current_patient),
) -> list[TestCatalogEntryOut]:
    """Master prompt §9/§22: the known test vocabulary, each flagged with
    whether the trained model actually consumes it. Not visit-scoped or
    ownership-checked — this is reference data, not a patient record —
    `patient` is only required to keep this route consistent with "every
    resource route requires auth" (§11); no visit_id/patient_id is read.

    Omitting `condition_type` returns the full cross-condition catalog, for
    Path A's "search for a test you already have" combobox (§9) without
    pre-declaring which disease it's for."""
    entries = (
        test_catalog_service.get_catalog(condition_type) if condition_type else test_catalog_service.get_full_catalog()
    )
    return [
        TestCatalogEntryOut(
            test_name=e.test_name,
            condition_type=e.condition_type,
            value_type=e.value_type,
            unit=e.unit,
            reference_range=e.reference_range,
            ai_interpretation_available=e.ai_interpretation_available,
        )
        for e in entries
    ]


@router.get("/catalog/match", response_model=TestCatalogMatchOut)
def match_test_name(
    test_name: str = Query(..., min_length=1, max_length=100),
    patient: Patient = Depends(get_current_patient),
) -> TestCatalogMatchOut:
    """Path A condition inference (master prompt §6): given a test name the
    patient already has a result for, which condition(s) recognize it. An
    empty list is a legitimate answer — a test outside every supported
    condition (e.g. an X-ray) — and callers must not guess a condition in
    that case, only offer to store the result for professional review."""
    return TestCatalogMatchOut(
        test_name=test_name,
        condition_types=test_catalog_service.conditions_for_test_name(test_name),
    )
