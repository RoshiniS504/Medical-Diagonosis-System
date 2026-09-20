"""Recommendation Dataset Adapter.

Loads and queries the Kaggle 'Symptoms Based Medical Test Recommendations'
dataset (shoaibuddin, Apache 2.0) to match patient symptoms against
symptom-question records and return supported test recommendations.

Design:
- This is NOT a BaseDatasetAdapter subclass — that interface is for ML
  diagnosis models.  This adapter is a standalone service used only by the
  Recommendation Agent.
- Dataset columns discovered by inspection (not assumed):
    'Questions'                  — symptom-question text
    'Recommending medical tests' — comma-separated test name string
    'Disease '                   — disease label (note trailing space)
- Matching is text-overlap based (Jaccard token similarity); the score is
  explicitly labelled as a *matching_score*, never as ML confidence.
- If the dataset file is absent the adapter returns status='dataset_unavailable'
  without raising an exception; the pipeline continues gracefully.
- All test names are normalised through test_normalizer before being returned.
- Source is always identified as 'recommendation_dataset'.

Dataset facts (verified by inspection, 2026-09):
  Rows: 1,498  |  Diseases: 30  |  50 rows per disease class
  CBC present in 549 rows; LFT in 250; TFT in 150; HbA1c in 150
"""
from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.ml.recommendation.test_normalizer import (
    UNMAPPED_TEST,
    normalize_test_list,
)

logger = logging.getLogger(__name__)

_DATASET_PATH = (
    Path(__file__).resolve().parent.parent
    / "datasets"
    / "recommendation"
    / "medical_test_recommendations.xlsx"
)

# Expected column names (discovered by direct inspection of the file).
_COL_QUESTION = "Questions"
_COL_TESTS = "Recommending medical tests"
_COL_DISEASE = "Disease "  # trailing space is intentional — present in raw file

# Minimum Jaccard similarity for a record to be considered a match.
_MATCH_THRESHOLD = 0.10


# ---------------------------------------------------------------------------
# Result dataclass
# ---------------------------------------------------------------------------

@dataclass
class DatasetMatchResult:
    """Structured output of a dataset symptom-matching query."""

    matched: bool = False
    matching_score: float = 0.0           # Jaccard token overlap — NOT ML confidence
    matched_tests_normalized: List[str] = field(default_factory=list)   # Canonical keys
    unmapped_tests: List[str] = field(default_factory=list)             # Could not map
    matched_records: int = 0              # Number of dataset rows that fired
    matched_diseases: List[str] = field(default_factory=list)
    evidence: str = "no_match"           # "dataset_match" | "no_match"
    source: str = "recommendation_dataset"
    status: str = "success"              # "success" | "dataset_unavailable" | "error"
    status_detail: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "matched": self.matched,
            "matching_score": round(self.matching_score, 4),
            "matched_tests_normalized": self.matched_tests_normalized,
            "unmapped_tests": self.unmapped_tests,
            "matched_records": self.matched_records,
            "matched_diseases": self.matched_diseases,
            "evidence": self.evidence,
            "source": self.source,
            "status": self.status,
            "status_detail": self.status_detail,
        }


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _tokenize(text: str) -> set[str]:
    """Lowercase, strip punctuation, split into word tokens ≥ 3 chars."""
    text = text.lower()
    tokens = re.findall(r"[a-z]{3,}", text)
    return set(tokens)


def _jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


# ---------------------------------------------------------------------------
# Dataset loading (lazy, cached)
# ---------------------------------------------------------------------------

