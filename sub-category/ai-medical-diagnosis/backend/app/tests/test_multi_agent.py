"""Unit and Integration Tests for Multi-Agent Medical Assessment Architecture.

Covers:
- SymptomAnalysisAgent, DiagnosisAgent, RecommendationAgent, MasterAIAgent
- DatasetRegistry & BaseDatasetAdapter framework
- MultiAgentPipeline orchestration
- Conflict detection (high severity vs low confidence, asymptomatic positives)
- Emergency pattern escalation
- Input validation & error handling
"""
from app.services.agents.symptom_agent import SymptomAnalysisAgent
from app.services.agents.diagnosis_agent import DiagnosisAgent
from app.services.agents.recommendation_agent import RecommendationAgent
from app.services.agents.master_agent import MasterAIAgent
from app.services.multi_agent_pipeline import MultiAgentPipeline
from app.ml.adapters.dataset_registry import DatasetRegistry, BaseDatasetAdapter
from pathlib import Path


# 1. Test DatasetRegistry
def test_dataset_registry_adapters():
    datasets = DatasetRegistry.list_datasets()
    assert "cbc" in datasets
    assert "diabetes" in datasets
    assert "liver" in datasets
    assert "thyroid" in datasets

    adapter = DatasetRegistry.get("diabetes")
    assert adapter is not None
    assert adapter.dataset_name == "diabetes"


# 2. Test Custom Adapter Registration Extensibility
class DummyDatasetAdapter(BaseDatasetAdapter):
    @property
    def dataset_name(self) -> str:
        return "dummy_test_dataset"

    @property
    def dataset_csv_path(self) -> Path:
        return Path("/tmp/dummy.csv")

    def extract_features(self, raw_input):
        return {"feature1": raw_input.get("feature1", 0.0)}

    def predict(self, raw_input):
        return {
            "dataset_name": self.dataset_name,
            "predicted_class": "normal",
            "probability": 0.95,
            "class_probabilities": {"normal": 0.95, "abnormal": 0.05},
            "confidence_label": "HIGH",
            "uncertainty_state": "CONFIDENT",
            "is_positive": False,
            "shap_attributions": {"feature1": 0.01},
        }


def test_custom_dataset_adapter_registration():
    dummy = DummyDatasetAdapter()
    DatasetRegistry.register(dummy)
    
    retrieved = DatasetRegistry.get("dummy_test_dataset")
    assert retrieved is not None
    assert retrieved.dataset_name == "dummy_test_dataset"
    
    pred = retrieved.predict({"feature1": 1.0})
    assert pred["predicted_class"] == "normal"
    assert pred["probability"] == 0.95


# 3. Test Symptom Analysis Agent
def test_symptom_analysis_agent_normal_and_emergency():
    agent = SymptomAnalysisAgent()

    # Normal input
    res = agent.analyze("diabetes", raw_text="I have mild fatigue and increased thirst", symptoms_list=None)
    assert res.agent == "symptom_analysis"
    assert res.status == "success"
    assert res.has_emergency is False
    assert res.severity_score > 0.0
    assert len(res.normalized_symptoms) > 0

    # Emergency pattern input (e.g. chest pain)
    emerg_res = agent.analyze("cbc", raw_text="I am suffering from crushing chest pain", symptoms_list=[{"name": "chest pain", "severity": "severe"}])
    assert emerg_res.has_emergency is True
    assert emerg_res.emergency_warning is not None
    assert "EMERGENCY" in emerg_res.symptom_summary


