"""Specialty: controlled vocabulary for medical specialties (master prompt
§32-33), the same small-lookup-table shape as Symptom. `slug` is the stable
key both `app/rules/specialist_mapping.json` and the doctor-directory filter
key off — never the display `name`, which can be edited without breaking a
saved mapping."""
import uuid

from sqlalchemy import String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base


class Specialty(Base):
    __tablename__ = "specialties"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    slug: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