@lru_cache(maxsize=1)
def _load_dataset() -> Optional[List[Dict[str, Any]]]:
    """Load and validate the dataset, returning a list of record dicts.

    Returns None if the file is absent.  Raises ValueError if the schema
    is invalid (wrong columns).  Result is cached for the process lifetime.
    """
    if not _DATASET_PATH.exists():
        logger.warning(
            "Recommendation dataset not found at %s — dataset matching disabled.",
            _DATASET_PATH,
        )
        return None

    try:
        import pandas as pd  # noqa: PLC0415 — deferred to avoid hard dep at import
    except ImportError as exc:
        raise RuntimeError(
            "pandas is required for the recommendation dataset adapter. "
            "Install it with: pip install pandas openpyxl"
        ) from exc

    df = pd.read_excel(_DATASET_PATH, engine="openpyxl")

    # ---- Schema validation ------------------------------------------------
    required = {_COL_QUESTION, _COL_TESTS, _COL_DISEASE}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(
            f"Recommendation dataset schema invalid — missing columns: {missing}. "
            f"Found columns: {list(df.columns)}"
        )

    # ---- Deduplication & missing-value handling ---------------------------
    before = len(df)
    df = df.drop_duplicates(subset=[_COL_QUESTION, _COL_TESTS])
    df = df.dropna(subset=[_COL_QUESTION, _COL_TESTS])
    after = len(df)
    if before != after:
        logger.info(
            "Recommendation dataset: dropped %d duplicate/null rows (%d → %d).",
            before - after, before, after,
        )

    # ---- Build tokenized record list -------------------------------------
    records = []
    for _, row in df.iterrows():
        question_text = str(row[_COL_QUESTION]).strip()
        tests_str = str(row[_COL_TESTS]).strip()
        disease = str(row[_COL_DISEASE]).strip() if pd.notna(row[_COL_DISEASE]) else ""

        if not question_text or not tests_str:
            continue

        records.append({
            "question_tokens": _tokenize(question_text),
            "tests_str": tests_str,
            "disease": disease,
        })

    logger.info(
        "Recommendation dataset loaded: %d usable records from %s.",
        len(records), _DATASET_PATH.name,
    )
    return records


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

class RecommendationDatasetAdapter:
    """Queries the recommendation dataset for symptom-to-test matches.

    Usage::

        adapter = RecommendationDatasetAdapter()
        result = adapter.match_symptoms(["fatigue", "frequent urination", "thirst"])
    """

    def match_symptoms(
        self,
        symptom_names: List[str],
        top_k: int = 5,
    ) -> DatasetMatchResult:
        """Find dataset records whose question text overlaps with the given symptoms.

        Args:
            symptom_names: List of symptom name strings from the Symptom Agent.
            top_k: Maximum number of matching records to aggregate.

        Returns:
            DatasetMatchResult with normalized test keys and match metadata.
        """
        # ---- Load dataset ------------------------------------------------
        try:
            records = _load_dataset()
        except Exception as exc:
            logger.error("Failed to load recommendation dataset: %s", exc)
            return DatasetMatchResult(
                status="error",
                status_detail=f"Dataset load error: {str(exc)[:200]}",
            )

        if records is None:
            return DatasetMatchResult(
                status="dataset_unavailable",
                status_detail=f"Dataset file not found at {_DATASET_PATH}",
            )

        # ---- Build symptom token set -------------------------------------
        symptom_tokens: set[str] = set()
        for name in (symptom_names or []):
            if isinstance(name, str) and name.strip():
                symptom_tokens |= _tokenize(name)

        if not symptom_tokens:
            return DatasetMatchResult(
                status="success",
                evidence="no_match",
                status_detail="No symptom tokens provided for matching.",
            )

        # ---- Score every record ------------------------------------------
        scored: List[tuple[float, Dict[str, Any]]] = []
        for record in records:
            score = _jaccard(symptom_tokens, record["question_tokens"])
            if score >= _MATCH_THRESHOLD:
                scored.append((score, record))

        if not scored:
            return DatasetMatchResult(status="success", evidence="no_match")

        # ---- Take top-K by score ----------------------------------------
        scored.sort(key=lambda x: x[0], reverse=True)
        top_records = scored[:top_k]

        best_score = top_records[0][0]
        matched_tests_set: set[str] = set()
        unmapped_set: set[str] = set()
        matched_diseases: List[str] = []

        for _, rec in top_records:
            normalized, unmapped = normalize_test_list(rec["tests_str"])
            matched_tests_set.update(normalized)
            unmapped_set.update(unmapped)
            if rec["disease"] and rec["disease"] not in matched_diseases:
                matched_diseases.append(rec["disease"])

        return DatasetMatchResult(
            matched=True,
            matching_score=best_score,
            matched_tests_normalized=sorted(matched_tests_set),
            unmapped_tests=sorted(unmapped_set),
            matched_records=len(top_records),
            matched_diseases=matched_diseases,
            evidence="dataset_match",
            source="recommendation_dataset",
            status="success",
        )


# Module-level singleton — instantiated once, reused across requests.
recommendation_dataset_adapter = RecommendationDatasetAdapter()
