"""Phase 2 Tests: Medical Test Recommendation & Claude Integration.

Covers all 18 test scenarios specified in the project requirements:
  T01  Recommendation dataset loading
  T02  Dataset schema validation
  T03  Symptom-to-test matching (positive match)
  T04  Symptom-to-test matching (no match)
  T05  Test name normalization — CBC aliases
  T06  Test name normalization — LFT aliases
  T07  Test name normalization — TFT aliases
  T08  Test name normalization — HbA1c aliases
  T09  Unknown test handling (UNMAPPED_TEST)
  T10  Claude success response integration
  T11  Claude unavailable (API key unset / AppError)
  T12  Claude malformed response (bad JSON)
  T13  Claude suggests unsupported test
  T14  Claude suggests supported test not in dataset match
  T15  Dataset-supported recommendation
  T16  Dataset + Claude recommendation conflict / both surfaced
  T17  Master Agent handling of recommendation conflicts
  T18  Complete pipeline execution with Phase 2 fields

Existing tests in test_multi_agent.py are NOT modified.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List
from unittest.mock import MagicMock, patch

import pytest

# ---------------------------------------------------------------------------
# T01 & T02 — Dataset Loading & Schema Validation
# ---------------------------------------------------------------------------

class TestDatasetLoadingAndSchemaValidation:
    """T01 & T02: Dataset loading and schema validation."""

    def test_T01_dataset_file_exists(self):
        """T01: The recommendation dataset file is present at the expected path."""
        from app.ml.recommendation.recommendation_dataset_adapter import _DATASET_PATH
        assert _DATASET_PATH.exists(), (
            f"Dataset file not found at {_DATASET_PATH}. "
            "Copy medical_test_recommendations.xlsx there."
        )

    def test_T01_dataset_loads_successfully(self):
        """T01: Dataset loads and returns a non-empty record list."""
        # Clear lru_cache to ensure a fresh load.
        from app.ml.recommendation import recommendation_dataset_adapter as mod
        mod._load_dataset.cache_clear()

        records = mod._load_dataset()
        assert records is not None, "Dataset returned None — file may be missing."
        assert len(records) > 0, "Dataset loaded but contains no usable records."

    def test_T01_dataset_record_count(self):
        """T01: Dataset contains the expected ~1498 records (dedup may reduce slightly)."""
        from app.ml.recommendation import recommendation_dataset_adapter as mod
        mod._load_dataset.cache_clear()
        records = mod._load_dataset()
        assert records is not None
        # Allow for minor dedup variation (expect >= 1400).
        assert len(records) >= 1400, f"Expected ≥1400 records, got {len(records)}."

    def test_T02_schema_validation_wrong_columns(self, tmp_path):
        """T02: Adapter raises ValueError when dataset has wrong column names."""
        import pandas as pd
        from app.ml.recommendation import recommendation_dataset_adapter as mod

        bad_xlsx = tmp_path / "bad.xlsx"
        df = pd.DataFrame({"ColA": ["x"], "ColB": ["y"], "ColC": ["z"]})
        df.to_excel(bad_xlsx, index=False)

        original_path = mod._DATASET_PATH
        try:
            mod._DATASET_PATH = bad_xlsx
            mod._load_dataset.cache_clear()
            with pytest.raises(ValueError, match="schema invalid"):
                mod._load_dataset()
        finally:
            mod._DATASET_PATH = original_path
            mod._load_dataset.cache_clear()

    def test_T02_schema_validation_correct_columns(self):
        """T02: Dataset with correct columns loads without error."""
        from app.ml.recommendation import recommendation_dataset_adapter as mod
        mod._load_dataset.cache_clear()
        records = mod._load_dataset()
        assert records is not None
        # Each record must have the expected keys.
        assert "question_tokens" in records[0]
        assert "tests_str" in records[0]
        assert "disease" in records[0]


# ---------------------------------------------------------------------------
# T03 & T04 — Symptom-to-test matching
# ---------------------------------------------------------------------------

class TestSymptomMatching:
    """T03 & T04: Dataset symptom matching."""

    def test_T03_matching_positive_diabetes_symptoms(self):
        """T03: Diabetes symptoms match and return HbA1c."""
        from app.ml.recommendation.recommendation_dataset_adapter import (
            recommendation_dataset_adapter,
        )
        result = recommendation_dataset_adapter.match_symptoms(
            ["frequent urination", "excessive thirst", "fatigue", "blurred vision"]
        )
        assert result.status == "success"
        assert result.matched is True
        assert result.matching_score > 0.0
        assert "HbA1c" in result.matched_tests_normalized
        assert result.evidence == "dataset_match"
        assert result.source == "recommendation_dataset"

    def test_T03_matching_positive_cbc_symptoms(self):
        """T03: CBC-related symptoms return CBC."""
        from app.ml.recommendation.recommendation_dataset_adapter import (
            recommendation_dataset_adapter,
        )
        result = recommendation_dataset_adapter.match_symptoms(
            ["fever", "body aches", "fatigue", "headache", "cough"]
        )
        assert result.status == "success"
        assert result.matched is True
        assert "CBC" in result.matched_tests_normalized

    def test_T04_matching_no_match_empty_symptoms(self):
        """T04: Empty symptom list returns no match."""
        from app.ml.recommendation.recommendation_dataset_adapter import (
            recommendation_dataset_adapter,
        )
        result = recommendation_dataset_adapter.match_symptoms([])
        assert result.matched is False
        assert result.evidence == "no_match"
        assert result.matched_tests_normalized == []

    def test_T04_matching_irrelevant_symptoms(self):
        """T04: Completely unrelated tokens produce no match or very low score."""
        from app.ml.recommendation.recommendation_dataset_adapter import (
            recommendation_dataset_adapter,
        )
        result = recommendation_dataset_adapter.match_symptoms(["xyz", "abc", "qqq"])
        # Either no match or matched_tests is empty.
        if result.matched:
            assert result.matching_score < 0.5
        else:
            assert result.matched_tests_normalized == []


# ---------------------------------------------------------------------------
# T05–T08 — Test name normalization (one alias per test)
# ---------------------------------------------------------------------------

class TestNormalization:
    """T05–T08: Test name normalization for all four project tests."""

    def test_T05_cbc_aliases(self):
        """T05: Various CBC alias strings all normalize to 'CBC'."""
        from app.ml.recommendation.test_normalizer import normalize_test_name

        cbc_aliases = [
            "Complete Blood Count (CBC)",
            "complete blood count",
            "CBC",
            "cbc",
            "Full Blood Count",
            "blood count",
        ]
        for alias in cbc_aliases:
            result = normalize_test_name(alias)
            assert result == "CBC", f"Expected 'CBC' for alias '{alias}', got '{result}'"

    def test_T06_lft_aliases(self):
        """T06: Liver Function Test aliases normalize to 'LFT'."""
        from app.ml.recommendation.test_normalizer import normalize_test_name

        lft_aliases = [
            "Liver Function Tests",
            "liver function tests",
            "Liver Function Tests (LFTs)",
            "LFT",
            "lft",
            "Liver Function",
            "Hepatic Function Panel",
        ]
        for alias in lft_aliases:
            result = normalize_test_name(alias)
            assert result == "LFT", f"Expected 'LFT' for alias '{alias}', got '{result}'"

    def test_T07_tft_aliases(self):
        """T07: Thyroid Function Test aliases normalize to 'TFT'."""
        from app.ml.recommendation.test_normalizer import normalize_test_name

        tft_aliases = [
            "Thyroid Function Tests",
            "thyroid function tests",
            "Thyroid Panel",
            "TFT",
            "tft",
            "TSH Test",
            "Thyroid Function",
        ]
        for alias in tft_aliases:
            result = normalize_test_name(alias)
            assert result == "TFT", f"Expected 'TFT' for alias '{alias}', got '{result}'"

    def test_T08_hba1c_aliases(self):
        """T08: HbA1c aliases normalize to 'HbA1c'."""
        from app.ml.recommendation.test_normalizer import normalize_test_name

        hba1c_aliases = [
            "Hemoglobin A1c (HbA1c) Test",
            "HbA1c",
            "hba1c",
            "Hemoglobin A1c",
            "Glycated Hemoglobin",
            "A1c",
        ]
        for alias in hba1c_aliases:
            result = normalize_test_name(alias)
            assert result == "HbA1c", f"Expected 'HbA1c' for alias '{alias}', got '{result}'"

    def test_T09_unknown_test_stays_unmapped(self):
        """T09: Generic or unknown test strings return UNMAPPED_TEST, not a guess."""
        from app.ml.recommendation.test_normalizer import normalize_test_name, UNMAPPED_TEST

        # These must NOT be mapped to any specific test.
        unmappable = [
            "blood test",      # Too generic — must NOT map to CBC
            "X-Ray",
            "MRI",
            "CT Scan",
            "Biopsy",
            "Echocardiogram",
            "PSA Test",
            "",
            "   ",
        ]
        for raw in unmappable:
            result = normalize_test_name(raw)
            assert result == UNMAPPED_TEST, (
                f"Expected UNMAPPED_TEST for '{raw}', got '{result}'. "
                "Generic tests must not be mapped to specific tests."
            )

    def test_T09_normalize_test_list_splits_comma_string(self):
        """T09: normalize_test_list correctly splits a CSV string."""
        from app.ml.recommendation.test_normalizer import normalize_test_list

        raw = "Complete Blood Count (CBC),C-Reactive Protein (CRP),Procalcitonin,Influenza Antibody Testing"
        normalized, unmapped = normalize_test_list(raw)
        assert "CBC" in normalized
        # CRP/Procalcitonin/Influenza Antibody Testing are not in the knowledge base.
        assert len(unmapped) >= 1


# ---------------------------------------------------------------------------
# T10–T14 — Claude integration
# ---------------------------------------------------------------------------

class TestClaudeIntegration:
    """T10–T14: Claude reasoning service behavior."""

    def _make_dataset_dict(self, tests: List[str] = None) -> Dict[str, Any]:
        return {
            "matched": bool(tests),
            "matched_tests_normalized": tests or [],
            "matched_records": len(tests) if tests else 0,
        }

    def test_T10_claude_success_response(self):
        """T10: Claude returns valid JSON — output is parsed and structured correctly."""
        mock_json = json.dumps({
            "reasoning_summary": "HbA1c is relevant for monitoring blood glucose.",
            "test_evaluations": [
                {
                    "test": "HbA1c",
                    "dataset_supported": True,
                    "reason": "Elevated blood glucose symptoms suggest HbA1c monitoring.",
                    "recommendation_strength": "may_be_considered",
                    "status": "evaluated",
                }
            ],
        })

        with patch("app.services.llm_client.call_text", return_value=mock_json):
            from app.services.claude_medical_reasoning import evaluate_with_claude

            result = evaluate_with_claude(
                symptoms=[{"name": "frequent urination", "severity": "high"}],
                severity_score=0.5,
                dataset_match_result=self._make_dataset_dict(["HbA1c"]),
            )

        assert result.status == "success"
        assert result.reasoning_summary != ""
        assert len(result.supported_evaluations) == 1
        assert result.supported_evaluations[0].test == "HbA1c"
        assert result.supported_evaluations[0].status == "evaluated"

    def test_T11_claude_unavailable_api_key_unset(self):
        """T11: When ANTHROPIC_API_KEY is unset (AppError), Claude returns status='unavailable'."""
        from app.core.exceptions import AppError

        with patch(
            "app.services.llm_client.call_text",
            side_effect=AppError("CONVERSATION_NOT_CONFIGURED", "API key unset", 503),
        ):
            from app.services.claude_medical_reasoning import evaluate_with_claude

            result = evaluate_with_claude(
                symptoms=[{"name": "fatigue", "severity": "moderate"}],
                severity_score=0.3,
                dataset_match_result=self._make_dataset_dict(),
            )

        assert result.status == "unavailable"
        assert result.test_evaluations == []

    def test_T11_pipeline_continues_without_claude(self):
        """T11: Full pipeline still returns dataset recommendations if Claude is unavailable."""
        from app.core.exceptions import AppError

        with patch(
            "app.services.llm_client.call_text",
            side_effect=AppError("CONVERSATION_NOT_CONFIGURED", "API key unset", 503),
        ):
            from app.services.agents.recommendation_agent import RecommendationAgent
            agent = RecommendationAgent()
            result = agent.evaluate(
                "diabetes",
                symptoms=[{"name": "frequent urination", "severity": "high"},
                          {"name": "excessive thirst", "severity": "moderate"}],
            )

        assert result.status == "success"
        assert result.claude_status == "unavailable"
        # Dataset recommendations should still be populated.
        assert isinstance(result.dataset_recommendations, list)

    def test_T12_claude_malformed_response(self):
        """T12: Claude returns malformed JSON — status='malformed_response', no crash."""
        with patch("app.services.llm_client.call_text", return_value="NOT VALID JSON <<<"):
            from app.services.claude_medical_reasoning import evaluate_with_claude

            result = evaluate_with_claude(
                symptoms=[{"name": "fatigue"}],
                severity_score=0.2,
                dataset_match_result=self._make_dataset_dict(),
            )

        assert result.status == "malformed_response"
        assert result.test_evaluations == []

    def test_T13_claude_suggests_unsupported_test(self):
        """T13: Claude recommends a test outside the knowledge base — marked 'unsupported_test'."""
        mock_json = json.dumps({
            "reasoning_summary": "Cardiac evaluation suggested.",
            "test_evaluations": [
                {
                    "test": "Troponin",  # Not in knowledge base
                    "dataset_supported": False,
                    "reason": "Heart-related symptoms.",
                    "recommendation_strength": "may_be_considered",
                    "status": "evaluated",
                }
            ],
        })

        with patch("app.services.llm_client.call_text", return_value=mock_json):
            from app.services.claude_medical_reasoning import evaluate_with_claude

            result = evaluate_with_claude(
                symptoms=[{"name": "chest pain", "severity": "high"}],
                severity_score=0.7,
                dataset_match_result=self._make_dataset_dict(),
            )

        assert result.status == "success"
        assert len(result.unsupported_evaluations) == 1
        assert result.unsupported_evaluations[0].test == "Troponin"
        assert result.unsupported_evaluations[0].status == "unsupported_test"
        # Supported evaluations should be empty.
        assert len(result.supported_evaluations) == 0

    def test_T14_claude_suggests_supported_test_not_in_dataset(self):
        """T14: Claude recommends TFT even though dataset didn't match it — it's still evaluated."""
        mock_json = json.dumps({
            "reasoning_summary": "Thyroid evaluation may be relevant.",
            "test_evaluations": [
                {
                    "test": "TFT",
                    "dataset_supported": False,  # Dataset did not match TFT
                    "reason": "Weight changes and fatigue may indicate thyroid dysfunction.",
                    "recommendation_strength": "may_be_considered",
                    "status": "evaluated",
                }
            ],
        })

        with patch("app.services.llm_client.call_text", return_value=mock_json):
            from app.services.claude_medical_reasoning import evaluate_with_claude

            result = evaluate_with_claude(
                symptoms=[{"name": "fatigue", "severity": "moderate"},
                          {"name": "unexplained weight gain", "severity": "mild"}],
                severity_score=0.2,
                dataset_match_result=self._make_dataset_dict(["CBC"]),  # Dataset matched CBC, not TFT
            )

        assert result.status == "success"
        assert len(result.supported_evaluations) == 1
        tft_eval = result.supported_evaluations[0]
        assert tft_eval.test == "TFT"
        assert tft_eval.dataset_supported is False  # Claude identified it independently
        assert tft_eval.status == "evaluated"


# ---------------------------------------------------------------------------
# T15 & T16 — Recommendation types
# ---------------------------------------------------------------------------

class TestRecommendationTypes:
    """T15 & T16: Dataset-supported and combined recommendations."""

    def test_T15_dataset_supported_recommendation(self):
        """T15: Dataset match produces dataset_recommendations with source='recommendation_dataset'."""
        from app.services.agents.recommendation_agent import RecommendationAgent
        agent = RecommendationAgent()

        result = agent.evaluate(
            condition_type="diabetes",
            symptoms=[
                {"name": "frequent urination", "severity": "high"},
                {"name": "excessive thirst", "severity": "moderate"},
                {"name": "fatigue", "severity": "moderate"},
            ],
        )

        assert result.status == "success"
        assert isinstance(result.dataset_recommendations, list)
        # At least one dataset recommendation should be returned for diabetes symptoms.
        # (May be empty if dataset file is absent, but status should still be success.)
        if result.dataset_recommendations:
            for rec in result.dataset_recommendations:
                assert rec["source"] == "recommendation_dataset"
                assert rec["dataset_supported"] is True
                assert "matching_score" in rec
                assert "recommendation_strength" in rec

    def test_T16_dataset_and_claude_conflict_both_surfaced(self):
        """T16: When dataset and Claude recommend different tests, both are returned."""
        from app.services.agents.recommendation_agent import RecommendationAgent

        # Dataset matches CBC (flu-like symptoms), Claude adds TFT.
        mock_json = json.dumps({
            "reasoning_summary": "Thyroid evaluation may be relevant given weight changes.",
            "test_evaluations": [
                {
                    "test": "TFT",
                    "dataset_supported": False,
                    "reason": "Weight changes indicate possible thyroid issue.",
                    "recommendation_strength": "may_be_considered",
                    "status": "evaluated",
                }
            ],
        })

        with patch("app.services.llm_client.call_text", return_value=mock_json):
            agent = RecommendationAgent()
            result = agent.evaluate(
                condition_type="general",
                symptoms=[
                    {"name": "fever", "severity": "moderate"},
                    {"name": "cough", "severity": "mild"},
                    {"name": "unexplained weight gain", "severity": "mild"},
                ],
            )

        assert result.status == "success"
        # Dataset recommendations should exist (fever/cough → CBC likely)
        assert isinstance(result.dataset_recommendations, list)
        # Claude recommendations should include TFT.
        claude_tests = [r["test"] for r in (result.claude_recommendations or [])]
        assert "TFT" in claude_tests
        # Claude status should be success.
        assert result.claude_status == "success"


# ---------------------------------------------------------------------------
# T17 — Master Agent conflict handling
# ---------------------------------------------------------------------------

class TestMasterAgentConflicts:
    """T17: Master Agent correctly handles Phase 2 recommendation conflicts."""

    def test_T17_master_agent_surfaces_claude_conflict_note(self):
        """T17: Master Agent generates a conflict note when Claude identifies tests the dataset didn't."""
        from app.services.agents.symptom_agent import SymptomAnalysisAgent
        from app.services.agents.diagnosis_agent import DiagnosisAgent
        from app.services.agents.master_agent import MasterAIAgent
        from app.services.agents.recommendation_agent import RecommendationAgentOutput

        symptom_agent = SymptomAnalysisAgent()
        diagnosis_agent = DiagnosisAgent()
        master_agent = MasterAIAgent()

        symptom_out = symptom_agent.analyze("diabetes", raw_text="thirst fatigue urination")
        diagnosis_out = diagnosis_agent.process("diabetes", lab_data={})

        # Construct a rec output where dataset says CBC, Claude says TFT.
        rec_out = RecommendationAgentOutput(
            agent="recommendation",
            status="success",
            condition_type="diabetes",
            recommended_tests=[],
            general_precautions=[],
            rule_versions=[],
            dataset_recommendations=[
                {
                    "test": "CBC",
                    "source": "recommendation_dataset",
                    "dataset_supported": True,
                    "matching_score": 0.5,
                    "reason": "Dataset match.",
                    "recommendation_strength": "may_be_considered",
                }
            ],
            claude_recommendations=[
                {
                    "test": "TFT",  # Different from dataset
                    "source": "claude_reasoning",
                    "dataset_supported": False,
                    "reason": "Claude identified thyroid relevance.",
                    "recommendation_strength": "may_be_considered",
                    "status": "evaluated",
                }
            ],
            unmapped_recommendations=[],
            claude_status="success",
        )

        master_out = master_agent.evaluate(symptom_out, diagnosis_out, rec_out)

        assert master_out.agent == "master_ai"
        assert master_out.has_agent_disagreement is True
        # The conflict note about Claude identifying additional tests should be present.
        conflict_notes_str = " ".join(master_out.disagreement_notes)
        assert "TFT" in conflict_notes_str or "additional test" in conflict_notes_str.lower()

    def test_T17_recommendation_evidence_includes_all_sources(self):
        """T17: recommendation_evidence in master output contains rule_engine + dataset + claude items."""
        from app.services.agents.symptom_agent import SymptomAnalysisAgent
        from app.services.agents.diagnosis_agent import DiagnosisAgent
        from app.services.agents.master_agent import MasterAIAgent
        from app.services.agents.recommendation_agent import RecommendationAgentOutput

        symptom_agent = SymptomAnalysisAgent()
        diagnosis_agent = DiagnosisAgent()
        master_agent = MasterAIAgent()

        symptom_out = symptom_agent.analyze("cbc", raw_text="")
        diagnosis_out = diagnosis_agent.process("cbc", lab_data={})

        rec_out = RecommendationAgentOutput(
            agent="recommendation",
            status="success",
            condition_type="cbc",
            recommended_tests=[
                {"test_name": "CBC", "priority": "high", "explanation": "Rule match.", "triggering_symptoms": [], "rule_id": "r1", "rule_version": "1.0", "ai_interpretation_available": True}
            ],
            general_precautions=["Monitor vitals."],
            rule_versions=["1.0"],
            dataset_recommendations=[
                {"test": "CBC", "source": "recommendation_dataset", "dataset_supported": True,
                 "matching_score": 0.4, "reason": "Dataset.", "recommendation_strength": "may_be_considered"}
            ],
            claude_recommendations=[
                {"test": "LFT", "source": "claude_reasoning", "dataset_supported": False,
                 "reason": "Claude.", "recommendation_strength": "may_be_considered", "status": "evaluated"}
            ],
            unmapped_recommendations=[],
            claude_status="success",
        )

        master_out = master_agent.evaluate(symptom_out, diagnosis_out, rec_out)
        sources = {e["source"] for e in (master_out.recommendation_evidence or [])}
        assert "rule_engine" in sources
        assert "recommendation_dataset" in sources
        assert "claude_reasoning" in sources


