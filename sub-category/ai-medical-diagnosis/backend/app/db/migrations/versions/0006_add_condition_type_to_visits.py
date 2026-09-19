"""add condition_type to visits

Revision ID: 0006
Revises: 0005
Create Date: 2026-08-20

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "visits",
        sa.Column("condition_type", sa.String(30), nullable=False, server_default="heart_disease"),
    )
    op.create_index("ix_visits_condition_type", "visits", ["condition_type"])


def downgrade() -> None:
    op.drop_index("ix_visits_condition_type", table_name="visits")
    op.drop_column("visits", "condition_type")
