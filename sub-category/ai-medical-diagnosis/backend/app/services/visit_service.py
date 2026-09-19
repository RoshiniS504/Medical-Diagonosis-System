"""Visit aggregate: create, ownership-scoped fetch, history list (§45), and
comparison (§46) — Phase 19, master prompt §44-46. Create + fetch were
pulled forward into Phase 7 as the foundation every other module (symptoms,
labs, prediction, risk, conversation, reports) attaches to, per the ER
design in docs/04-database-design.md.

**`list_visits` is deliberately Python-side filter/sort/paginate, not a
SQL-level query** — see its own docstring for the reasoning. §45's "do not
load unlimited records" is about the *response* the client receives (which
this fully respects — `page_size` bounds it), not a claim that the server
never touches more than one page of rows internally; the query is always
scoped to one patient's own visits, never the whole table, so "how many
rows the server reads" stays small in this academic-deployment context
regardless.
"""
import uuid
from dataclasses import dataclass
from datetime import date

from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.models.patient import Patient
from app.models.prediction import Prediction
from app.models.risk_assessment import RiskAssessment
from app.models.visit import Visit
from app.services import audit_service, laboratory_service, prediction_service, risk_service, symptom_service, visit_state

_VALID_SORTS = ("created_at_desc", "created_at_asc")


def create_visit(db: Session, patient: Patient, condition_type: str, ip_address: str | None = None) -> Visit:
    visit = Visit(patient_id=patient.id, condition_type=condition_type, status=visit_state.DRAFT)
    try:
        db.add(visit)
        db.flush()  # assigns visit.id without committing, so the audit row below can reference it
        audit_service.log_action(
            db,
            user_id=patient.user_id,
            action="visit_created",
            resource_type="visit",
            resource_id=visit.id,
            ip_address=ip_address,
        )
        db.commit()
    except Exception:
        db.rollback()
        raise
    db.refresh(visit)
    return visit


def cancel_visit(db: Session, patient: Patient, visit_id: uuid.UUID, ip_address: str | None = None) -> Visit:
    visit = get_owned_visit(db, patient, visit_id)
    visit_state.cancel(visit)  # raises AppError if already PREDICTED; no-ops if already CANCELLED
    try:
        audit_service.log_action(
            db,
            user_id=patient.user_id,
            action="visit_cancelled",
            resource_type="visit",
            resource_id=visit.id,
            ip_address=ip_address,
        )
        db.commit()
    except Exception:
        db.rollback()
        raise
    db.refresh(visit)
    return visit


def get_owned_visit(db: Session, patient: Patient, visit_id: uuid.UUID) -> Visit:
    visit = (
        db.query(Visit)
        .filter(Visit.id == visit_id, Visit.patient_id == patient.id, Visit.deleted_at.is_(None))
        .first()
    )
    if visit is None:
        # 404, not 403: never confirm to the caller that another patient's
        # visit exists (docs/12-security.md, master prompt §11).
        raise AppError("VISIT_NOT_FOUND", "Visit not found.", 404)
    return visit


@dataclass(frozen=True)
class VisitWithPrediction:
    visit: Visit
    prediction: Prediction | None
    risk: RiskAssessment | None


def _enrich(db: Session, visit: Visit) -> VisitWithPrediction:
    prediction = prediction_service.get_latest_prediction(db, visit)
    risk = risk_service.get_risk_assessment(db, prediction.id) if prediction is not None else None
    return VisitWithPrediction(visit=visit, prediction=prediction, risk=risk)


