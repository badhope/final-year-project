"""Add a "资源与工具" board for shared academic resources.

站点是写作与讨论社区，但读者之间一直在私下交换「哪个数据库好用、哪个
工具能省一步」。这类信息放在「研究杂谈」里会被真问题淹没，放在站务里
又不对味。单开一个扁平板块，标题前缀约定分类：

    [网站] [工具] [数据集] [文献库] [课程]

老租户由迁移插入，新租户由 ``BOARD_TREE`` 种子创建。
"""

import sqlalchemy as sa

from alembic import op

revision = "105_forum_tools_board"
down_revision = "104_forum_board_merge"
branch_labels = None
depends_on = None

SLUG = "tools"
NAME = "资源与工具"
DESCRIPTION = (
    "网站、工具、数据集、文献库与课程。标题带 [网站] [工具] [数据集] [文献库] [课程]，"
    "说清它替你省了哪一步、哪里会卡住。"
)
SORT_ORDER = 4


def upgrade() -> None:
    bind = op.get_bind()
    tenants = bind.execute(sa.text("SELECT id FROM tenants")).all()
    for (tenant_id,) in tenants:
        exists = bind.execute(
            sa.text("SELECT 1 FROM forum_boards WHERE tenant_id = :tenant_id AND slug = :slug"),
            {"tenant_id": tenant_id, "slug": SLUG},
        ).scalar_one_or_none()
        if exists:
            continue
        # 先把后面的板块让出一格，新板块才有位置插在「研究杂谈」之后。
        bind.execute(
            sa.text(
                "UPDATE forum_boards SET sort_order = sort_order + 1 "
                "WHERE tenant_id = :tenant_id AND sort_order >= :sort_order"
            ),
            {"tenant_id": tenant_id, "sort_order": SORT_ORDER},
        )
        bind.execute(
            sa.text(
                "INSERT INTO forum_boards "
                "(tenant_id, parent_id, slug, name, description, sort_order, is_active, created_at) "
                "VALUES (:tenant_id, NULL, :slug, :name, :description, :sort_order, TRUE, CURRENT_TIMESTAMP)"
            ),
            {
                "tenant_id": tenant_id,
                "slug": SLUG,
                "name": NAME,
                "description": DESCRIPTION,
                "sort_order": SORT_ORDER,
            },
        )


def downgrade() -> None:
    bind = op.get_bind()
    topics = bind.execute(
        sa.text(
            "SELECT count(*) FROM forum_topics t "
            "JOIN forum_boards b ON b.id = t.board_id "
            "WHERE b.slug = :slug AND t.deleted_at IS NULL"
        ),
        {"slug": SLUG},
    ).scalar_one()
    if topics:
        raise RuntimeError(f"资源与工具板块仍有 {topics} 条帖，先人工迁移再降级")
    bind.execute(sa.text("DELETE FROM forum_boards WHERE slug = :slug"), {"slug": SLUG})
