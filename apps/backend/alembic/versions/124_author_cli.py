"""Publish the author CLI and remember per-author forum creation requests."""

import sqlalchemy as sa

from alembic import op

revision = "124_author_cli"
down_revision = "123_toolbox_windows"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("forum_topics", sa.Column("client_ref", sa.String(100), nullable=True))
    op.create_index(
        "uq_forum_topic_author_request",
        "forum_topics",
        ["tenant_id", "author_id", "client_ref"],
        unique=True,
    )
    op.execute(
        """INSERT INTO toolbox_items
            (tenant_id, slug, name, url, category, summary, caveat, tags, sort_order, is_active, created_at)
        SELECT id, 'rubbish-cli', 'Rubbish CLI 作者命令行',
            'https://rubbish.argjiemi.cn/assets/cli/Rubbish-CLI-0.1.0.pyz', 'client',
            '在终端投稿、修回、查看公开状态，或在论坛发讨论和提问。每条命令都能由脚本读取结果。',
            '0.1.0 版，需 Python 3.10 或以上。Windows、macOS 和 Linux 共用一个下载包。',
            'CLI,命令行,投稿,论坛,AI,Python', 2, TRUE, CURRENT_TIMESTAMP
        FROM tenants WHERE NOT EXISTS (
            SELECT 1 FROM toolbox_items WHERE tenant_id = tenants.id AND slug = 'rubbish-cli'
        ) ON CONFLICT DO NOTHING"""
    )


def downgrade() -> None:
    op.drop_index("uq_forum_topic_author_request", table_name="forum_topics")
    op.drop_column("forum_topics", "client_ref")
    # Preserve the toolbox entry and its reader discussions.
