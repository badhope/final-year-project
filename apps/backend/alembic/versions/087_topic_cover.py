"""087 — optional cover image for forum topics.

``forum_topics.cover_image_url``：帖子可选的一张封面。列表页用它做缩略图，
详情页用它做头图；没有封面的帖子保持原样（纯文字头图不会被硬凑一张图）。

只存站内上传路径（``/uploads/...`` 或旧 ``/api/forum/images/...``），
外链一律拒绝：外链会在别人删图后变破图，也绕过了图片的 MIME/魔数校验。

默认 NULL，存量帖子不变，上线后的行为只多一条：作者可以给帖子配封面。
"""

from __future__ import annotations

from alembic import op

revision = "087_topic_cover"
down_revision = "086_user_verified"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        "ALTER TABLE forum_topics ADD COLUMN IF NOT EXISTS cover_image_url VARCHAR(300)"
    )


def downgrade() -> None:
    op.execute("ALTER TABLE forum_topics DROP COLUMN IF EXISTS cover_image_url")
