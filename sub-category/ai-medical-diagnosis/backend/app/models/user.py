"""User: authentication identity only. Clinical profile lives in Patient
(1:1) so auth concerns stay separate from clinical-profile concerns
(docs/04-database-design.md)."""
import uuid
from datetime import datetime

from sqlalchemy import DateTime, Integer, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.db.database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    # "patient" | "doctor" — DB CHECK-enforced (see migration 0014). A User
    # is exactly one or the other, never both; re-derived from this column
    # on every request (app/api/deps.py::get_current_doctor mirrors
    # get_current_patient exactly) rather than trusted from the JWT payload
    # (which carries no role claim at all — see app/core/security.py), so a
    # role change takes effect immediately without needing token rotation.
    role: Mapped[str] = mapped_column(String(20), nullable=False, default="patient")
    # Bumped on password change / "log out all sessions" to invalidate every
    # previously issued JWT without needing a server-side token blocklist.
    token_version: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    patient: Mapped["Patient"] = relationship(back_populates="user", uselist=False)
