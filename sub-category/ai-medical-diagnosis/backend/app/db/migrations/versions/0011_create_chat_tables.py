"""create chat_sessions and chat_messages

Phase 18 (Conversational assistant, master prompt §40-43). One session per
visit in practice (conversation_service.get_or_create_session always
reuses the visit's latest session), though the ER design
(docs/04-database-design.md) allows a visit to have more than one, same
"append-only, latest row is authoritative" spirit as predictions/
laboratory_results. `chat_messages.content_source` is one real column
beyond the original ER sketch (id/chat_session_id/role/content/created_at)
— added so every assistant reply is auditably traceable to either a real
Claude API call or the deterministic, never-model-generated emergency
safety-template reply (§39); docs/04-database-design.md updated to match
before this migration was written, not after.

Revision ID: 0011
Revises: 0010
Create Date: 2026-08-21

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = "0011"
down_revision = "0010"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "chat_sessions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("visit_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("visits.id"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_chat_sessions_visit_id_created_at", "chat_sessions", ["visit_id", "created_at"])

    op.create_table(
        "chat_messages",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "chat_session_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("chat_sessions.id"), nullable=False
        ),
        sa.Column("role", sa.String(20), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("content_source", sa.String(20), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index(
        "ix_chat_messages_chat_session_id_created_at", "chat_messages", ["chat_session_id", "created_at"]
    )


def downgrade() -> None:
    op.drop_table("chat_messages")
    op.drop_table("chat_sessions")
