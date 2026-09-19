from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_patient
from app.db.database import get_db
from app.models.patient import Patient
from app.schemas.symptom import (
    EmergencyWarningOut,
    StructuredSymptomOut,
    SymptomSubmission,
    SymptomSubmissionResponse,
    TestRecommendationOut,
)
from app.services import rule_engine_service, symptom_service, test_catalog_service, visit_service

router = APIRouter(prefix="/api/v1/symptoms", tags=["symptoms"])


@router.post("", response_model=SymptomSubmissionResponse, status_code=201)
def submit_symptoms(
    payload: SymptomSubmission,
    db: Session = Depends(get_db),
    patient: Patient = Depends(get_current_patient),
) -> SymptomSubmissionResponse:
    # Ownership-checked: raises 404 if the visit doesn't exist or isn't this patient's.
    visit = visit_service.get_owned_visit(db, patient, payload.visit_id)

    normalized = symptom_service.normalize_text(payload.raw_text, visit.condition_type)
    symptom_service.save_symptoms(db, visit, normalized, payload.source)

    # Symptoms → Rule-Based Test Recommendation is one pipeline stage (master
    # prompt §2) — recommendations are (re)computed from the visit's full
    # current symptom set immediately after every submission, not on a
    # separate manually-triggered call.
    emergency, recommendations = rule_engine_service.generate_recommendations(db, visit)

    all_visit_symptoms = symptom_service.get_structured_symptoms_for_visit(db, visit)

    return SymptomSubmissionResponse(
        symptoms=[
            StructuredSymptomOut(
                name=vs.symptom.name,
                duration=vs.duration,
                severity=vs.severity,
                source=vs.source,
                recorded_at=vs.recorded_at,
            )
            for vs in all_visit_symptoms
        ],
        test_recommendations=[
            TestRecommendationOut(
                rule_id=r.rule_id,
                rule_version=r.rule_version,
                test_name=r.test_name,
                priority=r.priority,
                explanation=r.explanation,
                triggering_symptoms=r.triggering_symptoms,
                created_at=r.created_at,
                ai_interpretation_available=test_catalog_service.is_ai_interpretable(
                    visit.condition_type, r.test_name
                ),
            )
            for r in recommendations
        ],
        emergency=(
            EmergencyWarningOut(pattern_id=emergency.pattern_id, symptom=emergency.symptom, message=emergency.message)
            if emergency is not None
            else None
        ),
        requires_professional_review=visit.requires_professional_review,
    )
