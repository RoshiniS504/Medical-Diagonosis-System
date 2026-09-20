"""Multi-Agent Pipeline Orchestrator.

Coordinates explicit, structured data flow across all domain agents:
Patient Input -> Symptom Analysis Agent -> Diagnosis Agent -> Recommendation Agent -> Master AI Agent -> Final Assessment.

Phase 2 addition: Diagnosis Agent output is now passed as diagnosis_context
to the Recommendation Agent so the Claude layer receives richer clinical context.
No other architectural changes.
"""
from typing import Any, Dict, List, Optional

from app.services.agents.symptom_agent import SymptomAnalysisAgent, SymptomAgentOutput
from app.services.agents.diagnosis_agent import DiagnosisAgent, DiagnosisAgentOutput
from app.services.agents.recommendation_agent import RecommendationAgent, RecommendationAgentOutput
from app.services.agents.master_agent import MasterAIAgent, MasterAgentOutput


class MultiAgentPipeline:
    """Orchestrates structured data flow across all medical decision-support agents."""

    def __init__(self):
        self.symptom_agent = SymptomAnalysisAgent()
        self.diagnosis_agent = DiagnosisAgent()
        self.recommendation_agent = RecommendationAgent()
        self.master_agent = MasterAIAgent()

    def run_assessment(
        self,
        condition_type: str,
        raw_symptom_text: Optional[str] = None,
        symptoms_list: Optional[List[Dict[str, Any]]] = None,
        lab_data: Optional[Dict[str, Any]] = None,
        dataset_name: Optional[str] = None,
    ) -> MasterAgentOutput:
        cond_type = (condition_type or "general").strip().lower()
        dataset_key = (dataset_name or cond_type).strip().lower()

        # Step 1: Execute Symptom Analysis Agent
        symptom_out: SymptomAgentOutput = self.symptom_agent.analyze(
            condition_type=cond_type,
            raw_text=raw_symptom_text,
            symptoms_list=symptoms_list,
        )

        # Step 2: Execute Diagnosis Agent
        diagnosis_out: DiagnosisAgentOutput = self.diagnosis_agent.process(
            dataset_name=dataset_key,
            lab_data=lab_data,
            emergency_flagged=symptom_out.has_emergency,
        )

        # Step 3: Execute Recommendation Agent
        # Phase 2: pass diagnosis_context so Claude receives Diagnosis Agent findings.
        diagnosis_context = diagnosis_out.to_dict()
        recommendation_out: RecommendationAgentOutput = self.recommendation_agent.evaluate(
            condition_type=cond_type,
            symptoms=symptom_out.normalized_symptoms,
            diagnosis_context=diagnosis_context,
        )

        # Step 4: Execute Master AI Agent (Central Synthesis & Conflict Resolution)
        master_out: MasterAgentOutput = self.master_agent.evaluate(
            symptom_out=symptom_out,
            diagnosis_out=diagnosis_out,
            recommendation_out=recommendation_out,
        )

        return master_out
