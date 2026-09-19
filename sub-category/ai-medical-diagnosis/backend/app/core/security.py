"""Password hashing and JWT issuance/verification.

Every other module hashes/verifies a password or encodes/decodes a token
through this file only — no route or service touches Argon2id or JWT
directly (docs/12-security.md).
"""
from datetime import datetime, timedelta, timezone
from typing import Any

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHash, VerifyMismatchError
from jose import JWTError, jwt

from app.core.config import settings

_hasher = PasswordHasher()


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return _hasher.verify(password_hash, password)
    except (VerifyMismatchError, InvalidHash):
        return False


def create_access_token(subject: str, token_version: int) -> tuple[str, int]:
    """Returns (encoded_jwt, expires_in_seconds).

    `tv` (token_version) is embedded so changing a user's password or
    triggering "log out all sessions" (which bumps users.token_version)
    immediately invalidates every previously issued token without needing a
    server-side revocation list.
    """
    expires_delta = timedelta(minutes=settings.jwt_expiration_minutes)
    expire = datetime.now(timezone.utc) + expires_delta
    payload = {"sub": subject, "tv": token_version, "exp": expire}
    token = jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)
    return token, int(expires_delta.total_seconds())


def decode_access_token(token: str) -> dict[str, Any] | None:
    try:
        return jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
    except JWTError:
        return None
