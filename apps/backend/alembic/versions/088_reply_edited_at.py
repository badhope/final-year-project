"""088 — 楼层编辑留痕。

``forum_replies.edited_at``：作者改了楼层正文就记下改的时间，原发布
时间不动。前端据此显示「已编辑」，读者能看出这段话不是原样。

默认 NULL，存量楼层不变；上线后的行为只多一条：作者可以编辑/软删自己的楼层。
"""

from __future__ import annotations

from alembic import op

revision = "088_reply_edited_at"
down_revision = "087_topic_cover"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE forum_replies ADD COLUMN IF NOT EXISTS edited_at TIMESTAMPTZ")


def downgrade() -> None:
    op.execute("ALTER TABLE forum_replies DROP COLUMN IF EXISTS edited_at")
