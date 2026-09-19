"""Composes a doctor-facing case summary for one appointment (master prompt
§40-41) entirely from existing per-resource services — no duplicated
queries. AI-generated content (symptoms/tests/labs/prediction/risk/
explanation) and doctor-entered content (`consultation`) stay as separate
top-level fields all the way through to the response schema (§41)."""
import uuid
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.models.appointment import Appointment
from app.models.consultation import Consultation
from app.models.doctor import Doctor
from app.models.laboratory_result import LaboratoryResult
from app.models.prediction import Prediction
from app.models.prediction_explanation import PredictionExplanation
from app.models.risk_assessment import RiskAssessment
from app.models.symptom import VisitSymptom
from app.models.test_recommendation import TestRecommendation
from app.models.visit import Visit
from app.services import (
    appointment_service,
    audit_service,
    consultation_service,
    laboratory_service,
    prediction_service,
    risk_service,
    shap_service,
    symptom_service,
)


@dataclass(frozen=True)
class DoctorCaseSummary:
    appointment: Appointment
    consultation: Consultation | None
    visit: Visit | None
    symptoms: list[VisitSymptom]
    test_recommendations: list[TestRecommendation]
    laboratory_results: list[LaboratoryResult]
    prediction: Prediction | None
    risk: RiskAssessment | None
    explanation: PredictionExplanation | None
    previous_visit_count: int


def _empty_summary(appointment: Appointment, consultation: Consultation | None) -> DoctorCaseSummary:
    return DoctorCaseSummary(
        appointment=appointment,
        consultation=consultation,
        visit=None,
        symptoms=[],
        test_recommendations=[],
        laboratory_results=[],
        prediction=None,
        risk=None,
        explanation=None,
        previous_visit_count=0,
    )


def get_case_summary(
    db: Session, doctor: Doctor, appointment_id: uuid.UUID, ip_address: str | None
) -> DoctorCaseSummary:
    appointment = appointment_service.get_owned_appointment_for_doctor(db, doctor, appointment_id)
    consultation = consultation_service.get_consultation_for_appointment(db, appointment.id)
    visit = appointment.visit  # loaded via relationship; None if this appointment isn't visit-linked

    if visit is None:
        summary = _empty_summary(appointment, consultation)
    else:
        prediction = prediction_service.get_latest_prediction(db, visit)
        summary = DoctorCaseSummary(
            appointment=appointment,
            consultation=consultation,
            visit=visit,
            symptoms=symptom_service.get_structured_symptoms_for_visit(db, visit),
            test_recommendations=(
                db.query(TestRecommendation)
                .filter(TestRecommendation.visit_id == visit.id)
                .order_by(TestRecommendation.created_at)
                .all()
            ),
            laboratory_results=laboratory_service.get_results_for_visit(db, visit),
            prediction=prediction,
            risk=risk_service.get_risk_assessment(db, prediction.id) if prediction is not None else None,
            explanation=shap_service.get_local_explanation(db, prediction.id) if prediction is not None else None,
            previous_visit_count=(
                db.query(Visit)
                .filter(Visit.patient_id == visit.patient_id, Visit.id != visit.id, Visit.deleted_at.is_(None))
                .count()
            ),
        )

    audit_service.log_action(
        db,
        user_id=doctor.user_id,
        action="doctor_case_viewed",
        resource_type="appointment",
        resource_id=appointment.id,
        ip_address=ip_address,
    )
    db.commit()
    return summary
