"""091 — 主题帖浏览计数。

``forum_topics.view_count``：详情页被打开的次数。「活跃」排序原来只看回复数，
零回复的长贴会一直沉底；加上浏览用作权重（回复 ×2 + 浏览），至少让「很多人
点进去看过」这件事进入排序。只做排序信号，不做作者侧阅读量展示。

默认 0，存量帖子从零开始。
"""

from __future__ import annotations

from alembic import op

revision = "091_topic_view_count"
down_revision = "090_topic_featured"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        "ALTER TABLE forum_topics ADD COLUMN IF NOT EXISTS view_count INTEGER NOT NULL DEFAULT 0"
    )


def downgrade() -> None:
    op.execute("ALTER TABLE forum_topics DROP COLUMN IF EXISTS view_count")
