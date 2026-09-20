"""Centralized, environment-driven configuration.

Per master prompt §10/§58/§87: no secret or threshold is hardcoded elsewhere
in the codebase — every module that needs one imports `settings` from here.
"""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    environment: str = "development"
    log_level: str = "info"

    database_url: str = "postgresql+psycopg2://medapp:change_me@localhost:5432/medical_diagnosis"

    jwt_secret: str = "change_me_to_a_long_random_value"
    jwt_algorithm: str = "HS256"
    jwt_expiration_minutes: int = 30

    cors_origins: str = (
        "http://localhost:3000,http://127.0.0.1:3000,http://localhost:3001,http://127.0.0.1:3001"
    )

    model_path: str = "/app/app/ml/registry/current"
    confidence_threshold_high: float = 0.75
    confidence_threshold_moderate: float = 0.55
    # Below this feature_completeness ratio, confidence_service returns
    # INSUFFICIENT_INFORMATION instead of a forced HIGH/MODERATE/LOW label
    # (§27) — see docs/11-confidence-risk.md for why 0.75 is the chosen
    # default (it's the exact point that distinguishes parkinsons' best-case
    # voice-feature completeness, 18/22 ≈ 0.818, from its worst-case,
    # 16/22 ≈ 0.727, when the best-effort DFA/D2 nonlinear-dynamics measures
    # both fail to converge on a given recording).
    completeness_threshold_insufficient: float = 0.75

    anthropic_api_key: str | None = None
    anthropic_model: str = "claude-sonnet-5"
    # Bounds one reply's cost/latency — not a hard safety control, just a
    # sane, configurable cap (§87) rather than an unbounded generation.
    anthropic_max_tokens: int = 1024
    # How many of the session's own most-recent turns are sent back to the
    # model as conversation context (§41: "current conversation", not the
    # full unbounded transcript).
    conversation_history_turns: int = 20
    # How many of the patient's own *other* visits (most recent first) are
    # summarized into "relevant history" (§41) — capped, and only ever this
    # patient's own visits (see conversation_service.py).
    conversation_relevant_history_visits: int = 3
    conversation_message_max_length: int = 4000

    rate_limit_login_max: int = 10
    rate_limit_login_window_seconds: int = 60
    rate_limit_register_max: int = 5
    rate_limit_register_window_seconds: int = 60
    rate_limit_password_max: int = 5
    rate_limit_password_window_seconds: int = 60
    # §51: "Chat" is explicitly one of the endpoints rate limiting must
    # cover, distinct from the auth-focused limiters above.
    rate_limit_chat_max: int = 20
    rate_limit_chat_window_seconds: int = 60
    # Session renewal (R2-04) — only callable with an already-valid token,
    # so it's not a credential-guessing surface like login, but still
    # auth-adjacent per §51's spirit; a generous cap well above what one
    # legitimate frontend session would ever need.
    rate_limit_renew_max: int = 10
    rate_limit_renew_window_seconds: int = 60
    # §51 explicitly lists "Report generation" — PDF rendering is real CPU
    # work, so this also guards against accidental generation storms.
    rate_limit_report_max: int = 10
    rate_limit_report_window_seconds: int = 60
    # What-if simulation (simulation_service.py) — not in the original §51
    # list (added later), but re-runs model inference + SHAP per call, so it
    # gets its own limiter rather than being left uncapped.
    rate_limit_simulate_max: int = 30
    rate_limit_simulate_window_seconds: int = 60

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

# Tied to the exact notice text in docs/13-privacy.md, not to environment
# config — bump this (and the frontend's matching constant in
# frontend/lib/consent.ts) only when that notice's wording changes.
# 1.1 (Phase 18): "Data storage"/"Third-party processing" now also
# discloses that a brief summary of the patient's own other visits (never
# another patient's) is sent to Anthropic's Claude API alongside the
# current visit, not just the current visit alone as v1.0 said.
CURRENT_CONSENT_NOTICE_VERSION = "1.1"
