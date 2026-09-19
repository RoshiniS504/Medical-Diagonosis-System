"""visits.status check constraint

Real visit state machine (review-brief audit finding G-01: "visits.status
is set once at creation and never read or written again by any service" —
closed this session, see app/services/visit_state.py). Enforces the exact
five-value set at the database level too, not just in application code —
same "no impossible state" discipline as migration 0009's
prediction_explanations CHECK constraint. Existing rows (all still
"in_progress", since nothing ever wrote a different value before this
migration) are backfilled to "draft" — the closest honest equivalent,
since every one of those visits genuinely never advanced past creation
under the state machine that didn't exist yet when they were made.

Revision ID: 0012
Revises: 0011
Create Date: 2026-08-21

"""
from alembic import op

# revision identifiers, used by Alembic.
revision = "0012"
down_revision = "0011"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("UPDATE visits SET status = 'draft' WHERE status = 'in_progress'")
    op.alter_column("visits", "status", server_default="draft")
    op.create_check_constraint(
        "ck_visits_status_valid",
        "visits",
        "status IN ('draft', 'data_collection', 'ready_for_prediction', 'predicted', 'cancelled')",
    )


def downgrade() -> None:
    op.drop_constraint("ck_visits_status_valid", "visits", type_="check")
    op.alter_column("visits", "status", server_default="in_progress")
    op.execute("UPDATE visits SET status = 'in_progress' WHERE status = 'draft'")
