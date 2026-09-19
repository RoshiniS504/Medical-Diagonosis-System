"""create reports

Phase 20 (PDF reports, master prompt §47). Append-only — a visit can be
re-reported as more data arrives, same pattern as predictions/
laboratory_results/voice_samples; the latest row is authoritative.
`prediction_id` is one real column beyond the original ER sketch
(id/visit_id/storage_path/generated_at/deleted_at) — added deliberately
before writing this migration, not after (docs/04-database-design.md
updated first): it lets a later, regenerated prediction be distinguished
from the one an existing PDF actually describes, without re-parsing the
PDF to find out.

Revision ID: 0013
Revises: 0012
Create Date: 2026-08-22

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = "0013"
down_revision = "0012"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "reports",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("visit_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("visits.id"), nullable=False),
        sa.Column("storage_path", sa.String(500), nullable=False),
        sa.Column("prediction_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("predictions.id"), nullable=False),
        sa.Column("generated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_reports_visit_id", "reports", ["visit_id"])


def downgrade() -> None:
    op.drop_table("reports")
