"""Import every model so Base.metadata is fully populated for Alembic
autogeneration and test schema creation (see app/db/migrations/env.py and
app/tests/conftest.py)."""
from app.models.appointment import Appointment
from app.models.appointment_slot import AppointmentSlot
from app.models.audit_log import AuditLog
from app.models.chat_message import ChatMessage
from app.models.chat_session import ChatSession
from app.models.consent import ConsentRecord
from app.models.consultation import Consultation
from app.models.doctor import Doctor
from app.models.laboratory_result import LaboratoryResult
from app.models.model_version import ModelVersion
from app.models.patient import Patient
from app.models.prediction import Prediction
from app.models.prediction_explanation import PredictionExplanation
from app.models.report import Report
from app.models.risk_assessment import RiskAssessment
from app.models.specialty import Specialty
from app.models.symptom import Symptom, VisitSymptom
from app.models.test_recommendation import TestRecommendation
from app.models.uploaded_document import UploadedDocument
from app.models.user import User
from app.models.visit import Visit
from app.models.voice_sample import VoiceSample

__all__ = [
    "User",
    "Patient",
    "ConsentRecord",
    "AuditLog",
    "Visit",
    "Symptom",
    "VisitSymptom",
    "TestRecommendation",
    "LaboratoryResult",
    "ModelVersion",
    "Prediction",
    "PredictionExplanation",
    "RiskAssessment",
    "VoiceSample",
    "ChatSession",
    "ChatMessage",
    "Report",
    "Specialty",
    "Doctor",
    "AppointmentSlot",
    "Appointment",
    "Consultation",
    "UploadedDocument",
]
