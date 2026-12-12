"""Move the official Windows download to the versioned setup executable."""

import sqlalchemy as sa

from alembic import op

revision = "125_windows_setup"
down_revision = "124_author_cli"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.get_bind().execute(
        sa.text("""
            UPDATE toolbox_items SET url = :new_url,
                tags = replace(tags, ',MSI,', ',EXE,set.exe,'),
                caveat = CASE WHEN caveat = :old_note THEN :new_note ELSE caveat END
            WHERE slug = 'rubbish-windows' AND url = :old_url
        """),
        {
            "old_url": "https://rubbish.argjiemi.cn/assets/windows/Rubbish-Windows-0.1.0-x64.msi",
            "new_url": "https://rubbish.argjiemi.cn/assets/windows/0.1.1/set.exe",
            "old_note": "0.1.0 版，适用于 x64 Windows 电脑。安装包内含运行时，按当前用户安装。此版未作发布者签名，GitHub Release 提供 SHA-256 校验值。",
            "new_note": "0.1.1 版，适用于 x64 Windows 10（内部版本 19041 或以上）及 Windows 11。安装包内含运行时，按当前用户安装。此版未作发布者签名，GitHub Release 提供 SHA-256 校验值。",
        },
    )


def downgrade() -> None:
    # The previous download was withdrawn. Preserve the working link on rollback.
    pass
