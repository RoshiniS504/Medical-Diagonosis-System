"""create appointment_slots, appointments, consultations, uploaded_documents; add test_recommendations.source

Doctor/appointment/consultation subsystem, part 2 (new two-path master
prompt §31-46). `appointment_slots` rows are only ever created by
app/scripts/seed_demo_doctors.py — never fabricated client-side (§54-55).
`test_recommendations.source` distinguishes a rule-engine firing from a
doctor-requested test (§43) so the latter reuses the exact same table
(and downstream POST /laboratory + validation + catalog pipeline) instead
of a parallel one (§61); existing rows backfill to "rule_engine", the only
source that existed before this migration. `uploaded_documents` is Path
A's "store what we can't parse" record (§8), mirroring `voice_samples`'
on-disk storage pattern.

Revision ID: 0015
Revises: 0014
Create Date: 2026-08-25

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = "0015"
down_revision = "0014"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "appointment_slots",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("doctor_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("doctors.id"), nullable=False),
        sa.Column("start_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("end_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="available"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_appointment_slots_doctor_id_start_at", "appointment_slots", ["doctor_id", "start_at"])
    op.create_check_constraint(
        "ck_appointment_slots_status_valid",
        "appointment_slots",
        "status IN ('available', 'booked', 'expired')",
    )

    op.create_table(
        "appointments",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("patient_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("patients.id"), nullable=False),
        sa.Column("doctor_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("doctors.id"), nullable=False),
        sa.Column(
            "slot_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("appointment_slots.id"), nullable=False, unique=True
        ),
        sa.Column("visit_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("visits.id"), nullable=True),
        sa.Column("status", sa.String(20), nullable=False, server_default="scheduled"),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("shared_data_categories", postgresql.JSONB(), nullable=False, server_default="[]"),
        sa.Column("consented_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            onupdate=sa.func.now(),
            nullable=False,
        ),
    )
    op.create_index("ix_appointments_patient_id", "appointments", ["patient_id"])
    op.create_index("ix_appointments_doctor_id", "appointments", ["doctor_id"])
    op.create_check_constraint(
        "ck_appointments_status_valid",
        "appointments",
        "status IN ('pending', 'scheduled', 'cancelled', 'completed', 'expired')",
    )

    op.create_table(
        "consultations",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "appointment_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("appointments.id"), nullable=False, unique=True
        ),
        sa.Column("doctor_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("doctors.id"), nullable=False),
        sa.Column("patient_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("patients.id"), nullable=False),
        sa.Column("clinical_notes", sa.Text(), nullable=True),
        sa.Column("assessment", sa.Text(), nullable=True),
        sa.Column("follow_up_recommendation", sa.Text(), nullable=True),
        sa.Column("status", sa.String(20), nullable=False, server_default="draft"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            onupdate=sa.func.now(),
            nullable=False,
        ),
    )
    op.create_index("ix_consultations_patient_id", "consultations", ["patient_id"])
    op.create_check_constraint(
        "ck_consultations_status_valid", "consultations", "status IN ('draft', 'completed')"
    )

    op.create_table(
        "uploaded_documents",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("visit_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("visits.id"), nullable=False),
        sa.Column("storage_path", sa.String(500), nullable=False),
        sa.Column("original_filename", sa.String(255), nullable=True),
        sa.Column("content_type", sa.String(100), nullable=True),
        sa.Column("size_bytes", sa.BigInteger(), nullable=False),
        sa.Column("status", sa.String(30), nullable=False, server_default="stored"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_uploaded_documents_visit_id", "uploaded_documents", ["visit_id"])
    op.create_check_constraint(
        "ck_uploaded_documents_status_valid",
        "uploaded_documents",
        "status IN ('stored', 'unsupported_format')",
    )

    op.add_column(
        "test_recommendations", sa.Column("source", sa.String(20), nullable=False, server_default="rule_engine")
    )
    op.create_check_constraint(
        "ck_test_recommendations_source_valid",
        "test_recommendations",
        "source IN ('rule_engine', 'doctor_requested')",
    )


def downgrade() -> None:
    op.drop_constraint("ck_test_recommendations_source_valid", "test_recommendations", type_="check")
    op.drop_column("test_recommendations", "source")

    op.drop_constraint("ck_uploaded_documents_status_valid", "uploaded_documents", type_="check")
    op.drop_index("ix_uploaded_documents_visit_id", table_name="uploaded_documents")
    op.drop_table("uploaded_documents")

    op.drop_constraint("ck_consultations_status_valid", "consultations", type_="check")
    op.drop_index("ix_consultations_patient_id", table_name="consultations")
    op.drop_table("consultations")

    op.drop_constraint("ck_appointments_status_valid", "appointments", type_="check")
    op.drop_index("ix_appointments_doctor_id", table_name="appointments")
    op.drop_index("ix_appointments_patient_id", table_name="appointments")
    op.drop_table("appointments")

    op.drop_constraint("ck_appointment_slots_status_valid", "appointment_slots", type_="check")
    op.drop_index("ix_appointment_slots_doctor_id_start_at", table_name="appointment_slots")
    op.drop_table("appointment_slots")
