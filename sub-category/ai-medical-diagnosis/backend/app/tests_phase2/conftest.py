"""Minimal conftest for Phase 2 tests.

Phase 2 tests (recommendation dataset, normalizer, Claude service, agent
integration) do NOT require a database connection.  The project's main
conftest (app/tests/conftest.py) has autouse=True DB fixtures that call
Base.metadata.create_all() — which fails on SQLite because the models use
Postgres-native JSONB columns.

This conftest lives in a *separate* directory (tests_phase2/) so the parent
conftest is never applied.  It only resets the two ML-inference caches that
can bleed across tests.
"""
import os
import sys
import pytest

# Ensure backend root is importable.
_BACKEND = str(__import__("pathlib").Path(__file__).resolve().parent.parent.parent)
if _BACKEND not in sys.path:
    sys.path.insert(0, _BACKEND)

# Minimal env defaults so Settings() doesn't raise on import.
os.environ.setdefault("DATABASE_URL", "postgresql+psycopg2://medapp:change_me@localhost:5432/medical_diagnosis")
os.environ.setdefault("JWT_SECRET", "test-secret-for-phase2-tests-only")
os.environ.setdefault("ANTHROPIC_API_KEY", "sk-ant-test-dummy-key")


@pytest.fixture(autouse=True)
def _reset_ml_caches():
    """Clear lru_caches that could leak state across tests."""
    try:
        from app.ml.inference import predict as predict_module
        predict_module._load_pipeline_cached.cache_clear()
    except Exception:
        pass
    try:
        from app.ml.explainability import shap_explainer
        shap_explainer._load_pipeline_cached.cache_clear()
        shap_explainer._load_background_cached.cache_clear()
    except Exception:
        pass
    try:
        from app.ml.recommendation import recommendation_dataset_adapter as rda
        rda._load_dataset.cache_clear()
    except Exception:
        pass
    try:
        from app.ml.recommendation import test_normalizer
        test_normalizer._build_alias_map.cache_clear()
    except Exception:
        pass
    yield
