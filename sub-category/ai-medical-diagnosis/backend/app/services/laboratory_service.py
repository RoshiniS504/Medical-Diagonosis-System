"""Structured laboratory result entry + validation (master prompt §17).

Values are stored as text, not a numeric column, because real diagnostic
results aren't uniformly numeric (an ECG reading is categorical) — numeric
parsing/encoding into the ML feature space happens during preprocessing
(Phase 11, docs/08-ml-methodology.md), not here. Never fabricates a value: a
result with nothing submitted is recorded as validation_status="missing",
not silently dropped or invented (§17's "never fabricate laboratory
results").
"""
import json
from functools import lru_cache
from pathlib import Path

from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.models.laboratory_result import LaboratoryResult
from app.models.test_recommendation import TestRecommendation
from app.models.visit import Visit
from app.schemas.laboratory import LaboratoryResultInput
from app.services import test_catalog_service, visit_state

_RULES_DIR = Path(__file__).resolve().parent.parent / "rules"


@lru_cache
def _load_config(condition_type: str) -> dict[str, dict]:
    path = _RULES_DIR / condition_type / "lab_reference_ranges.json"
    if not path.exists():
        raise AppError(
            "CONDITION_NOT_YET_SUPPORTED",
            f"Laboratory validation for '{condition_type}' is not implemented yet.",
            501,
        )
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    return {t["test_name"]: t for t in data["tests"]}


def get_reference_config(condition_type: str) -> dict[str, dict]:
    """Public read-only accessor for a condition's lab reference-range
    config, keyed by test_name — used by `simulation_service` to describe
    plausible bounds/allowed values for its what-if sliders, without
    duplicating this file's parsing."""
    return _load_config(condition_type)


def _validate_one(entry: LaboratoryResultInput, config: dict[str, dict]) -> tuple[str, str | None, str | None]:
    """Returns (validation_status, unit, reference_range)."""
    test_config = config.get(entry.test_name)
    reference_range = test_config["reference_range"] if test_config else None
    unit = entry.unit or (test_config["unit"] if test_config else None)

    if entry.value is None or not entry.value.strip():
        return "missing", unit, reference_range

    raw = entry.value.strip()

    if test_config is None:
        # Unknown test name: no reference config to sanity-check against.
        # Accept it explicitly as "valid, unchecked" rather than silently
        # rejecting a legitimate test we simply haven't configured yet.
        return "valid", unit, reference_range

    if test_config["value_type"] == "numeric":
        try:
            numeric = float(raw)
        except ValueError:
            return "invalid", unit, reference_range
        if not (test_config["plausible_min"] <= numeric <= test_config["plausible_max"]):
            return "invalid", unit, reference_range
        return "valid", unit, reference_range

    allowed = {v.lower() for v in test_config["allowed_values"]}
    if raw.lower() not in allowed:
        return "invalid", unit, reference_range
    return "valid", unit, reference_range


def save_results(db: Session, visit: Visit, inputs: list[LaboratoryResultInput]) -> list[LaboratoryResult]:
    config = _load_config(visit.condition_type)
    records = []
    for entry in inputs:
        status, unit, reference_range = _validate_one(entry, config)
        records.append(
            LaboratoryResult(
                visit_id=visit.id,
                test_name=entry.test_name,
                value=entry.value.strip() if entry.value and entry.value.strip() else None,
                unit=unit,
                reference_range=reference_range,
                validation_status=status,
            )
        )

    try:
        db.add_all(records)
        db.flush()  # makes these new rows visible to the readiness check below, without committing yet
        ready = recommended_tests_all_valid(db, visit)
        visit_state.set_status(visit, visit_state.READY_FOR_PREDICTION if ready else visit_state.DATA_COLLECTION)
        db.commit()
    except Exception:
        db.rollback()
        raise

    for record in records:
        db.refresh(record)
    return records


def get_results_for_visit(db: Session, visit: Visit) -> list[LaboratoryResult]:
    return (
        db.query(LaboratoryResult)
        .filter(LaboratoryResult.visit_id == visit.id)
        .order_by(LaboratoryResult.created_at)
        .all()
    )


def recommended_tests_all_valid(db: Session, visit: Visit) -> bool:
    """True only when every *AI-interpretable* test recommended for this
    visit has at least one 'valid' laboratory result somewhere in its
    (append-only) history — so a corrected resubmission counts even if an
    earlier invalid/missing row for the same test still exists. Gates the
    ML prediction step (Phase 14) on real Data Validation.

    Deliberately narrowed to the recommended tests that are actually part
    of the trained model's feature set (`test_catalog_service.
    is_ai_interpretable`) — a clinically-relevant recommendation the rule
    engine makes without the model needing it (e.g. RULE-H10's Complete
    Blood Count for fever, which isn't one of heart_disease's 11 model
    features) must never block a prediction that doesn't depend on it
    (master prompt §18/§26). Previously this required *every* recommended
    test to be valid regardless of whether the model used it — a real gate
    bug, fixed here alongside adding the AI-interpretation-availability
    concept itself."""
    recommended_names = {
        row[0]
        for row in db.query(TestRecommendation.test_name).filter(TestRecommendation.visit_id == visit.id).distinct()
    }
    if not recommended_names:
        return False

    required_names = {
        name for name in recommended_names if test_catalog_service.is_ai_interpretable(visit.condition_type, name)
    }
    if not required_names:
        # None of the currently recommended tests feed the model — there is
        # nothing further to collect before attempting prediction; the
        # confidence engine already handles low feature completeness
        # gracefully (docs/11-confidence-risk.md) rather than this gate
        # blocking forever on a test the model was never going to use.
        return True

    valid_names = {
        row[0]
        for row in db.query(LaboratoryResult.test_name)
        .filter(LaboratoryResult.visit_id == visit.id, LaboratoryResult.validation_status == "valid")
        .distinct()
    }
    return required_names.issubset(valid_names)
