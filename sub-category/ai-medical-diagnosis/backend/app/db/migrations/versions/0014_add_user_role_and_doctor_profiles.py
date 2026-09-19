"""add users.role, specialties, doctors

Doctor/appointment/consultation subsystem, part 1 (new two-path master
prompt §31-43). Adds the role split on `users` (a User is exactly "patient"
or "doctor", never both — additive/backward-compatible: every existing row
backfills to "patient", the only role that existed before this migration)
plus the two identity-layer tables the rest of the subsystem hangs off:
`specialties` (controlled vocabulary, matches
app/rules/specialist_mapping.json's `slug` values) and `doctors` (1:1 with
a role="doctor" User, mirrors `patients`' shape/soft-delete). Booking/
consultation tables follow in migration 0015.

Revision ID: 0014
Revises: 0013
Create Date: 2026-08-25

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = "0014"
down_revision = "0013"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("users", sa.Column("role", sa.String(20), nullable=False, server_default="patient"))
    op.create_check_constraint("ck_users_role_valid", "users", "role IN ('patient', 'doctor')")

    op.create_table(
        "specialties",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(100), nullable=False, unique=True),
        sa.Column("slug", sa.String(100), nullable=False, unique=True),
    )

    op.create_table(
        "doctors",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False, unique=True),
        sa.Column("full_name", sa.String(255), nullable=False),
        sa.Column("specialty_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("specialties.id"), nullable=False),
        sa.Column("hospital_affiliation", sa.String(255), nullable=True),
        sa.Column("professional_bio", sa.Text(), nullable=True),
        sa.Column("years_experience", sa.Integer(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_doctors_user_id", "doctors", ["user_id"])
    op.create_index("ix_doctors_specialty_id", "doctors", ["specialty_id"])


def downgrade() -> None:
    op.drop_index("ix_doctors_specialty_id", table_name="doctors")
    op.drop_index("ix_doctors_user_id", table_name="doctors")
    op.drop_table("doctors")
    op.drop_table("specialties")
    op.drop_constraint("ck_users_role_valid", "users", type_="check")
    op.drop_column("users", "role")
