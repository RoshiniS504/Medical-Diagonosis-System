"""add consultations.ai_agreement

Doctor-override model-accuracy audit (new feature, not part of the
original master prompt). Captures the doctor's own explicit judgment of
whether their clinical assessment agrees with the AI prediction shown for
the same visit — a structured signal free text can't be reliably
aggregated from. Nullable: most existing consultations predate this field
and were never asked the question, so absence just means "not assessed",
never "disagreed".

Revision ID: 0016
Revises: 0015
Create Date: 2026-09-13

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = "0016"
down_revision = "0015"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("consultations", sa.Column("ai_agreement", sa.String(20), nullable=True))
    op.create_check_constraint(
        "ck_consultations_ai_agreement_valid",
        "consultations",
        "ai_agreement IN ('agrees', 'disagrees', 'uncertain')",
    )


def downgrade() -> None:
    op.drop_constraint("ck_consultations_ai_agreement_valid", "consultations", type_="check")
    op.drop_column("consultations", "ai_agreement")
