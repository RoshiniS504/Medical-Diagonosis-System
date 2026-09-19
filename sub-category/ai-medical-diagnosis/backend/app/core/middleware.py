"""Cross-cutting middleware: CORS + secure headers (docs/12-security.md)."""
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request


class SecureHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        return response
