"""097 — author-scheduled publication time on submissions.

An author may ask for a work to go live at a specific time after it passes
review.  The submission keeps the requested moment so the editor decision can
copy it onto the catalog row; ``publish_notified_at`` is the scheduler's
one-shot marker for the "work is live" notification.

Revision ID: 097_submission_publish_at
Revises: 096_series_subscriptions
Create Date: 2026-12-07
"""

from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "097_submission_publish_at"
down_revision = "096_series_subscriptions"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "submissions",
        sa.Column("publish_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "submissions",
        sa.Column("publish_notified_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index(
        "ix_submissions_tenant_publish_at",
        "submissions",
        ["tenant_id", "publish_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_submissions_tenant_publish_at", table_name="submissions")
    op.drop_column("submissions", "publish_notified_at")
    op.drop_column("submissions", "publish_at")
