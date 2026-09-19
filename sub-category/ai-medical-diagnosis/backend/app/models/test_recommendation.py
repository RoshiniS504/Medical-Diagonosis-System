"""One row per rule firing, fully traceable per master prompt §16: which
rule (id+version), which of the patient's symptoms triggered it, the
recommended test, priority, and a human-readable explanation."""
import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.db.database import Base


class TestRecommendation(Base):
    __tablename__ = "test_recommendations"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    visit_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("visits.id"), nullable=False, index=True)
    rule_id: Mapped[str] = mapped_column(String(20), nullable=False)
    rule_version: Mapped[str] = mapped_column(String(20), nullable=False)
    test_name: Mapped[str] = mapped_column(String(100), nullable=False)
    priority: Mapped[str] = mapped_column(String(20), nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    # The patient's actual symptom names that matched the rule's conditions
    # — not the rule's full configured condition list (that lives in
    # diagnostic_rules.json and is quoted into `explanation`).
    triggering_symptoms: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    # "rule_engine" (default — RULE-Hxx-style firings) | "doctor_requested"
    # (master prompt §43: a doctor may request any medically appropriate
    # test; reuses this exact table + the existing POST /laboratory +
    # validation + test-catalog pipeline rather than a parallel one — §61
    # "don't duplicate"). `rule_id` for a doctor-requested row is the
    # requesting consultation's id, keeping the same rule-firing
    # traceability discipline (§16) for a human-originated recommendation.
    source: Mapped[str] = mapped_column(String(20), nullable=False, default="rule_engine")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    visit: Mapped["Visit"] = relationship(back_populates="test_recommendations")
