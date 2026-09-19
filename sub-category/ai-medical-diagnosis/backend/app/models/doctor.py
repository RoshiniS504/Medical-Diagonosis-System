"""Doctor: professional profile, 1:1 with a User whose role="doctor"
(master prompt §33-38) — same profile+soft-delete shape as Patient
(docs/04-database-design.md), deliberately mirrored rather than reusing
Patient itself, since a doctor's fields (specialty, clinic, bio) and a
patient's (date_of_birth, sex) don't overlap and a single User must be
exactly one or the other (see users.role, migration).

Doctors are provisioned by app/scripts/seed_demo_doctors.py, not public
self-registration — there is deliberately no doctor-facing
POST /auth/register endpoint (§38's "separate secure authentication
experience" is a UI/provisioning distinction, not a reason to fork JWT
issuance itself; see app/api/routes/auth.py, unchanged)."""
import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.db.database import Base


class Doctor(Base):
    __tablename__ = "doctors"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, unique=True, index=True
    )
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    specialty_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("specialties.id"), nullable=False)
    hospital_affiliation: Mapped[str | None] = mapped_column(String(255), nullable=True)
    professional_bio: Mapped[str | None] = mapped_column(Text, nullable=True)
    years_experience: Mapped[int | None] = mapped_column(Integer, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    user: Mapped["User"] = relationship()
    specialty: Mapped["Specialty"] = relationship()
