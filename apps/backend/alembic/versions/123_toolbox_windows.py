"""Add the official Windows desktop download for existing tenants."""

import sqlalchemy as sa

from alembic import op

revision = "123_toolbox_windows"
down_revision = "122_toolbox_free"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.get_bind().execute(
        sa.text(
            """
            INSERT INTO toolbox_items
                (tenant_id, slug, name, url, category, summary, caveat, tags,
                 sort_order, is_active, created_at)
            SELECT id, 'rubbish-windows', 'Rubbish Windows 版', :url, 'client', :summary, :caveat,
                   'Windows,桌面版,电脑版,x64,MSI,客户端', 1, TRUE, CURRENT_TIMESTAMP
            FROM tenants
            WHERE NOT EXISTS (
                SELECT 1 FROM toolbox_items
                WHERE tenant_id = tenants.id AND slug = 'rubbish-windows'
            )
            ON CONFLICT DO NOTHING
            """
        ),
        {
            "url": "https://rubbish.argjiemi.cn/assets/windows/Rubbish-Windows-0.1.0-x64.msi",
            "summary": "用网站账号在电脑上检索论文、管理云书单、拖入稿件，并排阅读原稿和写审稿意见。",
            "caveat": "0.1.0 版，适用于 x64 Windows 电脑。安装包内含运行时，按当前用户安装。此版未作发布者签名，GitHub Release 提供 SHA-256 校验值。",
        },
    )


def downgrade() -> None:
    # Preserve user edits, usage records and discussions when rolling back the site.
    pass
