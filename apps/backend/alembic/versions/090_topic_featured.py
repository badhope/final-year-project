"""090 — 主题帖精华标记。

``forum_topics.is_featured``：版主挑出「值得先读」的帖子。跟置顶不同：
置顶是通告位置，精华是内容质量标记，可以有多篇，也不占顶部。

默认 false，存量帖子不变。
"""

from __future__ import annotations

from alembic import op

revision = "090_topic_featured"
down_revision = "089_follow_last_read"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        "ALTER TABLE forum_topics ADD COLUMN IF NOT EXISTS is_featured BOOLEAN NOT NULL DEFAULT FALSE"
    )


def downgrade() -> None:
    op.execute("ALTER TABLE forum_topics DROP COLUMN IF EXISTS is_featured")
