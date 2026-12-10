"""Add the official Android client to each tenant's toolbox."""

import sqlalchemy as sa

from alembic import op

revision = "117_toolbox_android"
down_revision = "116_toolbox_batch6"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.get_bind().execute(
        sa.text(
            """
            INSERT INTO toolbox_items
                (tenant_id, slug, name, url, category, summary, caveat, tags,
                 sort_order, is_active, created_at)
            SELECT id, 'rubbish-android', 'Rubbish 安卓版', :url, 'tool', :summary, :caveat,
                   'Android,安卓版,APK,客户端', 0, TRUE, CURRENT_TIMESTAMP
            FROM tenants
            WHERE NOT EXISTS (
                SELECT 1 FROM toolbox_items
                WHERE tenant_id = tenants.id AND slug = 'rubbish-android'
            )
            ON CONFLICT DO NOTHING
            """
        ),
        {
            "url": "https://rubbish.argjiemi.cn/assets/android/Rubbish-Android-0.3.0.apk",
            "summary": "用网站账号在手机上读论文、管理书架、投稿和审稿。",
            "caveat": "0.3.0 版，18.4 MiB，适用于 Android 8.0 及以上。已安装 0.2.0 的用户可以覆盖升级。",
        },
    )


def downgrade() -> None:
    # Older clients can still open the primary URL. Preserve edits, uses and linked discussions.
    pass