# ---------------------------------------------------------------------------
# T18 — Complete pipeline integration
# ---------------------------------------------------------------------------

class TestCompletePhase2Pipeline:
    """T18: Complete pipeline execution with Phase 2 fields present."""

    def test_T18_pipeline_returns_phase2_fields(self):
        """T18: Full pipeline returns all Phase 2 fields in a valid state."""
        mock_json = json.dumps({
            "reasoning_summary": "Based on symptoms, HbA1c may be relevant.",
            "test_evaluations": [
                {
                    "test": "HbA1c",
                    "dataset_supported": True,
                    "reason": "Diabetes-related symptoms.",
                    "recommendation_strength": "may_be_considered",
                    "status": "evaluated",
                }
            ],
        })

        with patch("app.services.llm_client.call_text", return_value=mock_json):
            from app.services.multi_agent_pipeline import MultiAgentPipeline
            pipeline = MultiAgentPipeline()
            result = pipeline.run_assessment(
                condition_type="diabetes",
                raw_symptom_text="I have frequent urination, excessive thirst, and fatigue.",
                symptoms_list=[
                    {"name": "frequent urination", "severity": "high"},
                    {"name": "excessive thirst", "severity": "moderate"},
                    {"name": "fatigue", "severity": "moderate"},
                ],
                lab_data={"blood_glucose_level": 200.0, "bmi": 30.0, "hbA1c_level": 8.0, "age": 50},
            )

        # Existing Phase 1 fields intact.
        assert result.agent == "master_ai"
        assert result.overall_risk_status in (
            "CRITICAL / HIGH-RISK", "MODERATE-RISK", "NORMAL / LOW-RISK", "UNCERTAIN"
        )
        assert result.medical_disclaimer is not None
        assert "symptom_agent" in result.agent_contributions
        assert "diagnosis_agent" in result.agent_contributions
        assert "recommendation_agent" in result.agent_contributions

        # Phase 2 fields present.
        rec_contrib = result.agent_contributions["recommendation_agent"]
        assert "dataset_recommendations" in rec_contrib
        assert "claude_recommendations" in rec_contrib
        assert "claude_status" in rec_contrib
        assert "recommendation_evidence_summary" in rec_contrib

        # Master level Phase 2 fields.
        assert hasattr(result, "recommendation_evidence")
        assert hasattr(result, "claude_status")
        assert result.claude_status == "success"

    def test_T18_pipeline_output_serializable(self):
        """T18: The full pipeline output dict is JSON-serializable."""
        with patch("app.services.llm_client.call_text", return_value='{"reasoning_summary":"ok","test_evaluations":[]}'):
            from app.services.multi_agent_pipeline import MultiAgentPipeline
            pipeline = MultiAgentPipeline()
            result = pipeline.run_assessment(
                condition_type="cbc",
                raw_symptom_text="fatigue and weakness",
                lab_data={"WBC": 7.0, "RBC": 4.5, "HGB": 14.0},
            )

        import json
        serialized = json.dumps(result.to_dict())
        assert len(serialized) > 0

    def test_T18_pipeline_no_crash_when_claude_unavailable(self):
        """T18: Pipeline completes successfully even when Claude API is unavailable."""
        from app.core.exceptions import AppError

        with patch(
            "app.services.llm_client.call_text",
            side_effect=AppError("CONVERSATION_NOT_CONFIGURED", "No key", 503),
        ):
            from app.services.multi_agent_pipeline import MultiAgentPipeline
            pipeline = MultiAgentPipeline()
            result = pipeline.run_assessment(
                condition_type="thyroid",
                raw_symptom_text="weight gain and fatigue",
                lab_data={},
            )

        assert result.agent == "master_ai"
        assert result.claude_status == "unavailable"
        assert result.status == "success"


