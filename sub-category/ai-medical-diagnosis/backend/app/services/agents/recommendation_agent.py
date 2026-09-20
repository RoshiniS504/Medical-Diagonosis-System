"""Recommendation Agent (Agent 3).

Uses available symptom and clinical data to evaluate diagnostic rule sets,
recommend necessary clinical tests, and assemble initial supportive precautions.

Phase 2 additions (additive — no existing behaviour removed):
- Level 1: Recommendation dataset matching via RecommendationDatasetAdapter.
- Level 2: Claude reasoning/evaluation via claude_medical_reasoning service.
- New fields on RecommendationAgentOutput: dataset_recommendations,
  claude_recommendations, unmapped_recommendations, claude_status,
  recommendation_evidence_summary.
- evaluate() now accepts an optional diagnosis_context dict so the Claude
  layer can be given Diagnosis Agent findings for richer evaluation.
- The existing rule-engine path (rule_engine_service.evaluate_rules) is
  unchanged and still executed as the baseline.
"""
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from app.services import rule_engine_service, test_catalog_service


@dataclass
class RecommendationAgentOutput:
    agent: str = "recommendation"
    status: str = "success"
    condition_type: str = "general"
    # ── Existing fields (unchanged) ─────────────────────────────────────────
    recommended_tests: List[Dict[str, Any]] = None        # Rule-engine results
    general_precautions: List[str] = None
    rule_versions: List[str] = None
    recommendation_summary: str = ""
    # ── Phase 2 fields ──────────────────────────────────────────────────────
    dataset_recommendations: List[Dict[str, Any]] = None  # Level 1
    claude_recommendations: List[Dict[str, Any]] = None   # Level 2
    unmapped_recommendations: List[str] = None            # Tests that could not be mapped
    claude_status: str = "not_invoked"                    # "success"|"unavailable"|"malformed_response"|"not_invoked"|"error"
    recommendation_evidence_summary: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "agent": self.agent,
            "status": self.status,
            "condition_type": self.condition_type,
            "recommended_tests": self.recommended_tests or [],
            "general_precautions": self.general_precautions or [],
            "rule_versions": self.rule_versions or [],
            "recommendation_summary": self.recommendation_summary,
            # Phase 2
            "dataset_recommendations": self.dataset_recommendations or [],
            "claude_recommendations": self.claude_recommendations or [],
            "unmapped_recommendations": self.unmapped_recommendations or [],
            "claude_status": self.claude_status,
            "recommendation_evidence_summary": self.recommendation_evidence_summary,
        }


