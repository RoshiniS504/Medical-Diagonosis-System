"""File-based model artifact registry (master prompt §27-29). Every
training run gets its own timestamped directory here — never overwritten.
A plain JSON pointer file (not a symlink) marks which version is "current"
**per model name**, so this works identically on Windows without elevated
privileges and supports the multi-disease expansion (one independently
current model per condition_type, keyed by model_name — e.g.
"heart_disease", "diabetes", "parkinsons" — in the same current.json).
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

REGISTRY_DIR = Path(__file__).resolve().parent
_CURRENT_POINTER = REGISTRY_DIR / "current.json"


def new_version_dir(model_name: str) -> tuple[str, Path]:
    """Microsecond-resolution timestamp, plus a defensive incrementing
    suffix, so two runs kicked off close together never collide on the
    directory name (a plain %Y%m%d%H%M%S second-resolution timestamp would
    have)."""
    base_version = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S%f")
    version = base_version
    version_dir = REGISTRY_DIR / f"{model_name}-{version}"

    suffix = 0
    while version_dir.exists():
        suffix += 1
        version = f"{base_version}-{suffix}"
        version_dir = REGISTRY_DIR / f"{model_name}-{version}"

    version_dir.mkdir(parents=True, exist_ok=False)
    return version, version_dir


def write_metadata(version_dir: Path, metadata: dict) -> None:
    with open(version_dir / "metadata.json", "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)


def write_evaluation(version_dir: Path, evaluation: dict) -> None:
    with open(version_dir / "evaluation.json", "w", encoding="utf-8") as f:
        json.dump(evaluation, f, indent=2)


def write_background_sample(version_dir: Path, background) -> None:
    """A small sample of the raw (pre-preprocessing) training features,
    used by app/ml/explainability/shap_explainer.py as the masker
    reference for both local and global SHAP explanations (Phase 16,
    docs/10-xai-methodology.md). Duck-typed on `.to_csv` rather than
    importing pandas here, keeping this module dependency-free like the
    rest of it — the caller (train_<condition>.py) already has pandas."""
    background.to_csv(version_dir / "shap_background.csv", index=False)


def write_global_explanation(version_dir: Path, explanation: dict) -> None:
    with open(version_dir / "shap_global.json", "w", encoding="utf-8") as f:
        json.dump(explanation, f, indent=2)


def _read_pointer_file() -> dict[str, str]:
    if not _CURRENT_POINTER.exists():
        return {}
    with open(_CURRENT_POINTER, encoding="utf-8") as f:
        return json.load(f)


def mark_current(model_name: str, version_dir: Path) -> None:
    """Records which version is "current" for this model_name, without
    touching any other model_name's entry or deleting any prior version
    (§29: "do not overwrite previous model versions")."""
    data = _read_pointer_file()
    data[model_name] = version_dir.name
    with open(_CURRENT_POINTER, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def get_current_version_dir(model_name: str) -> Path | None:
    version_dir_name = _read_pointer_file().get(model_name)
    if version_dir_name is None:
        return None
    return REGISTRY_DIR / version_dir_name
