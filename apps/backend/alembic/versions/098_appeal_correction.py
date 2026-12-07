"""098 — author correction requests reuse the appeal queue.

A correction is an author request, not an automatic rewrite: the editor still
approves it, then the public event is appended.  ``title`` carries the short
public label shown in "版本与公开记录"; withdraw/rescore appeals leave it null.

Revision ID: 098_appeal_correction
Revises: 097_submission_publish_at
Create Date: 2026-12-07
"""

from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "098_appeal_correction"
down_revision = "097_submission_publish_at"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("appeals", sa.Column("title", sa.String(length=120), nullable=True))


def downgrade() -> None:
    op.drop_column("appeals", "title")
