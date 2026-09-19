"""Minimal in-memory rate limiter for auth-sensitive endpoints (master
prompt §51, docs/12-security.md).

Single-process, fixed-window, keyed by (route path, client IP). This is
sufficient for the local/single-container academic deployment this project
targets; a horizontally-scaled deployment would need a shared store (e.g.
Redis) so limits are enforced across instances — documented as a known
limitation rather than implemented, since nothing else in this stack
currently needs a second datastore.
"""
import time
from collections import defaultdict

from fastapi import Request

from app.core.config import settings
from app.core.exceptions import AppError


class RateLimiter:
    def __init__(self, max_requests: int, window_seconds: int):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._hits: dict[str, list[float]] = defaultdict(list)

    def __call__(self, request: Request) -> None:
        client_host = request.client.host if request.client else "unknown"
        key = f"{request.url.path}:{client_host}"
        now = time.monotonic()
        window_start = now - self.window_seconds

        hits = [t for t in self._hits[key] if t > window_start]
        if len(hits) >= self.max_requests:
            raise AppError(
                "RATE_LIMITED",
                "Too many requests. Please try again later.",
                status_code=429,
            )
        hits.append(now)
        self._hits[key] = hits

    def reset(self) -> None:
        """Test-only: these limiters are module-level singletons that would
        otherwise accumulate hits across the whole pytest session and start
        rejecting later tests with 429s. See app/tests/conftest.py."""
        self._hits.clear()


login_rate_limiter = RateLimiter(settings.rate_limit_login_max, settings.rate_limit_login_window_seconds)
register_rate_limiter = RateLimiter(settings.rate_limit_register_max, settings.rate_limit_register_window_seconds)
password_rate_limiter = RateLimiter(settings.rate_limit_password_max, settings.rate_limit_password_window_seconds)
# §51 lists "Chat" as its own rate-limited endpoint, distinct from the
# auth-focused limiters above — also bounds Anthropic API spend per client.
chat_rate_limiter = RateLimiter(settings.rate_limit_chat_max, settings.rate_limit_chat_window_seconds)
renew_rate_limiter = RateLimiter(settings.rate_limit_renew_max, settings.rate_limit_renew_window_seconds)
# §51 lists "Report generation" explicitly — PDF rendering is real CPU work.
report_rate_limiter = RateLimiter(settings.rate_limit_report_max, settings.rate_limit_report_window_seconds)
# What-if simulation re-runs model inference + SHAP per call (simulation_service.py).
simulate_rate_limiter = RateLimiter(settings.rate_limit_simulate_max, settings.rate_limit_simulate_window_seconds)
