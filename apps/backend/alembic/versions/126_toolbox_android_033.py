"""Point the official Android entry at the 0.3.3 registration fix.

Revision ID: 126_toolbox_android_033
Revises: 125_windows_setup
"""

import sqlalchemy as sa

from alembic import op

revision = "126_toolbox_android_033"
down_revision = "125_windows_setup"
branch_labels = None
depends_on = None

_OLD_URL = "https://rubbish.argjiemi.cn/assets/android/Rubbish-Android-0.3.2.apk"
_NEW_URL = "https://rubbish.argjiemi.cn/assets/android/Rubbish-Android-0.3.3.apk"
_OLD_CAVEAT = (
    "0.3.2 版，18.8 MiB，适用于 Android 8.0 及以上。"
    "沿用 0.3.1 发布密钥，可直接覆盖升级；后台未读提醒默认关闭，可在账号页开启。"
)
_NEW_CAVEAT = (
    "0.3.3 版，18.8 MiB，适用于 Android 8.0 及以上。"
    "沿用 0.3.1 发布密钥，可直接覆盖升级；注册按钮不再因表单未填完而置灰，缺项会在点击后提示。"
)
_OLD_SUMMARY = "用网站账号在手机上读论文、逛论坛、投稿审稿；可选后台未读提醒，带文库、论坛、书架、投稿快捷方式。"
_NEW_SUMMARY = "用网站账号在手机上读论文、逛论坛、投稿审稿；注册缺项会直接提示，后台未读提醒与四个桌面快捷方式保留。"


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
