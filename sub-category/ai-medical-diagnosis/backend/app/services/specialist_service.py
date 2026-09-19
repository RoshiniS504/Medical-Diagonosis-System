"""Maps a visit's condition_type to a suggested medical specialty (master
prompt §32) via a transparent, versioned config lookup — the same
"never let the ML model or hidden logic decide, always a traceable
config-driven rule" discipline `rule_engine_service.py` already applies to
test recommendation. Never presented as a definitive referral: every
consumer renders this as "Suggested specialist based on the assessment
pathway" (§66), not "AI-selected doctor."
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

_PATH = Path(__file__).resolve().parent.parent / "rules" / "specialist_mapping.json"


@lru_cache
def _load() -> dict:
    with open(_PATH, encoding="utf-8") as f:
        return json.load(f)


def suggest_specialty(condition_type: str) -> dict[str, str]:
    """Returns `{"specialty": <display name>, "slug": <matches
    specialties.slug>}`. Unknown condition types fall back to General
    Physician rather than raising — a suggestion screen must never be a
    dead end."""
    config = _load()
    entry = config["mapping"].get(condition_type, config["fallback"])
    return {"specialty": entry["specialty"], "slug": entry["slug"]}
