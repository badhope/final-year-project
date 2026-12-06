"""089 — 关注帖的已读位置。

``forum_topic_follows.last_read_at``：用户上次打开这篇帖子的时间。
之后有新楼层（``last_reply_at`` 更晚）就在列表上打未读点，点开即清。

默认 NULL，存量关注视作「没读过」；上线后第一条访问会把它补上。
"""

from __future__ import annotations

from alembic import op

revision = "089_follow_last_read"
down_revision = "088_reply_edited_at"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE forum_topic_follows ADD COLUMN IF NOT EXISTS last_read_at TIMESTAMPTZ")


def downgrade() -> None:
    op.execute("ALTER TABLE forum_topic_follows DROP COLUMN IF EXISTS last_read_at")
