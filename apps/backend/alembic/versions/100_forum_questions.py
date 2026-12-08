"""100 — add the question layer to forum topics.

A question reuses the existing topic/reply tables: top-level replies become
answers, nested replies stay as comments. `answer_count` only counts top-level
answers, while `accepted_reply_id` records the author's accepted answer.

Revision ID: 100_forum_questions
Revises: 099_page_view_source
Create Date: 2026-12-08
"""

from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "100_forum_questions"
down_revision = "099_page_view_source"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "forum_topics",
        sa.Column(
            "kind",
            sa.String(length=12),
            nullable=False,
            server_default="discussion",
        ),
    )
    op.add_column(
        "forum_topics",
        sa.Column(
            "answer_count",
            sa.Integer(),
            nullable=False,
            server_default="0",
        ),
    )
    op.add_column(
        "forum_topics",
        sa.Column("accepted_reply_id", sa.Integer(), nullable=True),
    )
    op.create_index(
        "ix_forum_topics_tenant_kind",
        "forum_topics",
        ["tenant_id", "kind"],
        unique=False,
    )
    op.create_foreign_key(
        "fk_forum_topics_accepted_reply",
        "forum_topics",
        "forum_replies",
        ["accepted_reply_id"],
        ["id"],
        ondelete="SET NULL",
    )
    # Backfill historical discussion roots so `unanswered` keeps its old meaning.
    op.execute(
        """
        UPDATE forum_topics AS t
        SET answer_count = (
            SELECT COUNT(*)
            FROM forum_replies AS r
            WHERE r.topic_id = t.id
              AND r.parent_id IS NULL
              AND r.deleted_at IS NULL
        )
        """
    )


def downgrade() -> None:
    op.drop_constraint("fk_forum_topics_accepted_reply", "forum_topics", type_="foreignkey")
    op.drop_index("ix_forum_topics_tenant_kind", table_name="forum_topics")
    op.drop_column("forum_topics", "accepted_reply_id")
    op.drop_column("forum_topics", "answer_count")
    op.drop_column("forum_topics", "kind")
