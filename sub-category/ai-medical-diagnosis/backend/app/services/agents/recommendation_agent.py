"""Recommendation Agent.

Uses available symptom and clinical data to evaluate diagnostic rule sets,
recommend necessary clinical tests, and assemble initial supportive precautions.
"""
from dataclasses import dataclass
from typing import Any, Dict, List, Optional
from app.services import rule_engine_service, test_catalog_service


@dataclass
class RecommendationAgentOutput:
    recommended_tests: List[Dict[str, Any]]
    general_precautions: List[str]
    rule_versions: List[str]
    recommendation_summary: str


class RecommendationAgent:
    """Agent 3: Recommendation Agent."""

    def evaluate(self, condition_type: str, symptoms: List[Dict[str, Any]]) -> RecommendationAgentOutput:
        # 1. Map symptoms for rule engine
        symptom_names = [s["name"] for s in symptoms if "name" in s]
        
        # 2. Evaluate clinical rules via rule_engine_service
        raw_recommendations = rule_engine_service.evaluate_rules(set(symptom_names), condition_type)
        
        recommended_tests = []
        rule_versions = set()
        for r in raw_recommendations:
            rule_versions.add(r.rule_version)
            ai_interpretable = test_catalog_service.is_ai_interpretable(condition_type, r.test_name)
            recommended_tests.append({
                "rule_id": r.rule_id,
                "rule_version": r.rule_version,
                "test_name": r.test_name,
                "priority": r.priority,
                "explanation": r.explanation,
                "triggering_symptoms": r.triggering_symptoms,
                "ai_interpretation_available": ai_interpretable,
            })

        # 3. Assemble general precautions based on condition
        precautions = self._get_condition_precautions(condition_type)

        # 4. Narrative summary
        if recommended_tests:
            test_names = [t["test_name"] for t in recommended_tests]
            summary = f"Rule engine recommends {len(recommended_tests)} diagnostic test(s): " + ", ".join(test_names) + "."
        else:
            summary = "No specific diagnostic tests required based on current symptoms."

        return RecommendationAgentOutput(
            recommended_tests=recommended_tests,
            general_precautions=precautions,
            rule_versions=list(rule_versions),
            recommendation_summary=summary,
        )

    def _get_condition_precautions(self, condition_type: str) -> List[str]:
        base_precautions = [
            "Monitor body temperature, blood pressure, and key vitals regularly.",
            "Stay well-hydrated and maintain a balanced diet.",
            "Rest adequately and avoid strenuous physical overexertion."
        ]
        
        condition_specific = {
            "diabetes": [
                "Track fasting and post-prandial blood glucose levels as advised.",
                "Maintain a low-glycemic, fiber-rich diet and limit refined sugars.",
                "Inspect feet daily for cuts or sores and stay physically active."
            ],
            "cbc": [
                "Avoid contact with individuals suffering from contagious infections if immune status is low.",
                "Report sudden severe fatigue, bruising, or unusual bleeding promptly.",
                "Ensure sufficient intake of iron, folate, and essential micronutrients."
            ],
            "liver": [
                "Strictly avoid alcohol consumption and hepatotoxic substances.",
                "Limit intake of high-fat, heavily processed, or fried foods.",
                "Consult a physician before taking any new over-the-counter medications or supplements."
            ],
            "thyroid": [
                "Maintain regular sleeping schedules and manage daily stress levels.",
                "Ensure adequate iodine intake as recommended by your physician.",
                "Monitor for unexpected weight changes, heart palpitations, or severe temperature sensitivity."
            ]
        }
        
        return base_precautions + condition_specific.get(condition_type.lower(), [])