class RecommendationAgent:
    """Agent 3: Recommendation Agent — two-level recommendation engine."""

    def evaluate(
        self,
        condition_type: str,
        symptoms: List[Dict[str, Any]],
        diagnosis_context: Optional[Dict[str, Any]] = None,  # Phase 2 — optional
    ) -> RecommendationAgentOutput:
        """Evaluate recommendations using rule engine, dataset, and Claude.

        Args:
            condition_type: Condition key (e.g. "diabetes", "cbc").
            symptoms:        Normalized symptom dicts from SymptomAgentOutput.
            diagnosis_context: Optional to_dict() of DiagnosisAgentOutput.

        Returns:
            RecommendationAgentOutput with all recommendation layers populated.
        """
        symptom_names = []
        if isinstance(symptoms, list):
            for s in symptoms:
                if isinstance(s, dict) and "name" in s and s["name"]:
                    symptom_names.append(s["name"])

        # ── 1. Rule-engine path (existing, unchanged) ──────────────────────
        raw_recommendations = []
        try:
            raw_recommendations = rule_engine_service.evaluate_rules(
                set(symptom_names), condition_type
            )
        except Exception:
            raw_recommendations = []

        recommended_tests = []
        rule_versions: set = set()
        for r in raw_recommendations:
            rule_versions.add(r.rule_version)
            ai_interpretable = test_catalog_service.is_ai_interpretable(
                condition_type, r.test_name
            )
            recommended_tests.append(
                {
                    "rule_id": r.rule_id,
                    "rule_version": r.rule_version,
                    "test_name": r.test_name,
                    "priority": r.priority,
                    "explanation": r.explanation,
                    "triggering_symptoms": r.triggering_symptoms,
                    "ai_interpretation_available": ai_interpretable,
                }
            )

        # ── 2. Level 1 — Dataset-based recommendations ─────────────────────
        dataset_recommendations: List[Dict[str, Any]] = []
        unmapped_recommendations: List[str] = []
        dataset_match_dict: Dict[str, Any] = {}

        try:
            from app.ml.recommendation.recommendation_dataset_adapter import (
                recommendation_dataset_adapter,
            )

            dataset_result = recommendation_dataset_adapter.match_symptoms(symptom_names)
            dataset_match_dict = dataset_result.to_dict()

            if dataset_result.matched:
                for test_key in dataset_result.matched_tests_normalized:
                    dataset_recommendations.append(
                        {
                            "test": test_key,
                            "source": "recommendation_dataset",
                            "dataset_supported": True,
                            "matching_score": round(dataset_result.matching_score, 4),
                            "reason": (
                                f"Matched {dataset_result.matched_records} record(s) in the "
                                f"recommendation dataset (Jaccard score={dataset_result.matching_score:.2f}). "
                                f"Associated disease(s): {', '.join(dataset_result.matched_diseases[:3])}."
                            ),
                            "recommendation_strength": "may_be_considered",
                        }
                    )
                unmapped_recommendations = dataset_result.unmapped_tests

        except Exception as exc:
            import logging
            logging.getLogger(__name__).warning(
                "Recommendation dataset adapter error: %s", exc
            )

        # ── 3. Level 2 — Claude reasoning ──────────────────────────────────
        claude_recommendations: List[Dict[str, Any]] = []
        claude_status = "not_invoked"

        try:
            from app.services.claude_medical_reasoning import evaluate_with_claude

            # Derive severity score from symptom list heuristically for Claude context.
            high_count = sum(
                1 for s in symptoms if isinstance(s, dict) and s.get("severity") == "high"
            )
            mod_count = sum(
                1 for s in symptoms if isinstance(s, dict) and s.get("severity") == "moderate"
            )
            total = len(symptoms)
            severity_score = min(1.0, (high_count * 0.4 + mod_count * 0.2 + total * 0.1)) if total > 0 else 0.0

            claude_output = evaluate_with_claude(
                symptoms=symptoms,
                severity_score=severity_score,
                dataset_match_result=dataset_match_dict,
                diagnosis_context=diagnosis_context,
            )
            claude_status = claude_output.status

            if claude_output.status == "success":
                # Only include evaluations with meaningful recommendation strength.
                for eval_item in claude_output.supported_evaluations:
                    if eval_item.recommendation_strength != "insufficient_evidence":
                        claude_recommendations.append(
                            {
                                "test": eval_item.test,
                                "source": "claude_reasoning",
                                "dataset_supported": eval_item.dataset_supported,
                                "reason": eval_item.reason,
                                "recommendation_strength": eval_item.recommendation_strength,
                                "status": eval_item.status,
                            }
                        )
                # Append unsupported-test entries for transparency.
                for eval_item in claude_output.unsupported_evaluations:
                    claude_recommendations.append(
                        {
                            "test": eval_item.test,
                            "source": "claude_reasoning",
                            "dataset_supported": False,
                            "reason": eval_item.reason,
                            "recommendation_strength": "insufficient_evidence",
                            "status": "unsupported_test",
                        }
                    )

        except Exception as exc:
            import logging
            logging.getLogger(__name__).warning(
                "Claude reasoning layer error (pipeline continues): %s", exc
            )
            claude_status = "error"

        # ── 4. Precautions (existing, unchanged) ───────────────────────────
        precautions = self._get_condition_precautions(condition_type)

        # ── 5. Evidence summary ────────────────────────────────────────────
        parts = []
        if recommended_tests:
            parts.append(
                f"Rule engine: {len(recommended_tests)} test(s) recommended."
            )
        if dataset_recommendations:
            parts.append(
                f"Dataset: {len(dataset_recommendations)} test(s) matched "
                f"(source=recommendation_dataset)."
            )
        if claude_recommendations:
            supported_count = sum(
                1 for r in claude_recommendations if r.get("status") == "evaluated"
            )
            parts.append(
                f"Claude reasoning: {supported_count} supported test evaluation(s) "
                f"(claude_status={claude_status})."
            )
        if not parts:
            parts.append("No specific recommendations generated.")
        evidence_summary = " ".join(parts)

        # ── 6. Legacy recommendation_summary ──────────────────────────────
        all_test_names: List[str] = [t["test_name"] for t in recommended_tests]
        all_test_names += [r["test"] for r in dataset_recommendations]
        unique_tests = sorted(set(all_test_names))
        if unique_tests:
            recommendation_summary = (
                f"Recommended {len(unique_tests)} diagnostic test(s) for discussion "
                f"with a healthcare professional: {', '.join(unique_tests)}."
            )
        else:
            recommendation_summary = (
                "No specific diagnostic tests identified based on current symptom data."
            )

        return RecommendationAgentOutput(
            agent="recommendation",
            status="success",
            condition_type=condition_type,
            recommended_tests=recommended_tests,
            general_precautions=precautions,
            rule_versions=list(rule_versions),
            recommendation_summary=recommendation_summary,
            # Phase 2
            dataset_recommendations=dataset_recommendations,
            claude_recommendations=claude_recommendations,
            unmapped_recommendations=unmapped_recommendations,
            claude_status=claude_status,
            recommendation_evidence_summary=evidence_summary,
        )

    def _get_condition_precautions(self, condition_type: str) -> List[str]:
        base_precautions = [
            "Monitor body temperature, blood pressure, and key vitals regularly.",
            "Stay well-hydrated and maintain a balanced diet.",
            "Rest adequately and avoid strenuous physical overexertion.",
        ]

        condition_specific = {
            "diabetes": [
                "Track fasting and post-prandial blood glucose levels as advised.",
                "Maintain a low-glycemic, fiber-rich diet and limit refined sugars.",
                "Inspect feet daily for cuts or sores and stay physically active.",
            ],
            "cbc": [
                "Avoid contact with individuals suffering from contagious infections if immune status is low.",
                "Report sudden severe fatigue, bruising, or unusual bleeding promptly.",
                "Ensure sufficient intake of iron, folate, and essential micronutrients.",
            ],
            "liver": [
                "Strictly avoid alcohol consumption and hepatotoxic substances.",
                "Limit intake of high-fat, heavily processed, or fried foods.",
                "Consult a physician before taking any new over-the-counter medications or supplements.",
            ],
            "thyroid": [
                "Maintain regular sleeping schedules and manage daily stress levels.",
                "Ensure adequate iodine intake as recommended by your physician.",
                "Monitor for unexpected weight changes, heart palpitations, or severe temperature sensitivity.",
            ],
        }

        return base_precautions + condition_specific.get((condition_type or "").lower(), [])
