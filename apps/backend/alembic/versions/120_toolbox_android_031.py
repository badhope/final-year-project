"""Point the official Android entry at the 0.3.1 full-parity build.

Revision ID: 120_toolbox_android_031
Revises: 119_toolbox_client_category
"""

import sqlalchemy as sa

from alembic import op

revision = "120_toolbox_android_031"
down_revision = "119_toolbox_client_category"
branch_labels = None
depends_on = None

_OLD_URL = "https://rubbish.argjiemi.cn/assets/android/Rubbish-Android-0.3.0.apk"
_NEW_URL = "https://rubbish.argjiemi.cn/assets/android/Rubbish-Android-0.3.1.apk"
_OLD_CAVEAT = "0.3.0 版，18.4 MiB，适用于 Android 8.0 及以上。已安装 0.2.0 的用户可以覆盖升级。"
_NEW_CAVEAT = (
    "0.3.1 版，18.5 MiB，适用于 Android 8.0 及以上。"
    "0.3.0 使用旧签名，需先卸载旧版再安装；账号与云端作品不受影响。"
)
_OLD_SUMMARY = "用网站账号在手机上读论文、管理书架、投稿和审稿。"
_NEW_SUMMARY = "用网站账号在手机上读论文、逛论坛、投稿审稿；双语界面，平板侧栏，论坛可发图片。"


def upgrade() -> None:
    op.get_bind().execute(
        sa.text(
            """
            UPDATE toolbox_items
            SET url = :new_url, caveat = :new_caveat, summary = :new_summary
            WHERE slug = 'rubbish-android' AND url = :old_url
            """
        ),
        {
            "old_url": _OLD_URL,
            "new_url": _NEW_URL,
            "new_caveat": _NEW_CAVEAT,
            "new_summary": _NEW_SUMMARY,
        },
    )


def downgrade() -> None:
    op.get_bind().execute(
        sa.text(
            """
            UPDATE toolbox_items
            SET url = :old_url, caveat = :old_caveat, summary = :old_summary
            WHERE slug = 'rubbish-android' AND url = :old_url
            """
        ),
        {"old_url": _OLD_URL, "old_caveat": _OLD_CAVEAT, "old_summary": _OLD_SUMMARY},
    )
