"""082 — anonymous product funnel events.

- ``product_events``: visit / read_work / search / comment_open /
  comment_submit / submit_start / submit_success.
- Stores a random session id, public path, resource id and a short detail;
  never IP, user agent, account id or raw search query.
- RLS follows ``page_views`` (tenant isolation).

Reversible: dropping the table discards funnel history only; no content
or account data is touched.
"""

from __future__ import annotations

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision = "082_product_events"
down_revision = "081_comment_reader_response"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "product_events",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("tenant_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("event", sa.String(length=40), nullable=False),
        sa.Column("path", sa.String(length=300), nullable=False),
        sa.Column("resource_id", sa.Integer(), nullable=True),
        sa.Column("session_id", sa.String(length=64), nullable=True),
        sa.Column("detail", sa.String(length=120), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenants.id"], ondelete="CASCADE"),
    )
    op.create_index(
        "ix_product_events_tenant_event_created",
        "product_events",
        ["tenant_id", "event", "created_at"],
    )
    op.create_index("ix_product_events_session", "product_events", ["session_id"])

    bind = op.get_bind()
    if bind.dialect.name != "postgresql":
        return
    op.execute("ALTER TABLE product_events ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE product_events FORCE ROW LEVEL SECURITY")
    op.execute(
        """
        CREATE POLICY tenant_isolation ON product_events
            USING (tenant_id::text = current_setting('app.current_tenant_id', true))
            WITH CHECK (tenant_id::text = current_setting('app.current_tenant_id', true))
        """
    )


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("DROP POLICY IF EXISTS tenant_isolation ON product_events")
        op.execute("ALTER TABLE product_events NO FORCE ROW LEVEL SECURITY")
        op.execute("ALTER TABLE product_events DISABLE ROW LEVEL SECURITY")
    op.drop_index("ix_product_events_session", table_name="product_events")
    op.drop_index("ix_product_events_tenant_event_created", table_name="product_events")
    op.drop_table("product_events")
