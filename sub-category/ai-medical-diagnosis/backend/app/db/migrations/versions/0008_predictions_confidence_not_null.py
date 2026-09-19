"""predictions.confidence_label/uncertainty_state not null

Phase 15 (Confidence/Calibration, app/services/confidence_service.py) means
these two columns are now always populated by prediction_service.run_prediction
at insert time, alongside probability/feature_completeness — no more
reason for them to stay nullable (they were left nullable in migration
0005 specifically because Phase 15 didn't exist yet). No existing row in
this project has ever had a real prediction generated (every training
script is still unexecuted per PROGRESS.md), so there is nothing to
backfill.

Revision ID: 0008
Revises: 0007
Create Date: 2026-08-20

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.alter_column("predictions", "confidence_label", existing_type=sa.String(30), nullable=False)
    op.alter_column("predictions", "uncertainty_state", existing_type=sa.String(30), nullable=False)


def downgrade() -> None:
    op.alter_column("predictions", "confidence_label", existing_type=sa.String(30), nullable=True)
    op.alter_column("predictions", "uncertainty_state", existing_type=sa.String(30), nullable=True)
