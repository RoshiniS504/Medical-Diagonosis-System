"""create risk_assessments

Phase 17 (Risk engine, master prompt §37-39). Exactly one row per
prediction (`prediction_id` unique) — generated once, synchronously,
alongside the prediction itself and its confidence label/SHAP explanation
(NFR-014).

Revision ID: 0010
Revises: 0009
Create Date: 2026-08-20

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = "0010"
down_revision = "0009"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "risk_assessments",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "prediction_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("predictions.id"),
            nullable=False,
            unique=True,
        ),
        sa.Column("risk_level", sa.String(20), nullable=False),
        sa.Column("requires_professional_review", sa.Boolean(), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_risk_assessments_prediction_id", "risk_assessments", ["prediction_id"])


def downgrade() -> None:
    op.drop_table("risk_assessments")
