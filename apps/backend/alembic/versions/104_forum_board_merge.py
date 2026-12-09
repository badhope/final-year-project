"""Merge the empty "写作讨论" board into "记录与复盘".

写作讨论只剩一篇版规，点进去是空壳；记录与复盘也只有两篇。两个板块问的
其实是同一件事——怎么写、写完怎么复盘。合并后：

- 旧板块的帖子整体迁到 records，版规置顶并改口称呼；
- 旧板块 ``is_active=false``，不再出现在列表与发帖选择器里；
- records 排到第一位（原 discussion 的位置）。

保留旧行而不是物理删除：历史链接、外键与归档仍然指向它，删行会让这些
路径直接报错；停用只影响展示与发帖。
"""

import sqlalchemy as sa

from alembic import op

revision = "104_forum_board_merge"
down_revision = "103_anon_forum_posting"
branch_labels = None
depends_on = None

MERGE_NOTE = "这个板块已并入「记录与复盘」：写法与材料的问题，在这里继续聊。\n\n"


def upgrade() -> None:
    bind = op.get_bind()
    old_boards = bind.execute(
        sa.text(
            "SELECT id, tenant_id FROM forum_boards "
            "WHERE slug = 'discussion' AND is_active IS TRUE"
        )
    ).all()
    for board_id, tenant_id in old_boards:
        records_id = bind.execute(
            sa.text(
                "SELECT id FROM forum_boards "
                "WHERE tenant_id = :tenant_id AND slug = 'records' "
                "ORDER BY id LIMIT 1"
            ),
            {"tenant_id": tenant_id},
        ).scalar_one_or_none()
        if records_id is None:
            # 没有目标板块就不动，宁可留着空壳也不要丢帖子。
            continue

        bind.execute(
            sa.text(
                "UPDATE forum_topics SET board_id = :records_id "
                "WHERE tenant_id = :tenant_id AND board_id = :board_id"
            ),
            {"records_id": records_id, "tenant_id": tenant_id, "board_id": board_id},
        )

        rules = bind.execute(
            sa.text(
                "SELECT id, title, body FROM forum_topics "
                "WHERE tenant_id = :tenant_id AND board_id = :records_id "
                "AND title LIKE :pattern AND deleted_at IS NULL"
            ),
            {"tenant_id": tenant_id, "records_id": records_id, "pattern": "【版规】%"},
        ).all()
        for topic_id, title, body in rules:
            new_title = (title or "").replace("【版规】写法与材料", "【版规】记录与复盘")
            new_body = body or ""
            if "并入「记录与复盘」" not in new_body:
                new_body = MERGE_NOTE + new_body
            bind.execute(
                sa.text(
                    "UPDATE forum_topics SET title = :title, body = :body, is_pinned = TRUE "
                    "WHERE id = :topic_id"
                ),
                {"title": new_title, "body": new_body, "topic_id": topic_id},
            )

        bind.execute(
            sa.text("UPDATE forum_boards SET is_active = FALSE WHERE id = :board_id"),
            {"board_id": board_id},
        )
        bind.execute(
            sa.text("UPDATE forum_boards SET sort_order = 0 WHERE id = :records_id"),
            {"records_id": records_id},
        )


def downgrade() -> None:
    """Re-open the old board and move its legacy rule back.

    合并前的帖子无法逐一还原（不知道哪些原本在 discussion），这里只把
    板块重新打开、把版规挪回去，其余内容留在 records。
    """
    bind = op.get_bind()
    rows = bind.execute(
        sa.text("SELECT id, tenant_id FROM forum_boards WHERE slug = 'discussion'")
    ).all()
    for board_id, tenant_id in rows:
        bind.execute(
            sa.text("UPDATE forum_boards SET is_active = TRUE WHERE id = :board_id"),
            {"board_id": board_id},
        )
        records_id = bind.execute(
            sa.text(
                "SELECT id FROM forum_boards "
                "WHERE tenant_id = :tenant_id AND slug = 'records' ORDER BY id LIMIT 1"
            ),
            {"tenant_id": tenant_id},
        ).scalar_one_or_none()
        if records_id is None:
            continue
        rules = bind.execute(
            sa.text(
                "SELECT id, title, body FROM forum_topics "
                "WHERE tenant_id = :tenant_id AND board_id = :records_id "
                "AND title LIKE :pattern"
            ),
            {"tenant_id": tenant_id, "records_id": records_id, "pattern": "【版规】记录与复盘%"},
        ).all()
        for topic_id, title, body in rules:
            bind.execute(
                sa.text(
                    "UPDATE forum_topics SET board_id = :board_id, "
                    "title = replace(:title, '【版规】记录与复盘', '【版规】写法与材料'), "
                    "body = replace(:body, :note, ''), is_pinned = FALSE "
                    "WHERE id = :topic_id"
                ),
                {
                    "board_id": board_id,
                    "title": title,
                    "body": body,
                    "note": MERGE_NOTE,
                    "topic_id": topic_id,
                },
            )
