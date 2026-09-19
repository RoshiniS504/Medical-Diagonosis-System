"""Multi-Agent Pipeline Orchestrator.

Coordinates execution across the 3 specialized domain agents:
1. Symptom Analysis Agent
2. Diagnosis / Final Decision Agent
3. Recommendation Agent

And passes their outputs to the Master AI Agent for overall risk evaluation
(Critical/High-Risk vs Normal/Low-Risk) and unified next-step recommendations.
"""
from typing import Any, Dict, List, Optional
from app.services.agents.symptom_agent import SymptomAnalysisAgent, SymptomAgentOutput
from app.services.agents.diagnosis_agent import DiagnosisAgent, DiagnosisAgentOutput
from app.services.agents.recommendation_agent import RecommendationAgent, RecommendationAgentOutput
from app.services.agents.master_agent import MasterAIAgent, MasterAgentOutput


class MultiAgentPipeline:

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
        dataset_key = dataset_name or condition_type

        # Step 1: Run Symptom Analysis Agent
        symptom_out: SymptomAgentOutput = self.symptom_agent.analyze(
            condition_type=condition_type,
            raw_text=raw_symptom_text or "",
            symptoms_list=symptoms_list,
        )

        # Step 2: Run Diagnosis / Decision Agent
        diagnosis_out: DiagnosisAgentOutput = self.diagnosis_agent.process(
            dataset_name=dataset_key,
            lab_data=lab_data or {},
            emergency_flagged=symptom_out.has_emergency,
        )

        # Step 3: Run Recommendation Agent
        recommendation_out: RecommendationAgentOutput = self.recommendation_agent.evaluate(
            condition_type=condition_type,
            symptoms=symptom_out.normalized_symptoms,
        )

        # Step 4: Run Master AI Agent to combine outputs & determine final assessment
        master_out: MasterAgentOutput = self.master_agent.evaluate(
            symptom_out=symptom_out,
            diagnosis_out=diagnosis_out,
            recommendation_out=recommendation_out,
        )

        return master_out
