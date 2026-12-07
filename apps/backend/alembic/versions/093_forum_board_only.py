"""093 — make forum_topic.board_id the only board identity.

The forum originally stored a free-form ``category`` string, later added
``forum_boards`` and mirrored the board slug into ``category``. Every topic now
has a board (verified on production: 0 NULL board_id), so the duplicate column
only creates two sources of truth.

This is the backward-compatible phase: backfill ``board_id``, make it NOT NULL,
and make ``category`` nullable so the new code (which no longer writes it) can
run while the old blue slot still serves. ``095_forum_drop_category`` removes
the column only after the old slot has drained.

Revision ID: 093_forum_board_only
Revises: 092_background_jobs
Create Date: 2026-12-06
"""

from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "093_forum_board_only"
down_revision = "092_background_jobs"
branch_labels = None
depends_on = None


def _backfill_board_id(bind: sa.engine.Connection) -> None:
    if bind.dialect.name == "postgresql":
        # forum_topics uses FORCE RLS: the UPDATE must run once per tenant with
        # the transaction-local tenant GUC, otherwise other tenants are filtered.
        tenant_ids = [
            str(row[0]) for row in bind.execute(sa.text("SELECT id FROM tenants")).fetchall()
        ]
        for tenant_id in tenant_ids:
            bind.execute(
                sa.text("SELECT set_config('app.current_tenant_id', :tid, true)"),
                {"tid": tenant_id},
            )
            bind.execute(
                sa.text(
                    """
                    UPDATE forum_topics AS t
                    SET board_id = b.id
                    FROM forum_boards AS b
                    WHERE t.tenant_id = :tid
                      AND b.tenant_id = :tid
                      AND t.board_id IS NULL
                      AND b.slug = t.category
                    """
                ),
                {"tid": tenant_id},
            )
    else:
        # SQLite (tests): no RLS, so a correlated update is enough.
        op.execute(
            """
            UPDATE forum_topics
            SET board_id = (
                SELECT b.id FROM forum_boards AS b
                WHERE b.tenant_id = forum_topics.tenant_id
                  AND b.slug = forum_topics.category
            )
            WHERE board_id IS NULL
            """
        )


def upgrade() -> None:
    bind = op.get_bind()
    _backfill_board_id(bind)

    remaining = bind.execute(
        sa.text("SELECT count(*) FROM forum_topics WHERE board_id IS NULL")
    ).scalar_one()
    if remaining:
        # Never silently pick an arbitrary board: a topic without a board
        # cannot be filtered or moderated correctly.
        raise RuntimeError(f"{remaining} forum topic(s) still have no board; backfill them first")

    if bind.dialect.name == "postgresql":
        op.alter_column("forum_topics", "board_id", existing_type=sa.Integer(), nullable=False)
        op.alter_column(
            "forum_topics", "category", existing_type=sa.String(length=20), nullable=True
        )
    else:
        with op.batch_alter_table("forum_topics") as batch:
            batch.alter_column("board_id", existing_type=sa.Integer(), nullable=False)
            batch.alter_column("category", existing_type=sa.String(length=20), nullable=True)


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute(
            """
            UPDATE forum_topics AS t
            SET category = b.slug
            FROM forum_boards AS b
            WHERE b.id = t.board_id AND b.tenant_id = t.tenant_id AND t.category IS NULL
            """
        )
        op.alter_column(
            "forum_topics",
            "category",
            existing_type=sa.String(length=20),
            nullable=False,
        )
        op.alter_column("forum_topics", "board_id", existing_type=sa.Integer(), nullable=True)
    else:
        op.execute(
            """
            UPDATE forum_topics
            SET category = (
                SELECT b.slug FROM forum_boards AS b
                WHERE b.id = forum_topics.board_id
            )
            WHERE category IS NULL
            """
        )
        with op.batch_alter_table("forum_topics") as batch:
            batch.alter_column("category", existing_type=sa.String(length=20), nullable=False)
            batch.alter_column("board_id", existing_type=sa.Integer(), nullable=True)
