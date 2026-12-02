"""author claim stores the claimed author name

Revision ID: 079_author_claim_name
Revises: 078_resource_preview_assets
Create Date: 2026-12-01
"""

from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "079_author_claim_name"
down_revision = "078_resource_preview_assets"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 申请提交后作者列表仍可能被编辑部调整；只存位次会在重排后把
    # 审批绑到另一个同名位之外的人身上。存一份姓名用于审批时复核。
    op.add_column(
        "author_claims",
        sa.Column("claimed_author_name", sa.String(length=200), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("author_claims", "claimed_author_name")
