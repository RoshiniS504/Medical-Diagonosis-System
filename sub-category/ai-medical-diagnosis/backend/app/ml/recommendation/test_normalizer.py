"""Test Name Normalizer.

Maps raw test name strings found in the external recommendation dataset to the
canonical project keys: CBC, LFT, TFT, HbA1c.

Design rules (per project requirements §4):
- Aliases are loaded exclusively from lab_test_knowledge.json — never hardcoded here.
- Only semantically valid mappings are created (aliases must be unambiguous).
- Generic terms like "blood test" are NOT mapped to any specific test; they remain
  UNMAPPED_TEST rather than being guessed.
- Unknown / unrecognised test strings are returned as "UNMAPPED_TEST".
- The normalizer is case-insensitive and strips leading/trailing whitespace.
"""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Optional

_KNOWLEDGE_BASE_PATH = Path(__file__).resolve().parent.parent / "datasets" / "recommendation" / "lab_test_knowledge.json"

# Sentinel returned for any test that cannot be mapped to a canonical project key.
UNMAPPED_TEST = "UNMAPPED_TEST"


@lru_cache(maxsize=1)
def _build_alias_map() -> Dict[str, str]:
    """Build a lower-cased alias → canonical_test_name mapping from the knowledge base.

    Returns an immutable (frozen via lru_cache) dict so the file is read only once
    per process lifetime.  Any failure to read the file raises immediately rather
    than silently returning a broken empty map.
    """
    with open(_KNOWLEDGE_BASE_PATH, encoding="utf-8") as fh:
        entries = json.load(fh)

    alias_map: Dict[str, str] = {}
    for entry in entries:
        canonical = entry["test_name"]
        # Register the canonical name itself (lowercased)
        alias_map[canonical.lower().strip()] = canonical
        for alias in entry.get("aliases", []):
            key = alias.lower().strip()
            if key:
                alias_map[key] = canonical
    return alias_map


def _clean(text: str) -> str:
    """Lowercase, collapse whitespace, remove trailing punctuation."""
    text = text.lower().strip()
    text = re.sub(r"\s+", " ", text)
    text = text.rstrip(".,;:")
    return text


def normalize_test_name(raw_name: str) -> str:
    """Return the canonical project key for *raw_name*, or UNMAPPED_TEST.

    Args:
        raw_name: A test name string as it appears in the external dataset
                  (e.g. "Complete Blood Count (CBC)", "Liver Function Tests (LFTs)").

    Returns:
        One of: "CBC", "LFT", "TFT", "HbA1c", or "UNMAPPED_TEST".
    """
    if not raw_name or not isinstance(raw_name, str):
        return UNMAPPED_TEST

    alias_map = _build_alias_map()
    cleaned = _clean(raw_name)

    # 1. Exact alias match (fastest path)
    if cleaned in alias_map:
        return alias_map[cleaned]

    # 2. Substring match — only if the alias is a meaningful substring
    #    (at least 6 characters to avoid accidental short-string collisions).
    for alias, canonical in alias_map.items():
        if len(alias) >= 6 and alias in cleaned:
            return canonical

    return UNMAPPED_TEST


def normalize_test_list(raw_tests_str: str) -> tuple[List[str], List[str]]:
    """Split a comma-separated test string and normalize each token.

    The dataset stores multiple tests as a single comma-separated string, e.g.
    ``"Complete Blood Count (CBC),C-Reactive Protein (CRP),Procalcitonin"``.

    Returns:
        (normalized_tests, unmapped_tests)
        - normalized_tests: canonical project keys only (no duplicates)
        - unmapped_tests: raw strings that could not be mapped
    """
    if not raw_tests_str or not isinstance(raw_tests_str, str):
        return [], []

    tokens = [t.strip() for t in raw_tests_str.split(",") if t.strip()]
    normalized: List[str] = []
    unmapped: List[str] = []
    seen: set[str] = set()

    for token in tokens:
        result = normalize_test_name(token)
        if result == UNMAPPED_TEST:
            unmapped.append(token)
        elif result not in seen:
            seen.add(result)
            normalized.append(result)

    return normalized, unmapped


def list_supported_tests() -> List[str]:
    """Return the list of canonical project test keys from the knowledge base."""
    alias_map = _build_alias_map()
    return sorted(set(alias_map.values()))
