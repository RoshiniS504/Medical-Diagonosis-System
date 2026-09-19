"""Request/response contracts for registration, login, and password change.
Mirrors docs/05-api-design.md and frontend/lib/validation.ts — keep both in
sync when either changes."""
from pydantic import BaseModel, EmailStr, Field, field_validator


class ConsentAck(BaseModel):
    notice_version: str
    acknowledged: bool


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=10, max_length=128)
    full_name: str = Field(min_length=1, max_length=255)
    consent: ConsentAck

    @field_validator("consent")
    @classmethod
    def consent_must_be_acknowledged(cls, value: ConsentAck) -> ConsentAck:
        if not value.acknowledged:
            raise ValueError("Consent must be acknowledged to register.")
        return value


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    # "patient" | "doctor" — lets the frontend route to the right dashboard
    # after one shared login endpoint (master prompt §38). Never trusted
    # back from the client on a later request: every protected route
    # re-derives role from `users.role` in the database, not from anything
    # echoed in a response or a JWT claim.
    role: str


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str = Field(min_length=10, max_length=128)
