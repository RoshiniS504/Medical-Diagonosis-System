"""Schemas for the doctor-override model-accuracy audit
(model_audit_service.py) — aggregate, patient-anonymous counts only."""
from pydantic import BaseModel


class AgreementCountsOut(BaseModel):
    reviewed_count: int
    agrees_count: int
    disagrees_count: int
    uncertain_count: int
    agreement_rate: float | None


class ConditionAuditBreakdownOut(AgreementCountsOut):
    condition_type: str


class ConfidenceAuditBreakdownOut(AgreementCountsOut):
    confidence_label: str


class ModelAuditSummaryResponse(BaseModel):
    overall: AgreementCountsOut
    by_condition: list[ConditionAuditBreakdownOut]
    by_confidence: list[ConfidenceAuditBreakdownOut]
