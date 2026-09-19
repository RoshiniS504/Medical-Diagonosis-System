"""Master AI Agent.

Combines and evaluates outputs from SymptomAnalysisAgent, DiagnosisAgent, and RecommendationAgent.
Determines whether the patient's condition is CRITICAL / HIGH-RISK or NORMAL / LOW-RISK,
and formulates actionable next steps including doctor consultation recommendations,
specialist routing, test follow-ups, and supportive precautions.
"""
from dataclasses import dataclass
from typing import Any, Dict, List, Optional
from app.services.agents.symptom_agent import SymptomAgentOutput
from app.services.agents.diagnosis_agent import DiagnosisAgentOutput
from app.services.agents.recommendation_agent import RecommendationAgentOutput
from app.services import specialist_service


@dataclass
class MasterAgentOutput:
    overall_risk_status: str  # "CRITICAL / HIGH-RISK" or "NORMAL / LOW-RISK"
    consultation_required: bool
    recommended_specialist: Dict[str, str]  # {"specialty": name, "slug": slug}
    summary_evaluation: str
    recommended_tests: List[Dict[str, Any]]
    precautions: List[str]
    next_steps: List[str]
    agent_contributions: Dict[str, Any]


class MasterAIAgent:
    """Agent 4: Master AI Agent (Central Evaluator & Decision Synthesis)."""

    def evaluate(
        self,
        symptom_out: SymptomAgentOutput,
        diagnosis_out: DiagnosisAgentOutput,
        recommendation_out: RecommendationAgentOutput,
    ) -> MasterAgentOutput:
        # 1. Determine overall risk status
        is_critical = (
            symptom_out.has_emergency
            or diagnosis_out.risk_level in ("HIGH", "UNCERTAIN")
            or diagnosis_out.requires_professional_review
            or symptom_out.severity_score >= 0.6
        )

        overall_risk_status = "CRITICAL / HIGH-RISK" if is_critical else "NORMAL / LOW-RISK"
        consultation_required = is_critical or diagnosis_out.is_positive

        # 2. Determine appropriate specialist recommendation
        specialist_info = specialist_service.suggest_specialty(symptom_out.condition_type)

        # 3. Formulate targeted next-step recommendations
        next_steps = []
        if symptom_out.has_emergency:
            next_steps.append(
                "URGENT: Emergency symptoms detected. Seek immediate medical attention or visit an emergency care facility."
            )
        
        if consultation_required:
            next_steps.append(
                f"Schedule a consultation with a healthcare professional (Suggested Specialist: {specialist_info['specialty']})."
            )
        else:
            next_steps.append(
                "No urgent clinical intervention indicated. Continue routine monitoring and consult a doctor if new symptoms emerge."
            )

        if recommendation_out.recommended_tests:
            test_names = [t["test_name"] for t in recommendation_out.recommended_tests]
            next_steps.append(f"Complete the recommended diagnostic test(s): {', '.join(test_names)}.")

        next_steps.append("Review full AI decision-support explanation and SHAP feature attributions with your doctor.")

        # 4. Synthesize comprehensive evaluation summary
        summary = (
            f"Master AI Assessment: Patient condition evaluated as [{overall_risk_status}]. "
            f"{symptom_out.symptom_summary} {diagnosis_out.diagnosis_summary} "
            f"Consultation Required: {'Yes' if consultation_required else 'No'}."
        )

        return MasterAgentOutput(
            overall_risk_status=overall_risk_status,
            consultation_required=consultation_required,
            recommended_specialist=specialist_info,
            summary_evaluation=summary,
            recommended_tests=recommendation_out.recommended_tests,
            precautions=recommendation_out.general_precautions,
            next_steps=next_steps,
            agent_contributions={
                "symptom_agent": {
                    "has_emergency": symptom_out.has_emergency,
                    "severity_score": symptom_out.severity_score,
                    "summary": symptom_out.symptom_summary,
                },
                "diagnosis_agent": {
                    "predicted_class": diagnosis_out.predicted_class,
                    "probability": diagnosis_out.probability,
                    "confidence_label": diagnosis_out.confidence_label,
                    "risk_level": diagnosis_out.risk_level,
                    "summary": diagnosis_out.diagnosis_summary,
                },
                "recommendation_agent": {
                    "test_count": len(recommendation_out.recommended_tests),
                    "summary": recommendation_out.recommendation_summary,
                },
            },
        )
