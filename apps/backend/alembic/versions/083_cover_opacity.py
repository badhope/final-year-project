"""083 — author-controlled cover opacity.

Both ``submissions`` and ``resources`` gain ``cover_opacity`` in the
0.55–1.0 range.  The submission value is previewed by the author before
publishing and copied to the catalog resource on materialisation.

Existing rows default to 0.90, matching the mobile cover card that shipped
in 1.20.69.  The column is non-null so readers never need a fallback branch.
"""

from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "083_cover_opacity"
down_revision = "082_product_events"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Production may already have the columns if the DDL was applied ahead of
    # the code deploy; keep the migration idempotent on PostgreSQL.
    if op.get_bind().dialect.name == "postgresql":
        for table in ("submissions", "resources"):
            op.execute(
                f"ALTER TABLE {table} ADD COLUMN IF NOT EXISTS "
                "cover_opacity double precision NOT NULL DEFAULT 0.9"
            )
        return
    op.add_column(
        "submissions",
        sa.Column("cover_opacity", sa.Float(), nullable=False, server_default="0.9"),
    )
    op.add_column(
        "resources",
        sa.Column("cover_opacity", sa.Float(), nullable=False, server_default="0.9"),
    )


def downgrade() -> None:
    op.drop_column("resources", "cover_opacity")
    op.drop_column("submissions", "cover_opacity")
