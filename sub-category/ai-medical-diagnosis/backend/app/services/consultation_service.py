"""Doctor consultation records (master prompt §41-43) — professional,
doctor-authored content, kept structurally separate from AI-generated
content everywhere it's returned (never merged into a Prediction/
RiskAssessment response, §41)."""
import uuid

from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.models.appointment import Appointment
from app.models.consultation import Consultation
from app.models.doctor import Doctor
from app.models.test_recommendation import TestRecommendation
from app.services import appointment_service, audit_service

_VALID_STATUSES = ("draft", "completed")
_VALID_AI_AGREEMENT = ("agrees", "disagrees", "uncertain")


def get_or_create_consultation(db: Session, doctor: Doctor, appointment: Appointment) -> Consultation:
    consultation = db.query(Consultation).filter(Consultation.appointment_id == appointment.id).first()
    if consultation is not None:
        return consultation
    consultation = Consultation(
        appointment_id=appointment.id, doctor_id=doctor.id, patient_id=appointment.patient_id, status="draft"
    )
    try:
        db.add(consultation)
        db.commit()
    except Exception:
        db.rollback()
        raise
    db.refresh(consultation)
    return consultation


def update_consultation(
    db: Session,
    doctor: Doctor,
    appointment_id: uuid.UUID,
    *,
    clinical_notes: str | None,
    assessment: str | None,
    follow_up_recommendation: str | None,
    status: str | None,
    ai_agreement: str | None,
    ip_address: str | None,
) -> Consultation:
    appointment = appointment_service.get_owned_appointment_for_doctor(db, doctor, appointment_id)
    consultation = get_or_create_consultation(db, doctor, appointment)

    if clinical_notes is not None:
        consultation.clinical_notes = clinical_notes
    if assessment is not None:
        consultation.assessment = assessment
    if follow_up_recommendation is not None:
        consultation.follow_up_recommendation = follow_up_recommendation
    if status is not None:
        if status not in _VALID_STATUSES:
            raise AppError("INVALID_CONSULTATION_STATUS", f"status must be one of {_VALID_STATUSES}.", 400)
        consultation.status = status
    if ai_agreement is not None:
        if ai_agreement not in _VALID_AI_AGREEMENT:
            raise AppError(
                "INVALID_AI_AGREEMENT", f"ai_agreement must be one of {_VALID_AI_AGREEMENT}.", 400
            )
        consultation.ai_agreement = ai_agreement

    try:
        audit_service.log_action(
            db,
            user_id=doctor.user_id,
            action="consultation_updated",
            resource_type="consultation",
            resource_id=consultation.id,
            ip_address=ip_address,
        )
        db.commit()
    except Exception:
        db.rollback()
        raise
    db.refresh(consultation)
    return consultation


def request_test(
    db: Session,
    doctor: Doctor,
    appointment_id: uuid.UUID,
    *,
    test_name: str,
    reason: str | None,
    ip_address: str | None,
) -> TestRecommendation:
    """Master prompt §43: a doctor may request any medically appropriate
    test — the AI model does not control the doctor's test selection.
    Reuses TestRecommendation (source="doctor_requested") rather than a
    parallel table, so the request flows through the exact same
    POST /laboratory + validation + test-catalog pipeline the patient
    already uses for rule-engine recommendations (§61 "don't duplicate").
    `reason` is optional — a doctor may order a test without typing one —
    but `TestRecommendation.explanation` is never blank, so an absent
    reason falls back to a plain, honest placeholder rather than an empty
    string wherever that field is displayed."""
    appointment = appointment_service.get_owned_appointment_for_doctor(db, doctor, appointment_id)
    if appointment.visit_id is None:
        raise AppError(
            "NO_VISIT_LINKED",
            "This appointment isn't linked to a visit, so a test request can't be recorded.",
            409,
        )
    consultation = get_or_create_consultation(db, doctor, appointment)

    record = TestRecommendation(
        visit_id=appointment.visit_id,
        rule_id=f"DOCTOR-{consultation.id}",
        rule_version="doctor",
        test_name=test_name,
        priority="doctor_requested",
        explanation=reason.strip() if reason and reason.strip() else "Requested by the attending physician.",
        triggering_symptoms=[],
        source="doctor_requested",
    )
    try:
        db.add(record)
        db.flush()  # assigns record.id before the audit row below references it
        audit_service.log_action(
            db,
            user_id=doctor.user_id,
            action="test_requested",
            resource_type="test_recommendation",
            resource_id=record.id,
            ip_address=ip_address,
        )
        db.commit()
    except Exception:
        db.rollback()
        raise
    db.refresh(record)
    return record


def get_consultation_for_appointment(db: Session, appointment_id: uuid.UUID) -> Consultation | None:
    return db.query(Consultation).filter(Consultation.appointment_id == appointment_id).first()