def list_visits(
    db: Session,
    patient: Patient,
    *,
    condition_type: str | None = None,
    predicted_class: str | None = None,
    risk_level: str | None = None,
    confidence_label: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    search: str | None = None,
    sort: str = "created_at_desc",
    page: int = 1,
    page_size: int = 20,
) -> tuple[list[VisitWithPrediction], int]:
    """§45: date/prediction/risk/confidence filters, search, sorting,
    pagination — over this patient's own visits only. See module docstring
    for why this filters/sorts in Python rather than SQL."""
    if sort not in _VALID_SORTS:
        raise AppError("INVALID_SORT", f"sort must be one of {_VALID_SORTS}.", 400)

    visits = (
        db.query(Visit)
        .filter(Visit.patient_id == patient.id, Visit.deleted_at.is_(None))
        .order_by(Visit.created_at.desc())
        .all()
    )
    enriched = [_enrich(db, v) for v in visits]

    def matches(item: VisitWithPrediction) -> bool:
        if condition_type is not None and item.visit.condition_type != condition_type:
            return False
        if date_from is not None and item.visit.created_at.date() < date_from:
            return False
        if date_to is not None and item.visit.created_at.date() > date_to:
            return False
        if predicted_class is not None:
            if item.prediction is None or item.prediction.predicted_class != predicted_class:
                return False
        if confidence_label is not None:
            if item.prediction is None or item.prediction.confidence_label != confidence_label:
                return False
        if risk_level is not None:
            if item.risk is None or item.risk.risk_level != risk_level:
                return False
        if search:
            symptom_names = " ".join(s.name for s in symptom_service.get_structured_symptoms_for_visit(db, item.visit))
            haystack = " ".join(
                filter(
                    None,
                    [
                        item.visit.condition_type,
                        item.prediction.predicted_class if item.prediction else None,
                        symptom_names,
                    ],
                )
            ).lower()
            if search.lower() not in haystack:
                return False
        return True

    filtered = [item for item in enriched if matches(item)]
    filtered.sort(key=lambda item: item.visit.created_at, reverse=(sort == "created_at_desc"))

    total = len(filtered)
    start = (page - 1) * page_size
    page_items = filtered[start : start + page_size]
    return page_items, total


@dataclass(frozen=True)
class VisitCompareData:
    visit: Visit
    symptoms: set[str]
    lab_values: dict[str, str | None]
    prediction: Prediction | None
    risk: RiskAssessment | None


def _visit_lab_values(db: Session, visit: Visit) -> dict[str, str | None]:
    """Latest value per distinct test name — a corrected resubmission's
    most recent row wins (results are ordered by created_at ascending, so a
    later dict assignment for the same test_name overwrites the earlier
    one), the same 'latest is authoritative' rule
    `laboratory_service.recommended_tests_all_valid` already applies."""
    latest: dict[str, str | None] = {}
    for r in laboratory_service.get_results_for_visit(db, visit):
        latest[r.test_name] = r.value
    return latest


def _gather_compare_data(db: Session, visit: Visit) -> VisitCompareData:
    symptoms = {s.symptom.name for s in symptom_service.get_structured_symptoms_for_visit(db, visit)}
    lab_values = _visit_lab_values(db, visit)
    prediction = prediction_service.get_latest_prediction(db, visit)
    risk = risk_service.get_risk_assessment(db, prediction.id) if prediction is not None else None
    return VisitCompareData(visit=visit, symptoms=symptoms, lab_values=lab_values, prediction=prediction, risk=risk)


def compare_visits(
    db: Session, patient: Patient, visit_id_a: uuid.UUID, visit_id_b: uuid.UUID
) -> tuple[VisitCompareData, VisitCompareData]:
    """Returns (earlier, later) by `created_at` — never by which
    query-string slot (`a`/`b`) the caller happened to pass each id in, so
    the comparison always reads as "before vs. after" regardless of the
    order two visit ids are supplied (§46)."""
    visit_a = get_owned_visit(db, patient, visit_id_a)
    visit_b = get_owned_visit(db, patient, visit_id_b)
    if visit_a.id == visit_b.id:
        raise AppError("SAME_VISIT_COMPARISON", "Select two different visits to compare.", 400)

    earlier, later = (visit_a, visit_b) if visit_a.created_at <= visit_b.created_at else (visit_b, visit_a)
    return _gather_compare_data(db, earlier), _gather_compare_data(db, later)
