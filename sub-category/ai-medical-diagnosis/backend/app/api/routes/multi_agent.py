"""Multi-Agent API Route.

Exposes endpoints for triggering the Multi-Agent Assessment pipeline,
integrating Symptom Analysis Agent, Diagnosis Agent, Recommendation Agent,
and Master AI Agent.
"""
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.ml.adapters.dataset_registry import DatasetRegistry
from app.services.multi_agent_pipeline import MultiAgentPipeline

router = APIRouter(prefix="/api/v1/multi-agent", tags=["multi-agent"])


class SymptomInput(BaseModel):
    name: str
    severity: Optional[str] = None
    duration: Optional[str] = None


class MultiAgentAssessRequest(BaseModel):
    condition_type: str = Field(..., example="diabetes", description="Target medical condition or lab panel type")
    dataset_name: Optional[str] = Field(None, example="diabetes", description="Specific dataset adapter key (defaults to condition_type)")
    raw_symptom_text: Optional[str] = Field(None, example="I feel thirsty, fatigued, and blurred vision for 2 weeks")
    symptoms: Optional[List[SymptomInput]] = None
    lab_data: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Laboratory values (e.g. glucose, bmi, insulin, age)")


class MultiAgentAssessResponse(BaseModel):
    overall_risk_status: str
    consultation_required: bool
    recommended_specialist: Dict[str, str]
    summary_evaluation: str
    recommended_tests: List[Dict[str, Any]]
    precautions: List[str]
    next_steps: List[str]
    agent_contributions: Dict[str, Any]


@router.post("/assess", response_model=MultiAgentAssessResponse)
def run_multi_agent_assessment(payload: MultiAgentAssessRequest) -> MultiAgentAssessResponse:
    pipeline = MultiAgentPipeline()
    symptoms_list = [s.model_dump() for s in payload.symptoms] if payload.symptoms else None
    
    result = pipeline.run_assessment(
        condition_type=payload.condition_type,
        raw_symptom_text=payload.raw_symptom_text,
        symptoms_list=symptoms_list,
        lab_data=payload.lab_data,
        dataset_name=payload.dataset_name,
    )
    
    return MultiAgentAssessResponse(
        overall_risk_status=result.overall_risk_status,
        consultation_required=result.consultation_required,
        recommended_specialist=result.recommended_specialist,
        summary_evaluation=result.summary_evaluation,
        recommended_tests=result.recommended_tests,
        precautions=result.precautions,
        next_steps=result.next_steps,
        agent_contributions=result.agent_contributions,
    )


@router.get("/datasets")
def list_available_datasets() -> Dict[str, Any]:
    """Lists all currently registered dataset adapters."""
    return {
        "registered_datasets": DatasetRegistry.list_datasets(),
    }
