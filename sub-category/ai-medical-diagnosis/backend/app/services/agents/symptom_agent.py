"""Symptom Analysis Agent (Agent 1).

Analyzes the patient's reported symptoms, severity, duration, and clinical history.
Detects deterministic emergency patterns and computes symptom risk indicators.
"""
from dataclasses import dataclass, asdict
from typing import Any, Dict, List, Optional
from app.services import rule_engine_service, symptom_service


@dataclass
class SymptomAgentOutput:
    agent: str = "symptom_analysis"
    status: str = "success"  # "success" or "no_symptoms"
    condition_type: str = "general"
    normalized_symptoms: List[Dict[str, Any]] = None
    emergency_warning: Optional[Dict[str, Any]] = None
    has_emergency: bool = False
    severity_score: float = 0.0  # 0.0 to 1.0
    symptom_summary: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "agent": self.agent,
            "status": self.status,
            "condition_type": self.condition_type,
            "normalized_symptoms": self.normalized_symptoms or [],
            "emergency_warning": self.emergency_warning,
            "has_emergency": self.has_emergency,
            "severity_score": round(self.severity_score, 2),
            "symptom_summary": self.symptom_summary,
        }


class SymptomAnalysisAgent:
    """Agent 1: Symptom Analysis Agent."""

    def analyze(
        self, condition_type: str, raw_text: Optional[str] = None, symptoms_list: Optional[List[Dict[str, Any]]] = None
    ) -> SymptomAgentOutput:
        raw_str = (raw_text or "").strip()
        
        # 1. Normalize symptom text via symptom_service if supported
        normalized = []
        try:
            normalized = symptom_service.normalize_text(raw_str, condition_type)
        except Exception:
            # Fallback if condition_type is not yet in synonym config
            normalized = []

        parsed_symptoms: List[Dict[str, Any]] = []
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
                if not isinstance(s, dict):
                    continue
                s_name = s.get("name")
                if not s_name or not isinstance(s_name, str):
                    continue
                s_name_clean = s_name.strip()
                s_sev = s.get("severity")
                if s_name_clean not in severity_by_name:
                    severity_by_name[s_name_clean] = s_sev
                    parsed_symptoms.append({
                        "name": s_name_clean,
                        "severity": s_sev,
                        "duration": s.get("duration"),
                        "category": s.get("category"),
                        "source": s.get("source", "user"),
                    })

        # 2. Check for emergency warning patterns (deterministic rule scan)
        emergency_warning_dict = None
        emergency = rule_engine_service.check_emergency(severity_by_name)
        has_emergency = emergency is not None
        if emergency:
            emergency_warning_dict = {
                "pattern_id": emergency.pattern_id,
                "symptom": emergency.symptom,
                "message": emergency.message,
            }

        # 3. Calculate heuristic severity score
        high_sev_count = sum(1 for sev in severity_by_name.values() if sev == "high")
        mod_sev_count = sum(1 for sev in severity_by_name.values() if sev == "moderate")
        total_symptoms = len(severity_by_name)

        if total_symptoms == 0:
            severity_score = 0.0
            status_str = "no_symptoms"
        else:
            status_str = "success"
            severity_score = min(1.0, (high_sev_count * 0.4 + mod_sev_count * 0.2 + total_symptoms * 0.1))

        # 4. Formulate summary text
        if parsed_symptoms:
            summary_parts = [f"{s['name']} (severity: {s.get('severity') or 'unspecified'})" for s in parsed_symptoms]
            summary = f"Reported {len(parsed_symptoms)} symptom(s): " + ", ".join(summary_parts) + "."
        else:
            summary = "No specific symptoms reported."

        if has_emergency and emergency:
            summary += f" EMERGENCY ALERT: {emergency.message}"

        return SymptomAgentOutput(
            agent="symptom_analysis",
            status=status_str,
            condition_type=condition_type,
            normalized_symptoms=parsed_symptoms,
            emergency_warning=emergency_warning_dict,
            has_emergency=has_emergency,
            severity_score=severity_score,
            symptom_summary=summary,
        )
