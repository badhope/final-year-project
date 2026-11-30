"""作者署名位的统一读写。

`resources.authors` 是展示用的姓名数组，`authors_meta` 是与它等长的
结构化署名位：姓名、是否已绑定站内账号、绑定的 user_id/username/email。
本模块只做纯数据整理，不查库；认领与审批负责把它落库。

为什么要单独抽出来：
- 发布物化、认领状态、认领审批三处都必须按同一套规则补齐 authors_meta；
- 任何一处自行拼 dict 都会让「第 2 作者」在 A 接口是未认领、在 B 接口
  变成已认领，最后互相覆盖。
"""

from __future__ import annotations

from typing import Any


def _clean_name(value: Any) -> str:
    return str(value or "").strip()


def _roles(value: Any, *, position: int) -> list[str]:
    raw = value if isinstance(value, list) else []
    roles = [str(item) for item in raw if str(item) in ("first", "corresponding")]
    if not roles and position == 1:
        roles = ["first"]
    return roles


def normalized_author_meta(resource: Any) -> list[dict[str, Any]]:
    """返回与 ``resource.authors`` 等长、每条至少含 name 的署名位。

    不修改 resource；调用方需要持久化时再写回。已有 authors_meta 的
    额外字段（orcid/affiliation/claimed/user_id…）原样保留。
    """
    authors = [_clean_name(name) for name in (getattr(resource, "authors", None) or [])]
    raw_meta = getattr(resource, "authors_meta", None) or []
    meta: list[dict[str, Any]] = []
    for index, name in enumerate(authors):
        raw = raw_meta[index] if index < len(raw_meta) else None
        entry = dict(raw) if isinstance(raw, dict) else {}
        entry["name"] = _clean_name(entry.get("name")) or name
        entry["claimed"] = entry.get("claimed") is True
        if entry.get("user_id") is not None:
            try:
                entry["user_id"] = int(entry["user_id"])
            except (TypeError, ValueError):
                entry.pop("user_id", None)
        entry["roles"] = _roles(entry.get("roles"), position=index + 1)
        meta.append(entry)
    return meta


def sync_author_meta(resource: Any) -> list[dict[str, Any]]:
    """按当前 ``authors`` 重建 authors_meta 并写回 resource。"""
    meta = normalized_author_meta(resource)
    resource.authors_meta = meta
    return meta


def mark_position_claimed(
    resource: Any,
    position: int | None,
    user_id: int,
    *,
    user_email: str | None = None,
    user_username: str | None = None,
) -> None:
    """把 1-based 署名位标记为已绑定；位置越界时夹到有效范围。"""
    meta = normalized_author_meta(resource)
    if not meta:
        return
    pos = position or 1
    index = max(0, min(pos - 1, len(meta) - 1))
    entry = dict(meta[index])
    entry["claimed"] = True
    entry["user_id"] = int(user_id)
    if user_email:
        entry["email"] = user_email
    if user_username:
        entry["username"] = user_username
    meta[index] = entry
    resource.authors_meta = meta


def available_positions(resource: Any, *, skip_owner_primary: bool = False) -> list[dict[str, Any]]:
    """列出仍可被申领的署名位；已绑定账号的位不再开放。

    ``skip_owner_primary`` 用于已有 owner 的存量稿：旧数据没有 authors_meta，
    第一署名位默认就是原提交人，不能再被其他人申领。新发布文章物化时
    已把提交人的实际署名位标成 claimed，不依赖这个兜底。
    """
    meta = normalized_author_meta(resource)
    out: list[dict[str, Any]] = []
    for index, entry in enumerate(meta):
        if entry.get("claimed"):
            continue
        if skip_owner_primary and getattr(resource, "owner_id", None) is not None and index == 0:
            continue
        out.append({"position": index + 1, "name": entry.get("name") or ""})
    return out


def position_is_claimed(resource: Any, position: int) -> bool:
    meta = normalized_author_meta(resource)
    if position < 1 or position > len(meta):
        return False
    return bool(meta[position - 1].get("claimed"))