# 4. Test Diagnosis Agent
def test_diagnosis_agent_known_and_unknown_datasets():
    agent = DiagnosisAgent()

    # Known dataset
    diag_res = agent.process(
        "diabetes",
        lab_data={"blood_glucose_level": 200.0, "bmi": 30.0, "hbA1c_level": 8.0, "age": 50.0}
    )
    assert diag_res.agent == "diagnosis"
    assert diag_res.status == "success"
    assert diag_res.dataset_name == "diabetes"
    assert diag_res.predicted_class in ("positive", "negative", "0", "1")

    # Unknown / unregistered dataset
    unknown_res = agent.process("unregistered_disease_dataset", lab_data={})
    assert unknown_res.status == "no_dataset"
    assert unknown_res.risk_level == "UNCERTAIN"
    assert "unregistered" in unknown_res.risk_reason.lower()


# 5. Test Recommendation Agent
def test_recommendation_agent():
    agent = RecommendationAgent()
    rec_res = agent.evaluate("diabetes", symptoms=[{"name": "increased thirst"}, {"name": "fatigue"}])

    assert rec_res.agent == "recommendation"
    assert rec_res.status == "success"
    assert len(rec_res.general_precautions) > 0
    assert isinstance(rec_res.recommended_tests, list)


# 6. Test Master AI Agent Synthesis & Conflict Resolution
def test_master_agent_conflict_resolution():
    symptom_agent = SymptomAnalysisAgent()
    diagnosis_agent = DiagnosisAgent()
    recommendation_agent = RecommendationAgent()
    master_agent = MasterAIAgent()

    # Case A: High Symptom Severity vs Low ML Confidence Conflict
    symptom_out = symptom_agent.analyze("diabetes", raw_text="extreme severe fatigue and thirst", symptoms_list=[{"name": "fatigue", "severity": "high"}])
    diag_out = diagnosis_agent.process("unregistered_dataset", lab_data={})  # Will give no_dataset / low confidence
    rec_out = recommendation_agent.evaluate("diabetes", symptom_out.normalized_symptoms)

    master_out = master_agent.evaluate(symptom_out, diag_out, rec_out)
    assert master_out.agent == "master_ai"
    assert master_out.has_agent_disagreement is True
    assert len(master_out.disagreement_notes) > 0
    assert master_out.overall_risk_status in ("CRITICAL / HIGH-RISK", "UNCERTAIN")
    assert master_out.consultation_required is True

    # Case B: Low Risk / Normal Alignment
    symptom_out_low = symptom_agent.analyze("cbc", raw_text="", symptoms_list=[])
    diag_out_low = diagnosis_agent.process("cbc", lab_data={"WBC": 7.0, "RBC": 4.5, "HGB": 14.0})
    rec_out_low = recommendation_agent.evaluate("cbc", [])

    master_out_low = master_agent.evaluate(symptom_out_low, diag_out_low, rec_out_low)
    assert master_out_low.overall_risk_status in ("NORMAL / LOW-RISK", "UNCERTAIN", "MODERATE-RISK")


# 7. Test MultiAgentPipeline Orchestration
def test_multi_agent_pipeline():
    pipeline = MultiAgentPipeline()
    res = pipeline.run_assessment(
        condition_type="diabetes",
        raw_symptom_text="I am thirsty and tired",
        lab_data={"blood_glucose_level": 180.0, "bmi": 28.0, "hbA1c_level": 7.5, "age": 45.0}
    )
    assert res.agent == "master_ai"
    assert res.overall_risk_status in ("CRITICAL / HIGH-RISK", "MODERATE-RISK", "NORMAL / LOW-RISK", "UNCERTAIN")
    assert res.medical_disclaimer is not None
    assert "symptom_agent" in res.agent_contributions
    assert "diagnosis_agent" in res.agent_contributions
    assert "recommendation_agent" in res.agent_contributions


if __name__ == "__main__":
    test_dataset_registry_adapters()
    test_custom_dataset_adapter_registration()
    test_symptom_analysis_agent_normal_and_emergency()
    test_diagnosis_agent_known_and_unknown_datasets()
    test_recommendation_agent()
    test_master_agent_conflict_resolution()
    test_multi_agent_pipeline()
    print("ALL 7 MULTI-AGENT TEST SUITES PASSED SUCCESSFULLY!")
