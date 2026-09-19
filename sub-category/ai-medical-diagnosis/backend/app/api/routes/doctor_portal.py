"""Doctor-side routes (master prompt §39-43) — everything a doctor does
after logging in: their own appointment list, a patient case summary, and
their own consultation record. Distinct prefix (`/api/v1/doctor`, singular)
from the patient-facing directory (`/api/v1/doctors`, plural,
app/api/routes/doctors.py) — same resource, two different audiences and
authorization dependencies (get_current_doctor here, never get_current_patient).
"""
import uuid

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.api.deps import client_ip, get_current_doctor
from app.core.exceptions import AppError
from app.db.database import get_db
from app.models.appointment import Appointment
from app.models.consultation import Consultation
from app.models.doctor import Doctor
from app.schemas.appointment import AppointmentOut
from app.schemas.clinical_summary import ClinicalSummaryResponse
from app.schemas.consultation import ConsultationOut, ConsultationUpdateRequest, TestRequestCreate, TestRequestOut
from app.schemas.doctor import DoctorOut
from app.schemas.doctor_case import DoctorCaseSummaryOut, LatestPredictionOut, VisitCaseInfoOut
from app.schemas.explanation import LocalExplanationResponse
from app.schemas.laboratory import LaboratoryResultOut
from app.schemas.model_audit import ModelAuditSummaryResponse
from app.schemas.patient import PatientProfile
from app.schemas.risk import RiskAssessmentResponse
from app.schemas.symptom import StructuredSymptomOut, TestRecommendationOut
from app.services import (
    appointment_service,
    clinical_summary_service,
    consultation_service,
    doctor_case_service,
    doctor_service,
    model_audit_service,
    prediction_service,
    test_catalog_service,
)

router = APIRouter(prefix="/api/v1/doctor", tags=["doctor-portal"])


def _consultation_out(consultation: Consultation | None) -> ConsultationOut | None:
    if consultation is None:
        return None
    return ConsultationOut(
        id=consultation.id,
        appointment_id=consultation.appointment_id,
        clinical_notes=consultation.clinical_notes,
        assessment=consultation.assessment,
        follow_up_recommendation=consultation.follow_up_recommendation,
        status=consultation.status,
        ai_agreement=consultation.ai_agreement,
        created_at=consultation.created_at,
        updated_at=consultation.updated_at,
    )


def _appointment_out(appointment: Appointment) -> AppointmentOut:
    return AppointmentOut(
        id=appointment.id,
        doctor_name=appointment.doctor.full_name,
        scheduled_at=appointment.slot.start_at,
        patient_id=appointment.patient_id,
        visit_id=appointment.visit_id,
        status=appointment.status,
        notes=appointment.notes,
        shared_data_categories=appointment.shared_data_categories,
        created_at=appointment.created_at,
    )


def _doctor_out(db: Session, doctor: Doctor) -> DoctorOut:
    slot = doctor_service.next_available_slot(db, doctor.id)
    return DoctorOut(
        id=doctor.id,
        full_name=doctor.full_name,
        specialty=doctor.specialty.slug,
        hospital_affiliation=doctor.hospital_affiliation,
        professional_bio=doctor.professional_bio,
        years_experience=doctor.years_experience,
        next_available_slot_at=slot.start_at if slot else None,
    )


@router.get("/me", response_model=DoctorOut)
def get_my_doctor_profile(
    db: Session = Depends(get_db),
    doctor: Doctor = Depends(get_current_doctor),
) -> DoctorOut:
    return _doctor_out(db, doctor)


@router.get("/appointments", response_model=list[AppointmentOut])
def list_my_appointments(
    db: Session = Depends(get_db),
    doctor: Doctor = Depends(get_current_doctor),
) -> list[AppointmentOut]:
    appointments = appointment_service.list_doctor_appointments(db, doctor)
    return [_appointment_out(a) for a in appointments]


