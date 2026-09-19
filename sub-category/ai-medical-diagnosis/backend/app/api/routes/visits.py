"""Visit routes: create + fetch (Phase 7 foundation), history list (§45)
and comparison (§46), Phase 19.

Route registration order matters here: `GET /compare` is registered
**before** `GET /{visit_id}`, or a request for the literal path
`/api/v1/visits/compare` would instead match the path-parameter route and
fail UUID parsing on the string "compare" — the exact same ordering
discipline `routes/explanations.py` already documented for its own
`/global` vs `/{prediction_id}` routes in Phase 16.
"""
import math
import uuid
from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from app.api.deps import client_ip, get_current_patient
from app.db.database import get_db
from app.models.patient import Patient
from app.schemas.visit import (
    LabValueDiff,
    LatestPredictionSummary,
    SymptomDiff,
    VisitCompareSide,
    VisitComparisonResponse,
    VisitCreate,
    VisitListItem,
    VisitListResponse,
    VisitOut,
)
from app.services import visit_service
from app.services.visit_service import VisitCompareData, VisitWithPrediction

router = APIRouter(prefix="/api/v1/visits", tags=["visits"])


def _to_list_item(item: VisitWithPrediction) -> VisitListItem:
    latest_prediction = None
    if item.prediction is not None:
        latest_prediction = LatestPredictionSummary(
            predicted_class=item.prediction.predicted_class,
            probability=float(item.prediction.probability),
            confidence_label=item.prediction.confidence_label,
            risk_level=item.risk.risk_level if item.risk else None,
        )
    return VisitListItem(
        id=item.visit.id,
        condition_type=item.visit.condition_type,
        status=item.visit.status,
        created_at=item.visit.created_at,
        requires_professional_review=item.visit.requires_professional_review,
        latest_prediction=latest_prediction,
    )


def _to_compare_side(data: VisitCompareData) -> VisitCompareSide:
    return VisitCompareSide(
        id=data.visit.id,
        condition_type=data.visit.condition_type,
        created_at=data.visit.created_at,
        symptoms=sorted(data.symptoms),
        lab_results=data.lab_values,
        predicted_class=data.prediction.predicted_class if data.prediction else None,
        probability=float(data.prediction.probability) if data.prediction else None,
        confidence_label=data.prediction.confidence_label if data.prediction else None,
        risk_level=data.risk.risk_level if data.risk else None,
    )


@router.post("", response_model=VisitOut, status_code=201)
def create_visit(
    request: Request,
    payload: VisitCreate = VisitCreate(),
    db: Session = Depends(get_db),
    patient: Patient = Depends(get_current_patient),
) -> VisitOut:
    visit = visit_service.create_visit(db, patient, payload.condition_type, client_ip(request))
    return VisitOut.model_validate(visit)


@router.get("", response_model=VisitListResponse)
def list_visits(
    condition_type: str | None = None,
    predicted_class: str | None = None,
    risk_level: str | None = None,
    confidence_label: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    search: str | None = None,
    sort: Literal["created_at_desc", "created_at_asc"] = "created_at_desc",
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    patient: Patient = Depends(get_current_patient),
) -> VisitListResponse:
    items, total = visit_service.list_visits(
        db,
        patient,
        condition_type=condition_type,
        predicted_class=predicted_class,
        risk_level=risk_level,
        confidence_label=confidence_label,
        date_from=date_from,
        date_to=date_to,
        search=search,
        sort=sort,
        page=page,
        page_size=page_size,
    )
    return VisitListResponse(
        items=[_to_list_item(item) for item in items],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=math.ceil(total / page_size) if total else 0,
    )


@router.get("/compare", response_model=VisitComparisonResponse)
def compare_visits(
    a: uuid.UUID,
    b: uuid.UUID,
    db: Session = Depends(get_db),
    patient: Patient = Depends(get_current_patient),
) -> VisitComparisonResponse:
    earlier, later = visit_service.compare_visits(db, patient, a, b)

    all_tests = sorted(set(earlier.lab_values) | set(later.lab_values))
    lab_differences = [
        LabValueDiff(
            test_name=t, value_earlier=earlier.lab_values.get(t), value_later=later.lab_values.get(t)
        )
        for t in all_tests
        if earlier.lab_values.get(t) != later.lab_values.get(t)
    ]

    earlier_class = earlier.prediction.predicted_class if earlier.prediction else None
    later_class = later.prediction.predicted_class if later.prediction else None
    earlier_confidence = earlier.prediction.confidence_label if earlier.prediction else None
    later_confidence = later.prediction.confidence_label if later.prediction else None
    earlier_risk = earlier.risk.risk_level if earlier.risk else None
    later_risk = later.risk.risk_level if later.risk else None

    return VisitComparisonResponse(
        earlier=_to_compare_side(earlier),
        later=_to_compare_side(later),
        symptom_differences=SymptomDiff(
            only_in_earlier=sorted(earlier.symptoms - later.symptoms),
            only_in_later=sorted(later.symptoms - earlier.symptoms),
            in_both=sorted(earlier.symptoms & later.symptoms),
        ),
        lab_differences=lab_differences,
        prediction_changed=earlier_class != later_class,
        confidence_changed=earlier_confidence != later_confidence,
        risk_changed=earlier_risk != later_risk,
    )


@router.get("/{visit_id}", response_model=VisitOut)
def get_visit(
    visit_id: uuid.UUID,
    db: Session = Depends(get_db),
    patient: Patient = Depends(get_current_patient),
) -> VisitOut:
    visit = visit_service.get_owned_visit(db, patient, visit_id)
    return VisitOut.model_validate(visit)


@router.post("/{visit_id}/cancel", response_model=VisitOut)
def cancel_visit(
    visit_id: uuid.UUID,
    request: Request,
    db: Session = Depends(get_db),
    patient: Patient = Depends(get_current_patient),
) -> VisitOut:
    """Owner-initiated abandonment (visit_state.py) — rejected with
    `409 VISIT_ALREADY_PREDICTED` once a prediction exists; idempotent if
    already cancelled."""
    visit = visit_service.cancel_visit(db, patient, visit_id, client_ip(request))
    return VisitOut.model_validate(visit)
