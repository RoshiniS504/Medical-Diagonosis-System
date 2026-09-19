"""Symptom Analysis Agent.

Analyzes the patient's reported symptoms, severity, duration, and clinical history.
Detects deterministic emergency patterns and computes symptom risk indicators.
"""
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from app.services import rule_engine_service, symptom_service


@dataclass
class SymptomAgentOutput:
    condition_type: str
    normalized_symptoms: List[Dict[str, Any]]
    emergency_warning: Optional[rule_engine_service.EmergencyWarning]
    has_emergency: bool
    symptom_summary: str
    severity_score: float  # Normalized 0.0 - 1.0


class SymptomAnalysisAgent:
    """Agent 1: Symptom Analysis Agent."""

    def analyze(self, condition_type: str, raw_text: str, symptoms_list: Optional[List[Dict[str, Any]]] = None) -> SymptomAgentOutput:
        # 1. Normalize symptom text / list
        normalized = symptom_service.normalize_text(raw_text or "", condition_type)
        
        # Merge explicitly provided structured symptoms if any
        parsed_symptoms = []
        severity_by_name: Dict[str, Optional[str]] = {}
        
        for item in normalized:
            severity_by_name[item.name] = item.severity
            parsed_symptoms.append({
                "name": item.name,
                "severity": item.severity,
                "duration": item.duration,
                "category": item.category,
                "source": "text_analysis",
            })
            
        if symptoms_list:
            for s in symptoms_list:
                s_name = s.get("name", "Unknown")
                s_sev = s.get("severity")
                if s_name not in severity_by_name:
                    severity_by_name[s_name] = s_sev
                    parsed_symptoms.append({
                        "name": s_name,
                        "severity": s_sev,
                        "duration": s.get("duration"),
                        "category": s.get("category"),
                        "source": s.get("source", "user"),
                    })

        # 2. Check for emergency warning patterns
        emergency = rule_engine_service.check_emergency(severity_by_name)
        has_emergency = emergency is not None

        # 3. Calculate heuristic severity score
        high_sev_count = sum(1 for sev in severity_by_name.values() if sev == "high")
        mod_sev_count = sum(1 for sev in severity_by_name.values() if sev == "moderate")
        total_symptoms = len(severity_by_name)
        
        if total_symptoms == 0:
            severity_score = 0.0
        else:
            severity_score = min(1.0, (high_sev_count * 0.4 + mod_sev_count * 0.2 + total_symptoms * 0.1))

        # 4. Formulate summary text
        if parsed_symptoms:
            summary_parts = [f"{s['name']} (severity: {s.get('severity', 'unspecified')})" for s in parsed_symptoms]
            summary = f"Reported {len(parsed_symptoms)} symptoms: " + ", ".join(summary_parts) + "."
        else:
            summary = "No specific symptoms reported."

        if has_emergency:
            summary += f" EMERGENCY ALERT DETECTED: {emergency.message}"

        return SymptomAgentOutput(
            condition_type=condition_type,
            normalized_symptoms=parsed_symptoms,
            emergency_warning=emergency,
            has_emergency=has_emergency,
            symptom_summary=summary,
            severity_score=severity_score,
        )
