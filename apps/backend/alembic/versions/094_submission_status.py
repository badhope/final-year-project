"""094 — collapse the historical submission status alias.

``approved`` used to be a synonym of ``accepted``. Production contains no
approved rows, but a self-hosted tenant could; normalize it before the API and
frontend stop accepting the alias.

Revision ID: 094_submission_status
Revises: 093_forum_board_only
Create Date: 2026-12-06
"""

from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "094_submission_status"
down_revision = "093_forum_board_only"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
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
                    "UPDATE submissions SET status = 'accepted' "
                    "WHERE tenant_id = :tid AND status = 'approved'"
                ),
                {"tid": tenant_id},
            )
    else:
        op.execute("UPDATE submissions SET status = 'accepted' WHERE status = 'approved'")


def downgrade() -> None:
    # Data repair is intentionally irreversible: the API no longer emits or
    # accepts ``approved``, so there is no way to tell which accepted rows were
    # originally stored under the alias.
    pass
