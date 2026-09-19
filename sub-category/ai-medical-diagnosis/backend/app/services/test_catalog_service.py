"""Test catalog: exposes, per `(condition_type, test_name)`, whether a test
is one of the trained model's own input features ("AI interpretation
available") or a clinically-relevant test the rule engine can still
recommend without the ML model ever seeing it (master prompt §11, §18-19).

Deliberately built from data that already exists elsewhere rather than a
new hand-maintained config: `app/rules/{condition}/lab_reference_ranges.json`
is each condition's known test vocabulary, and each
`feature_mapping_{condition}.py`'s public `LAB_TEST_TO_FEATURE` dict is the
subset of that vocabulary the trained model actually consumes.

`conditions_for_test_name` is what lets a patient upload/enter a test they
already have without first declaring which of the 4 conditions it's for —
the reverse index this module builds is the mechanism behind "the patient
doesn't know the disease" (a test name like "HbA1c Test" only ever appears
in one condition's catalog; a shared one like an ALT panel could in
principle appear in more than one, in which case every matching condition
is offered rather than guessed).
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from app.ml.inference.feature_mapping_cbc import LAB_TEST_TO_FEATURE as _CBC_ML_TESTS
from app.ml.inference.feature_mapping_diabetes import LAB_TEST_TO_FEATURE as _DIABETES_ML_TESTS
from app.ml.inference.feature_mapping_liver import LAB_TEST_TO_FEATURE as _LIVER_ML_TESTS
from app.ml.inference.feature_mapping_thyroid import LAB_TEST_TO_FEATURE as _THYROID_ML_TESTS

_RULES_DIR = Path(__file__).resolve().parent.parent / "rules"

SUPPORTED_CONDITION_TYPES = ("diabetes", "liver", "thyroid", "cbc")

_ML_MAPPED_TESTS: dict[str, frozenset[str]] = {
    "diabetes": frozenset(_DIABETES_ML_TESTS),
    "liver": frozenset(_LIVER_ML_TESTS),
    "thyroid": frozenset(_THYROID_ML_TESTS),
    "cbc": frozenset(_CBC_ML_TESTS),
}


@dataclass(frozen=True)
class CatalogEntry:
    test_name: str
    condition_type: str
    value_type: str | None
    unit: str | None
    reference_range: str | None
    ai_interpretation_available: bool


@lru_cache
def _load_lab_config(condition_type: str) -> tuple[dict, ...]:
    path = _RULES_DIR / condition_type / "lab_reference_ranges.json"
    if not path.exists():
        return ()
    with open(path, encoding="utf-8") as f:
        return tuple(json.load(f)["tests"])


def is_ai_interpretable(condition_type: str, test_name: str) -> bool:
    """True only if `test_name` is one of the trained model's own input
    features for `condition_type` — never guessed, and always False for a
    condition_type outside the four currently supported."""
    return test_name in _ML_MAPPED_TESTS.get(condition_type, frozenset())


def get_catalog(condition_type: str) -> list[CatalogEntry]:
    """Every known test for one condition, each flagged with whether the
    trained model actually consumes it."""
    return [
        CatalogEntry(
            test_name=entry["test_name"],
            condition_type=condition_type,
            value_type=entry.get("value_type"),
            unit=entry.get("unit"),
            reference_range=entry.get("reference_range"),
            ai_interpretation_available=is_ai_interpretable(condition_type, entry["test_name"]),
        )
        for entry in _load_lab_config(condition_type)
    ]


def get_full_catalog() -> list[CatalogEntry]:
    """The catalog across every supported condition — backs the
    cross-condition manual-entry combobox in Path A (master prompt §9):
    the patient picks a test they already have without pre-declaring which
    disease it's for."""
    return [entry for condition_type in SUPPORTED_CONDITION_TYPES for entry in get_catalog(condition_type)]


@lru_cache
def _reverse_index() -> dict[str, tuple[str, ...]]:
    """test_name (lowercased) -> every condition_type whose catalog
    includes it. Lets Path A infer a likely condition from a test name the
    patient already has, instead of asking them to self-diagnose first."""
    index: dict[str, list[str]] = {}
    for entry in get_full_catalog():
        index.setdefault(entry.test_name.lower(), []).append(entry.condition_type)
    return {name: tuple(conditions) for name, conditions in index.items()}


def conditions_for_test_name(test_name: str) -> list[str]:
    """Which condition_type(s) recognize this exact test name. Empty if the
    test isn't in any condition's catalog at all — a legitimately
    unsupported test (e.g. an X-ray); callers must not guess a condition in
    that case, only offer to store the result for professional review."""
    return list(_reverse_index().get(test_name.strip().lower(), ()))
