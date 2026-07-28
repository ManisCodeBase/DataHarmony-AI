"""Add hub.conversations and hub.pending_approvals tables.

Revision ID: 006_add_conversations_and_pending_approvals
Revises: (none — first migration for hub schema)
Create Date: 2026-07-18

These tables power feature 006 Wave 1 (persistent memory) and Wave 2 (HITL):
  - hub.conversations:      denormalized thread index for /api/conversations
  - hub.pending_approvals:  approval sweeper side-table with indexed expires_at

NOTE: The LangGraph checkpoint tables (langgraph_checkpoints, etc.) are created
automatically by AsyncPostgresSaver.setup() at startup — Alembic does not manage them.
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "006_conversations_pending_approvals"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS hub")

    # hub.conversations — thread index
    op.create_table(
        "conversations",
        sa.Column("thread_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("title", sa.String(255), nullable=True),
        sa.Column("turn_count", sa.Integer, nullable=False, server_default="0"),
        sa.Column(
            "last_activity",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column("session_hint", sa.String(64), nullable=True),
        sa.Column("pending_approval_expires_at", sa.DateTime(timezone=True), nullable=True),
        schema="hub",
    )
    op.create_index(
        "idx_conversations_last_activity",
        "conversations",
        ["last_activity"],
        schema="hub",
    )

    # hub.pending_approvals — approval sweeper side-table
    op.create_table(
        "pending_approvals",
        sa.Column("thread_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("checkpoint_id", sa.String(256), primary_key=True),
        sa.Column("tool_name", sa.String(120), nullable=False),
        sa.Column("system", sa.String(32), nullable=False),
        sa.Column("operation", sa.String(16), nullable=False),
        sa.Column(
            "proposed_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        schema="hub",
    )
    # Index on expires_at so sweeper query is fast even with many rows
    op.create_index(
        "idx_pending_approvals_expires_at",
        "pending_approvals",
        ["expires_at"],
        schema="hub",
    )


def downgrade() -> None:
    op.drop_table("pending_approvals", schema="hub")
    op.drop_table("conversations", schema="hub")
