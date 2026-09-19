"""Free-text/voice-confirmed symptom capture and normalization (master
prompt §13-14, FR-005/006/007).

Normalization is a small, versioned, phrase-matching lookup against
app/rules/{condition_type}/symptom_synonyms.json — deliberately not an
ML/LLM inference, so every mapping from raw text to a structured symptom is
auditable and never asserts anything beyond what's literally present in the
text. Voice input is handled entirely on the frontend (Web Speech API
transcribes to text, the patient reviews/edits it, then it's submitted
through this same path tagged `source="voice"`) — there is no separate
backend voice endpoint.

Every condition_type (diabetes, liver, thyroid, cbc) has its own config
file under app/rules/.
"""
import json
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.models.symptom import Symptom, VisitSymptom
from app.models.visit import Visit

_RULES_DIR = Path(__file__).resolve().parent.parent / "rules"

_SEVERITY_KEYWORDS = ["mild", "moderate", "severe"]
_DURATION_PATTERN = re.compile(r"(\d+)\s*(hour|hours|day|days|week|weeks|month|months)", re.IGNORECASE)


@dataclass
class NormalizedSymptom:
    name: str
    category: str | None
    duration: str | None
    severity: str | None
    matched_phrase: str


@lru_cache
def _load_synonym_config(condition_type: str) -> dict:
    path = _RULES_DIR / condition_type / "symptom_synonyms.json"
    if not path.exists():
        raise AppError(
            "CONDITION_NOT_YET_SUPPORTED",
            f"Symptom capture for '{condition_type}' is not implemented yet.",
            501,
        )
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _extract_duration(lowered_text: str) -> str | None:
    match = _DURATION_PATTERN.search(lowered_text)
    if not match:
        return None
    return f"{match.group(1)} {match.group(2)}"


def _extract_severity(lowered_text: str) -> str | None:
    for keyword in _SEVERITY_KEYWORDS:
        if keyword in lowered_text:
            return keyword
    return None


def normalize_text(raw_text: str, condition_type: str) -> list[NormalizedSymptom]:
    """Deterministic phrase matching only (see module docstring). One
    extracted duration/severity (if present anywhere in the submitted text)
    is applied to every symptom found in that same submission — a known
    simplification for a single free-text entry, not a claim of precise
    per-symptom association. Documented here rather than silently assumed
    to be more precise than it is."""
    lowered = raw_text.lower()
    duration = _extract_duration(lowered)
    severity = _extract_severity(lowered)

    found: list[NormalizedSymptom] = []
    seen_names: set[str] = set()

    for entry in _load_synonym_config(condition_type)["symptoms"]:
        name = entry["name"]
        if name in seen_names:
            continue
        for phrase in entry["phrases"]:
            if phrase.lower() in lowered:
                found.append(
                    NormalizedSymptom(
                        name=name,
                        category=entry.get("category"),
                        duration=duration,
                        severity=severity,
                        matched_phrase=phrase,
                    )
                )
                seen_names.add(name)
                break

    return found


def _get_or_create_symptom(db: Session, name: str, category: str | None) -> Symptom:
    symptom = db.query(Symptom).filter(Symptom.name == name).first()
    if symptom is None:
        symptom = Symptom(name=name, category=category)
        db.add(symptom)
        db.flush()
    return symptom


def save_symptoms(db: Session, visit: Visit, normalized: list[NormalizedSymptom], source: str) -> list[VisitSymptom]:
    saved: list[VisitSymptom] = []
    try:
        for item in normalized:
            symptom = _get_or_create_symptom(db, item.name, item.category)
            visit_symptom = VisitSymptom(
                visit_id=visit.id,
                symptom_id=symptom.id,
                duration=item.duration,
                severity=item.severity,
                source=source,
            )
            db.add(visit_symptom)
            saved.append(visit_symptom)
        db.commit()
    except Exception:
        db.rollback()
        raise

    for visit_symptom in saved:
        db.refresh(visit_symptom)
    return saved


def get_structured_symptoms_for_visit(db: Session, visit: Visit) -> list[VisitSymptom]:
    return (
        db.query(VisitSymptom)
        .filter(VisitSymptom.visit_id == visit.id)
        .order_by(VisitSymptom.recorded_at)
        .all()
    )
