"""工具库条目与讨论帖的关联。

读者在工具页说一句「这个我用过，但 x 不好用」，需要一个挂点。不给外键：
条目下线、改名都不该把讨论一起带走，帖子本身仍然是论坛内容。
"""

import sqlalchemy as sa

from alembic import op

revision = "109_forum_toolbox_link"
down_revision = "108_grants_toolbox"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "forum_topics", sa.Column("toolbox_item_id", sa.Integer(), nullable=True)
    )
    op.create_index(
        "ix_forum_topics_toolbox_item_id",
        "forum_topics",
        ["toolbox_item_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_forum_topics_toolbox_item_id", table_name="forum_topics")
    op.drop_column("forum_topics", "toolbox_item_id")
