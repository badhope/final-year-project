"""086 — official verification badge column.

``users.is_verified``：官方认证蓝标的显式开关。编辑部编制（editor /
editor_in_chief）与管理员不需要逐人设置，由 ``app/domain/users/badge.py``
的判定直接带标；这一列给的是「非编制但站方认可」的身份（客座编辑、长期
审稿人、专栏作者）。

默认 false，存量行不变，因此上线后行为只多一条：只有确实带标的人才显示。
"""

from __future__ import annotations

from alembic import op

revision = "086_user_verified"
down_revision = "085_comment_parent"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        "ALTER TABLE users ADD COLUMN IF NOT EXISTS is_verified BOOLEAN NOT NULL DEFAULT false"
    )


def downgrade() -> None:
    op.execute("ALTER TABLE users DROP COLUMN IF EXISTS is_verified")