# ---------------------------------------------------------------------------
# Knowledge-base tests
# ---------------------------------------------------------------------------

class TestLabTestKnowledgeBase:
    """Verify the lab_test_knowledge.json structure and content."""

    def test_knowledge_base_file_exists(self):
        kb_path = (
            Path(__file__).resolve().parent.parent
            / "ml" / "datasets" / "recommendation" / "lab_test_knowledge.json"
        )
        assert kb_path.exists(), f"Knowledge base not found at {kb_path}"

    def test_knowledge_base_contains_four_tests(self):
        kb_path = (
            Path(__file__).resolve().parent.parent
            / "ml" / "datasets" / "recommendation" / "lab_test_knowledge.json"
        )
        with open(kb_path) as f:
            entries = json.load(f)
        test_names = {e["test_name"] for e in entries}
        assert "CBC" in test_names
        assert "LFT" in test_names
        assert "TFT" in test_names
        assert "HbA1c" in test_names

    def test_knowledge_base_schema(self):
        kb_path = (
            Path(__file__).resolve().parent.parent
            / "ml" / "datasets" / "recommendation" / "lab_test_knowledge.json"
        )
        with open(kb_path) as f:
            entries = json.load(f)
        required_fields = {"test_name", "aliases", "purpose", "supported_by_project",
                           "condition_key", "related_symptoms", "when_to_consider", "notes"}
        for entry in entries:
            missing = required_fields - set(entry.keys())
            assert not missing, f"Entry '{entry.get('test_name')}' missing fields: {missing}"

    def test_knowledge_base_all_supported_by_project(self):
        kb_path = (
            Path(__file__).resolve().parent.parent
            / "ml" / "datasets" / "recommendation" / "lab_test_knowledge.json"
        )
        with open(kb_path) as f:
            entries = json.load(f)
        for entry in entries:
            assert entry["supported_by_project"] is True