@router.get("/appointments/{appointment_id}/case", response_model=DoctorCaseSummaryOut)
def get_case_summary(
    appointment_id: uuid.UUID,
    request: Request,
    db: Session = Depends(get_db),
    doctor: Doctor = Depends(get_current_doctor),
) -> DoctorCaseSummaryOut:
    summary = doctor_case_service.get_case_summary(db, doctor, appointment_id, client_ip(request))

    visit_info = None
    if summary.visit is not None:
        requires_review = (
            summary.risk.requires_professional_review
            if summary.risk is not None
            else summary.visit.requires_professional_review
        )
        visit_info = VisitCaseInfoOut(
            id=summary.visit.id,
            condition_type=summary.visit.condition_type,
            status=summary.visit.status,
            requires_professional_review=requires_review,
            created_at=summary.visit.created_at,
        )

    explanation = None
    if summary.explanation is not None:
        explanation = LocalExplanationResponse(
            prediction_id=summary.prediction.id,
            created_at=summary.explanation.created_at,
            **summary.explanation.shap_values,
        )

    latest_prediction = None
    risk = None
    if summary.prediction is not None:
        latest_prediction = LatestPredictionOut(
            id=summary.prediction.id,
            predicted_class=summary.prediction.predicted_class,
            prediction_probability=float(summary.prediction.probability),
            class_probabilities={k: float(v) for k, v in (summary.prediction.class_probabilities or {}).items()},
            confidence_label=summary.prediction.confidence_label,
            uncertainty_state=summary.prediction.uncertainty_state,
            model_version=summary.prediction.model_version,
            risk_level=summary.risk.risk_level if summary.risk is not None else None,
            created_at=summary.prediction.created_at,
        )
        if summary.risk is not None:
            risk = RiskAssessmentResponse(
                prediction_id=summary.risk.prediction_id,
                risk_level=summary.risk.risk_level,
                requires_professional_review=summary.risk.requires_professional_review,
                reason=summary.risk.reason,
                created_at=summary.risk.created_at,
            )

    condition_type = summary.visit.condition_type if summary.visit else None

    return DoctorCaseSummaryOut(
        appointment=_appointment_out(summary.appointment),
        consultation=_consultation_out(summary.consultation),
        patient=PatientProfile(
            id=summary.appointment.patient.id,
            email=summary.appointment.patient.user.email,
            full_name=summary.appointment.patient.full_name,
            date_of_birth=summary.appointment.patient.date_of_birth,
            sex=summary.appointment.patient.sex,
            created_at=summary.appointment.patient.created_at,
        ),
        visit=visit_info,
        symptoms=[
            StructuredSymptomOut(
                name=vs.symptom.name, duration=vs.duration, severity=vs.severity, source=vs.source,
                recorded_at=vs.recorded_at,
            )
            for vs in summary.symptoms
        ],
        test_recommendations=[
            TestRecommendationOut(
                rule_id=r.rule_id, rule_version=r.rule_version, test_name=r.test_name, priority=r.priority,
                explanation=r.explanation, triggering_symptoms=r.triggering_symptoms, created_at=r.created_at,
                ai_interpretation_available=test_catalog_service.is_ai_interpretable(condition_type, r.test_name)
                if condition_type
                else False,
            )
            for r in summary.test_recommendations
        ],
        laboratory_results=[
            LaboratoryResultOut(
                id=r.id, test_name=r.test_name, value=r.value, unit=r.unit, reference_range=r.reference_range,
                validation_status=r.validation_status, created_at=r.created_at,
            )
            for r in summary.laboratory_results
        ],
        latest_prediction=latest_prediction,
        risk=risk,
        explanation=explanation,
        previous_visit_count=summary.previous_visit_count,
    )


@router.post("/appointments/{appointment_id}/consultation", response_model=ConsultationOut)
def update_consultation(
    appointment_id: uuid.UUID,
    payload: ConsultationUpdateRequest,
    request: Request,
    db: Session = Depends(get_db),
    doctor: Doctor = Depends(get_current_doctor),
) -> ConsultationOut:
    consultation = consultation_service.update_consultation(
        db,
        doctor,
        appointment_id,
        clinical_notes=payload.clinical_notes,
        assessment=payload.assessment,
        follow_up_recommendation=payload.follow_up_recommendation,
        status=payload.status,
        ai_agreement=payload.ai_agreement,
        ip_address=client_ip(request),
    )
    return _consultation_out(consultation)


@router.post("/appointments/{appointment_id}/test-requests", response_model=TestRequestOut, status_code=201)
def request_test(
    appointment_id: uuid.UUID,
    payload: TestRequestCreate,
    request: Request,
    db: Session = Depends(get_db),
    doctor: Doctor = Depends(get_current_doctor),
) -> TestRequestOut:
    appointment = appointment_service.get_owned_appointment_for_doctor(db, doctor, appointment_id)
    record = consultation_service.request_test(
        db, doctor, appointment_id, test_name=payload.test_name, reason=payload.reason, ip_address=client_ip(request)
    )
    condition_type = appointment.visit.condition_type if appointment.visit else None
    return TestRequestOut(
        test_name=record.test_name,
        priority=record.priority,
        explanation=record.explanation,
        ai_interpretation_available=(
            test_catalog_service.is_ai_interpretable(condition_type, record.test_name) if condition_type else False
        ),
        created_at=record.created_at,
    )


@router.get("/model-audit", response_model=ModelAuditSummaryResponse)
def get_model_audit(
    db: Session = Depends(get_db),
    _doctor: Doctor = Depends(get_current_doctor),
) -> ModelAuditSummaryResponse:
    """Doctor-override model-accuracy audit (model_audit_service.py) —
    aggregate counts across every doctor's reviewed consultations, never
    scoped to the requesting doctor's own patients: this is a system-level
    transparency report, not case-specific patient data."""
    summary = model_audit_service.get_model_audit_summary(db)
    return ModelAuditSummaryResponse(
        overall=summary.overall.__dict__,
        by_condition=[b.__dict__ for b in summary.by_condition],
        by_confidence=[b.__dict__ for b in summary.by_confidence],
    )


@router.get("/appointments/{appointment_id}/clinical-summary", response_model=ClinicalSummaryResponse)
def get_clinical_summary(
    appointment_id: uuid.UUID,
    db: Session = Depends(get_db),
    doctor: Doctor = Depends(get_current_doctor),
) -> ClinicalSummaryResponse:
    """Claude-generated doctor-facing clinical summary
    (clinical_summary_service.py) — the confirmed "AI agent" role for this
    project: synthesizes the visit's real prediction/SHAP/risk data into a
    structured note for the doctor, never disclosed to the patient.
    Regenerated on request, not cached (see that module's docstring)."""
    appointment = appointment_service.get_owned_appointment_for_doctor(db, doctor, appointment_id)
    if appointment.visit is None:
        raise AppError("NO_VISIT_LINKED", "This appointment isn't linked to a visit.", 409)
    prediction = prediction_service.get_latest_prediction(db, appointment.visit)
    if prediction is None:
        raise AppError("NO_PREDICTION_YET", "No prediction has been generated for this visit yet.", 404)
    summary = clinical_summary_service.generate_summary(db, appointment.patient, appointment.visit, prediction)
    return ClinicalSummaryResponse(**summary)
