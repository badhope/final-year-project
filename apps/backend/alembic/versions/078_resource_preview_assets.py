"""resource persistent preview assets

Revision ID: 078_resource_preview_assets
Revises: 077_forum_topic_passages
Create Date: 2026-11-30
"""

from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "078_resource_preview_assets"
down_revision = "077_forum_topic_passages"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "resources",
        sa.Column("preview_docx_path", sa.String(length=500), nullable=True),
    )
    op.add_column(
        "resources",
        sa.Column("preview_pdf_path", sa.String(length=500), nullable=True),
    )
    op.add_column(
        "resources",
        sa.Column("preview_built_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "resources",
        sa.Column("preview_source_sha256", sa.String(length=64), nullable=True),
    )
    op.add_column(
        "resources",
        sa.Column("preview_error", sa.Text(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("resources", "preview_error")
    op.drop_column("resources", "preview_source_sha256")
    op.drop_column("resources", "preview_built_at")
    op.drop_column("resources", "preview_pdf_path")
    op.drop_column("resources", "preview_docx_path")
