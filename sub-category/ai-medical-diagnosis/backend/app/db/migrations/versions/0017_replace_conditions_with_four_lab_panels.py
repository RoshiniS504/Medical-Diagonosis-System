"""replace heart_disease/diabetes/parkinsons with diabetes/liver/thyroid/cbc

Full condition-set replacement (new project direction): this system now
predicts against 4 lab-panel datasets — diabetes (rebuilt onto a new,
larger dataset), liver, thyroid, cbc — instead of the previous
heart_disease/diabetes/parkinsons trio. There is no data-migration path
for existing visits/predictions of the removed conditions (this is a
pre-launch dataset swap, not a schema change to a live condition), so
existing rows are left as historical records with a now-unsupported
condition_type rather than deleted — no visit's own data is ever silently
destroyed by a migration.

Also adds `predictions.class_probabilities` (JSONB) — every class's
probability, not just the winning one, needed for cbc's 9-way Diagnosis
and useful for every condition's doctor-facing detail view.

Revision ID: 0017
Revises: 0016
Create Date: 2026-09-19

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = "0017"
down_revision = "0016"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "predictions",
        sa.Column("class_probabilities", sa.JSON(), nullable=False, server_default="{}"),
    )
    # No CHECK constraint ever restricted condition_type's values (it's a
    # plain column, config-driven per §22) — only the column default needs
    # updating so a new visit created without an explicit condition_type
    # never silently defaults to the now-unsupported "heart_disease".
    op.alter_column("visits", "condition_type", server_default="diabetes")


def downgrade() -> None:
    op.alter_column("visits", "condition_type", server_default="heart_disease")
    op.drop_column("predictions", "class_probabilities")
