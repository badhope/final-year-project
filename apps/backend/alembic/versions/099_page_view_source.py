"""099 — classify first-party page views by entry source.

The frontend now sends a small enum (home/search/following/series/internal/
external/direct) on same-tab navigation.  Older rows stay NULL and are still
classified from ``referrer`` when creator analytics reads them.

Revision ID: 099_page_view_source
Revises: 098_appeal_correction
Create Date: 2026-12-07
"""

from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "099_page_view_source"
down_revision = "098_appeal_correction"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("page_views", sa.Column("source", sa.String(length=20), nullable=True))


def downgrade() -> None:
    op.drop_column("page_views", "source")
