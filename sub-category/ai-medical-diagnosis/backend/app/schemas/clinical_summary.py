"""Schema for the Claude-generated doctor-facing clinical summary
(clinical_summary_service.py). Doctor-facing only — never exposed on a
patient-facing endpoint."""
from pydantic import BaseModel


class DifferentialConsideration(BaseModel):
    condition: str
    probability: float | None = None
    supporting_findings: list[str] = []


class ClinicalSummaryResponse(BaseModel):
    clinical_summary: str
    important_symptoms: list[str]
    important_laboratory_findings: list[str]
    clinical_patterns: list[str]
    differential_considerations: list[DifferentialConsideration]
    red_flags: list[str]
    recommended_investigations: list[str]
    clinical_guidance: list[str]
    monitoring: list[str]
    follow_up: list[str]
    referral_considerations: list[str]
    expected_course: list[str]
    uncertainty: list[str]
    limitations: list[str]
    evidence_sources: list[str]
    agent_conflicts: list[str]
    data_quality: dict
    human_clinician_review_required: bool
