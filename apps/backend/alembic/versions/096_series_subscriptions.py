"""096 — series subscriptions for public reading lists.

A reader can subscribe to a public series and receive one in-app card when the
author adds a new public work. The table is tenant-scoped and protected by the
same RLS policy as the other shared tables.

Revision ID: 096_series_subscriptions
Revises: 095_forum_drop_category
Create Date: 2026-12-07
"""

from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "096_series_subscriptions"
down_revision = "095_forum_drop_category"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "series_subscriptions",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("reading_list_id", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("tenant_id", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(["reading_list_id"], ["reading_lists.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenants.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "tenant_id",
            "user_id",
            "reading_list_id",
            name="uq_series_subscriptions_tenant_user_list",
        ),
    )
    op.create_index(
        "ix_series_subscriptions_user_id", "series_subscriptions", ["user_id"]
    )
    op.create_index(
        "ix_series_subscriptions_reading_list_id",
        "series_subscriptions",
        ["reading_list_id"],
    )

    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("ALTER TABLE series_subscriptions ENABLE ROW LEVEL SECURITY")
        op.execute("ALTER TABLE series_subscriptions FORCE ROW LEVEL SECURITY")
        op.execute(
            """
            CREATE POLICY tenant_isolation ON series_subscriptions
                USING (tenant_id::text = current_setting('app.current_tenant_id', true))
                WITH CHECK (tenant_id::text = current_setting('app.current_tenant_id', true))
            """
        )


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("DROP POLICY IF EXISTS tenant_isolation ON series_subscriptions")
        op.execute("ALTER TABLE series_subscriptions NO FORCE ROW LEVEL SECURITY")
        op.execute("ALTER TABLE series_subscriptions DISABLE ROW LEVEL SECURITY")
    op.drop_index(
        "ix_series_subscriptions_reading_list_id", table_name="series_subscriptions"
    )
    op.drop_index("ix_series_subscriptions_user_id", table_name="series_subscriptions")
    op.drop_table("series_subscriptions")
