"""Shared fixtures for API/integration tests.

Tests run against a real PostgreSQL instance rather than SQLite — this
project uses Postgres-native types (UUID, and JSONB from Phase 14 onward)
throughout, so a SQLite fallback would silently test a different dialect
than production (see docs/14-testing.md).

Point TEST_DATABASE_URL at a disposable database, e.g.:

    docker-compose up -d db
    TEST_DATABASE_URL=postgresql+psycopg2://medapp:change_me@localhost:5432/medical_diagnosis \
        pytest

Falls back to the app's normal DATABASE_URL if TEST_DATABASE_URL is unset —
fine for a disposable local/CI database, never point this at one holding
real data.
"""
import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

import app.models  # noqa: F401  registers every model on Base.metadata
from app.core.rate_limit import (
    chat_rate_limiter,
    login_rate_limiter,
    password_rate_limiter,
    register_rate_limiter,
    renew_rate_limiter,
    report_rate_limiter,
)
from app.db.database import Base, get_db
from app.main import app

TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL",
    os.environ.get(
        "DATABASE_URL",
        "postgresql+psycopg2://medapp:change_me@localhost:5432/medical_diagnosis",
    ),
)

engine = create_engine(TEST_DATABASE_URL)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="session", autouse=True)
def _schema():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(autouse=True)
def _clean_tables():
    yield
    with engine.begin() as conn:
        for table in reversed(Base.metadata.sorted_tables):
            conn.execute(table.delete())


@pytest.fixture(autouse=True)
def _reset_model_pipeline_cache():
    """app/ml/inference/predict.py and app/ml/explainability/shap_explainer.py
    each cache loaded pipeline/background artifacts in an lru_cache keyed
    by registry directory — clear both before every test so a model
    registered by one test (often pointed at a monkeypatched tmp_path
    registry) never leaks into another (same rationale as the rate-limiter
    reset below)."""
    from app.ml.explainability import shap_explainer
    from app.ml.inference import predict as predict_module

    predict_module._load_pipeline_cached.cache_clear()
    shap_explainer._load_pipeline_cached.cache_clear()
    shap_explainer._load_background_cached.cache_clear()
    yield


@pytest.fixture(autouse=True)
def _reset_rate_limiters():
    """The rate limiters in app/core/rate_limit.py are module-level
    singletons (by design — see docs/12-security.md) that would otherwise
    accumulate hits across the whole test session and start rejecting later
    tests with 429s well before any test intends to exercise rate limiting
    itself (that gets a dedicated test in the Phase 21 security-hardening
    suite)."""
    login_rate_limiter.reset()
    register_rate_limiter.reset()
    password_rate_limiter.reset()
    chat_rate_limiter.reset()
    renew_rate_limiter.reset()
    report_rate_limiter.reset()
    yield


@pytest.fixture
def db_session():
    """A raw DB session for tests that call a service function directly
    rather than through the HTTP client (e.g. model_registry_service, which
    is only ever invoked by training scripts, not any route)."""
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture
def client():
    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
