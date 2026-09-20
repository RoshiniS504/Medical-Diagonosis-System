"""Multi-Agent API Route.

Exposes endpoints for executing the Multi-Agent Assessment pipeline,
integrating Symptom Analysis Agent, Diagnosis Agent, Recommendation Agent,
and Master AI Agent into a frontend-friendly response.
"""
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field, field_validator

from app.ml.adapters.dataset_registry import DatasetRegistry
from app.services.multi_agent_pipeline import MultiAgentPipeline

router = APIRouter(prefix="/api/v1/multi-agent", tags=["multi-agent"])


class SymptomInput(BaseModel):
    name: str = Field(..., description="Symptom name (e.g., increased thirst, fatigue)")
    severity: Optional[str] = Field(None, description="Severity: low, moderate, high")
    duration: Optional[str] = Field(None, description="Duration (e.g., 2 weeks)")

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("Symptom name cannot be empty.")
        return v.strip()


class MultiAgentAssessRequest(BaseModel):
    condition_type: str = Field(..., example="diabetes", description="Target medical condition or lab panel type (e.g., diabetes, cbc, liver, thyroid)")
    dataset_name: Optional[str] = Field(None, example="diabetes", description="Specific dataset adapter key (defaults to condition_type)")
    raw_symptom_text: Optional[str] = Field(None, example="I feel thirsty, fatigued, and blurred vision for 2 weeks")
    symptoms: Optional[List[SymptomInput]] = None
    lab_data: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Laboratory measurement values")

    @field_validator("condition_type")
    @classmethod
    def validate_condition_type(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("condition_type cannot be empty.")
        return v.strip().lower()


class MasterAssessmentOut(BaseModel):
    overall_risk_status: str
    consultation_required: bool
    recommended_specialist: Dict[str, str]
    summary_evaluation: str
    risk_rationale: str
    has_agent_disagreement: bool
    disagreement_notes: List[str]
    recommended_tests: List[Dict[str, Any]]
    precautions: List[str]
    next_steps: List[str]
    medical_disclaimer: str


class MultiAgentAssessResponse(BaseModel):
    patient_symptom_summary: str
    symptom_agent_result: Dict[str, Any]
    diagnosis_agent_result: Dict[str, Any]
    recommendation_agent_result: Dict[str, Any]
    master_assessment: MasterAssessmentOut
    explainability: Dict[str, Any]


@router.post("/assess", response_model=MultiAgentAssessResponse)
def run_multi_agent_assessment(payload: MultiAgentAssessRequest) -> MultiAgentAssessResponse:
    try:
        pipeline = MultiAgentPipeline()
        symptoms_list = [s.model_dump() for s in payload.symptoms] if payload.symptoms else None

        result = pipeline.run_assessment(
            condition_type=payload.condition_type,
            raw_symptom_text=payload.raw_symptom_text,
            symptoms_list=symptoms_list,
            lab_data=payload.lab_data,
            dataset_name=payload.dataset_name,
        )

        agent_contribs = result.agent_contributions or {}
        diag_contrib = agent_contribs.get("diagnosis_agent", {})

        explainability_data = {
            "shap_attributions": diag_contrib.get("shap_attributions"),
            "confidence_label": diag_contrib.get("confidence_label", "INSUFFICIENT_INFORMATION"),
            "uncertainty_state": diag_contrib.get("uncertainty_state", "INSUFFICIENT_INFORMATION"),
            "feature_completeness": diag_contrib.get("feature_completeness", 0.0),
            "dataset_used": diag_contrib.get("dataset_name", payload.dataset_name or payload.condition_type),
        }

        master_out = MasterAssessmentOut(
            overall_risk_status=result.overall_risk_status,
            consultation_required=result.consultation_required,
            recommended_specialist=result.recommended_specialist,
            summary_evaluation=result.summary_evaluation,
            risk_rationale=result.risk_rationale,
            has_agent_disagreement=result.has_agent_disagreement,
            disagreement_notes=result.disagreement_notes or [],
            recommended_tests=result.recommended_tests or [],
            precautions=result.precautions or [],
            next_steps=result.next_steps or [],
            medical_disclaimer=result.medical_disclaimer,
        )

        return MultiAgentAssessResponse(
            patient_symptom_summary=agent_contribs.get("symptom_agent", {}).get("summary", "No symptoms described."),
            symptom_agent_result=agent_contribs.get("symptom_agent", {}),
            diagnosis_agent_result=diag_contrib,
            recommendation_agent_result=agent_contribs.get("recommendation_agent", {}),
            master_assessment=master_out,
            explainability=explainability_data,
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error executing multi-agent assessment: {str(e)}",
        )


@router.get("/datasets")
def list_available_datasets() -> Dict[str, Any]:
    """Lists all currently registered dataset adapters in DatasetRegistry."""
    return {
        "registered_datasets": DatasetRegistry.list_datasets(),
    }
