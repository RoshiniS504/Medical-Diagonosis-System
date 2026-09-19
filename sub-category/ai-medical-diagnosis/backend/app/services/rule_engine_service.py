"""Transparent, versioned, config-driven diagnostic test recommendation
engine (master prompt §15-16). The ML model never sees or influences which
tests get recommended — this is the only place that decision is made, and
every firing is fully traceable (rule id/version, the patient's symptoms
that actually matched, priority, explanation).

Also implements the emergency safety layer (§39): checked first, on every
call, before normal rules run. Emergency patterns are shared across every
condition_type (severe symptoms are condition-agnostic); the recommendation
rules themselves are per-condition (app/rules/{condition_type}/diagnostic_rules.json)
— diabetes, liver, thyroid, and cbc each have their own rule set.
"""
import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.models.test_recommendation import TestRecommendation
from app.models.visit import Visit
from app.services import visit_state
from app.services.symptom_service import get_structured_symptoms_for_visit

_RULES_DIR = Path(__file__).resolve().parent.parent / "rules"
_EMERGENCY_PATH = _RULES_DIR / "emergency_patterns.json"

_SEVERITY_RANK = {"mild": 1, "moderate": 2, "severe": 3}


@dataclass
class EmergencyWarning:
    pattern_id: str
    symptom: str
    message: str


@dataclass
class RuleFiring:
    rule_id: str
    rule_version: str
    test_name: str
    priority: str
    explanation: str
    triggering_symptoms: list[str]


@lru_cache
def _load_rules(condition_type: str) -> dict:
    path = _RULES_DIR / condition_type / "diagnostic_rules.json"
    if not path.exists():
        raise AppError(
            "CONDITION_NOT_YET_SUPPORTED",
            f"Rule-based test recommendation for '{condition_type}' is not implemented yet.",
            501,
        )
    with open(path, encoding="utf-8") as f:
        return json.load(f)


@lru_cache
def _load_emergency_patterns() -> dict:
    with open(_EMERGENCY_PATH, encoding="utf-8") as f:
        return json.load(f)


def check_emergency(severity_by_name: dict[str, str | None]) -> EmergencyWarning | None:
    """`severity_by_name` maps symptom name -> the most severe severity
    stated for it anywhere in this visit (or None if severity was never
    stated — never assumed)."""
    for pattern in _load_emergency_patterns()["patterns"]:
        severity = severity_by_name.get(pattern["symptom"])
        if severity is None:
            continue
        if _SEVERITY_RANK.get(severity, 0) >= _SEVERITY_RANK.get(pattern["min_severity"], 99):
            return EmergencyWarning(pattern_id=pattern["id"], symptom=pattern["symptom"], message=pattern["message"])
    return None


def evaluate_rules(present_names: set[str], condition_type: str) -> list[RuleFiring]:
    firings: list[RuleFiring] = []
    for rule in _load_rules(condition_type)["rules"]:
        matched = [c for c in rule["conditions"] if c in present_names]
        if matched:
            firings.append(
                RuleFiring(
                    rule_id=rule["id"],
                    rule_version=rule["version"],
                    test_name=rule["recommended_test"],
                    priority=rule["priority"],
                    explanation=rule["explanation"],
                    triggering_symptoms=matched,
                )
            )
    return firings


def generate_recommendations(db: Session, visit: Visit) -> tuple[EmergencyWarning | None, list[TestRecommendation]]:
    """Regenerates recommendations from the visit's *full current* symptom
    set (not just the latest submission), so a follow-up symptom entry
    correctly re-triggers/updates rules rather than accumulating stale rows
    from earlier submissions."""
    visit_symptoms = get_structured_symptoms_for_visit(db, visit)

    present_names = {vs.symptom.name for vs in visit_symptoms}
    severity_by_name: dict[str, str | None] = {}
    for vs in visit_symptoms:
        name = vs.symptom.name
        severity_by_name.setdefault(name, None)
        if vs.severity and _SEVERITY_RANK.get(vs.severity, 0) > _SEVERITY_RANK.get(severity_by_name[name] or "", 0):
            severity_by_name[name] = vs.severity

    emergency = check_emergency(severity_by_name)
    firings = evaluate_rules(present_names, visit.condition_type)

    records = [
        TestRecommendation(
            visit_id=visit.id,
            rule_id=f.rule_id,
            rule_version=f.rule_version,
            test_name=f.test_name,
            priority=f.priority,
            explanation=f.explanation,
            triggering_symptoms=f.triggering_symptoms,
        )
        for f in firings
    ]

    try:
        # Only replace this visit's *rule-engine* recommendations — a
        # resubmission must never delete a doctor-requested test
        # recommendation (source="doctor_requested", master prompt §43),
        # which lives outside this rule set entirely and is never
        # regenerated from symptoms.
        db.query(TestRecommendation).filter(
            TestRecommendation.visit_id == visit.id, TestRecommendation.source == "rule_engine"
        ).delete()
        db.add_all(records)

        if emergency is not None:
            visit.requires_professional_review = True

        # Symptoms recorded + rules evaluated => the next step is data
        # collection for whatever got recommended (§44, visit_state.py).
        visit_state.set_status(visit, visit_state.DATA_COLLECTION)

        db.commit()
    except Exception:
        db.rollback()
        raise

    for record in records:
        db.refresh(record)

    return emergency, records
