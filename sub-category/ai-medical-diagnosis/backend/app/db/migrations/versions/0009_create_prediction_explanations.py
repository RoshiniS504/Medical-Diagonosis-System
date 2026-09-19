"""create prediction_explanations

Phase 16 (SHAP, master prompt §34-35). `explanation_type` discriminates
'local' (prediction_id set, model_version_id NULL) from 'global'
(model_version_id set, prediction_id NULL) — a CHECK constraint enforces
that pairing at the database level, not just in application code.

Revision ID: 0009
Revises: 0008
Create Date: 2026-08-20

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = "0009"
down_revision = "0008"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "prediction_explanations",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("prediction_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("predictions.id"), nullable=True),
        sa.Column("model_version_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("model_versions.id"), nullable=True),
        sa.Column("explanation_type", sa.String(20), nullable=False),
        sa.Column("shap_values", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint(
            "(explanation_type = 'local' AND prediction_id IS NOT NULL AND model_version_id IS NULL) OR "
            "(explanation_type = 'global' AND model_version_id IS NOT NULL AND prediction_id IS NULL)",
            name="ck_prediction_explanations_type_matches_reference",
        ),
    )
    op.create_index("ix_prediction_explanations_prediction_id", "prediction_explanations", ["prediction_id"])
    op.create_index("ix_prediction_explanations_model_version_id", "prediction_explanations", ["model_version_id"])


def downgrade() -> None:
    op.drop_table("prediction_explanations")
