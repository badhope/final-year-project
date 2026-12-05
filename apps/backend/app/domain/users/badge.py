"""官方认证蓝标的判定口径。

规则只放一处：前台「谁带标」与后台「谁算认证」必须同一套，否则会出现前台显示
已认证、后台查不到依据的情况。

* 编辑部编制（editor / editor_in_chief）与管理员：默认算认证，不必逐人设置；
* 其他身份（客座编辑、长期审稿人、作者）只有 ``users.is_verified`` 为真才显示。
"""

from __future__ import annotations

STAFF_ROLES = ("editor", "editor_in_chief")


def is_verified_badge(
    is_verified: bool | None, role: str | None, is_admin: bool | None
) -> bool:
    if is_verified:
        return True
    if is_admin:
        return True
    return (role or "") in STAFF_ROLES
