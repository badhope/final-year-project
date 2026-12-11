"""Point the official Android entry at the 0.3.2 notification build.

Revision ID: 121_toolbox_android_032
Revises: 120_toolbox_android_031
"""

import sqlalchemy as sa

from alembic import op

revision = "121_toolbox_android_032"
down_revision = "120_toolbox_android_031"
branch_labels = None
depends_on = None

_OLD_URL = "https://rubbish.argjiemi.cn/assets/android/Rubbish-Android-0.3.1.apk"
_NEW_URL = "https://rubbish.argjiemi.cn/assets/android/Rubbish-Android-0.3.2.apk"
_OLD_CAVEAT = (
    "0.3.1 版，18.5 MiB，适用于 Android 8.0 及以上。"
    "0.3.0 使用旧签名，需先卸载旧版再安装；账号与云端作品不受影响。"
)
_NEW_CAVEAT = (
    "0.3.2 版，18.8 MiB，适用于 Android 8.0 及以上。"
    "沿用 0.3.1 发布密钥，可直接覆盖升级；后台未读提醒默认关闭，可在账号页开启。"
)
_OLD_SUMMARY = "用网站账号在手机上读论文、逛论坛、投稿审稿；双语界面，平板侧栏，论坛可发图片。"
_NEW_SUMMARY = "用网站账号在手机上读论文、逛论坛、投稿审稿；可选后台未读提醒，带文库、论坛、书架、投稿快捷方式。"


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
            WHERE slug = 'rubbish-android' AND url = :new_url
            """
        ),
        {
            "new_url": _NEW_URL,
            "old_url": _OLD_URL,
            "old_caveat": _OLD_CAVEAT,
            "old_summary": _OLD_SUMMARY,
        },
    )
