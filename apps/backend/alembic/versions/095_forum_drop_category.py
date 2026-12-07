"""095 — drop the duplicate forum category column after the old slot drains.

Migration 093 made ``forum_topics.category`` nullable and stopped the new code
from reading or writing it. This migration removes the column. It must run only
after the previous blue/green slot (1.20.x) has stopped, otherwise old workers
still issuing ``SELECT ... category`` would fail. ``ops/deploy-zero.sh`` accepts
``ALEMBIC_TARGET`` for exactly this two-phase release.

Revision ID: 095_forum_drop_category
Revises: 094_submission_status
Create Date: 2026-12-06
"""

from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "095_forum_drop_category"
down_revision = "094_submission_status"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.drop_column("forum_topics", "category")
    else:
        with op.batch_alter_table("forum_topics") as batch:
            batch.drop_column("category")


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.add_column(
            "forum_topics",
            sa.Column("category", sa.String(length=20), nullable=True),
        )
        op.execute(
            """
            UPDATE forum_topics AS t
            SET category = b.slug
            FROM forum_boards AS b
            WHERE b.id = t.board_id AND b.tenant_id = t.tenant_id
            """
        )
        op.alter_column(
            "forum_topics",
            "category",
            existing_type=sa.String(length=20),
            nullable=False,
        )
    else:
        with op.batch_alter_table("forum_topics") as batch:
            batch.add_column(sa.Column("category", sa.String(length=20), nullable=True))
        op.execute(
            """
            UPDATE forum_topics
            SET category = (
                SELECT b.slug FROM forum_boards AS b
                WHERE b.id = forum_topics.board_id
            )
            """
        )
        with op.batch_alter_table("forum_topics") as batch:
            batch.alter_column("category", existing_type=sa.String(length=20), nullable=False)
