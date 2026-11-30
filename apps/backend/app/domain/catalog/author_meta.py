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

import re
from typing import Any


def _clean_name(value: Any) -> str:
    return str(value or "").strip()


def _normalized_name(value: Any) -> str:
    """去掉空格与标点后的小写串，用于账号名与署名比对。"""
    return re.sub(r"[\W_]+", "", str(value or "").lower(), flags=re.UNICODE)


def _name_tokens(value: Any) -> set[str]:
    return {
        token for token in re.split(r"[\W_]+", str(value or "").lower(), flags=re.UNICODE) if token
    }


def _roles(value: Any, *, position: int) -> list[str]:
    raw = value if isinstance(value, list) else []
    roles = [str(item) for item in raw if str(item) in ("first", "corresponding")]
    if not roles and position == 1:
        roles = ["first"]
    return roles


def normalized_author_meta(
    resource: Any, *, raw_meta: list[Any] | None = None
) -> list[dict[str, Any]]:
    """返回与 ``resource.authors`` 等长、每条至少含 name 的署名位。

    不修改 resource；调用方需要持久化时再写回。已有 authors_meta 的
    额外字段（orcid/affiliation/claimed/user_id…）原样保留。
    ``raw_meta`` 仅供重建时传入候选列表，默认读 resource.authors_meta。
    """
    authors = [_clean_name(name) for name in (getattr(resource, "authors", None) or [])]
    source = raw_meta if raw_meta is not None else (getattr(resource, "authors_meta", None) or [])
    meta: list[dict[str, Any]] = []
    for index, name in enumerate(authors):
        raw = source[index] if index < len(source) else None
        entry = dict(raw) if isinstance(raw, dict) else {}
        # authors 是署名的唯一权威：结构里的 name 只用于内部比对，不能
        # 覆盖展示名，否则后台改作者后会出现“第 1 位还是旧名字”。
        entry["name"] = name
        entry["claimed"] = entry.get("claimed") is True
        if entry.get("user_id") is not None:
            try:
                entry["user_id"] = int(entry["user_id"])
            except (TypeError, ValueError):
                entry.pop("user_id", None)
        entry["roles"] = _roles(entry.get("roles"), position=index + 1)
        meta.append(entry)
    return meta


def sync_author_meta(
    resource: Any, *, preserve_meta: list[dict[str, Any]] | None = None
) -> list[dict[str, Any]]:
    """按当前 ``authors`` 重建 authors_meta 并写回 resource。

    ``preserve_meta`` 用于后台改作者列表：按姓名精确匹配旧署名位，
    保留同一位作者的 claimed/user_id 等字段；新名字从空白位开始。
    不传时沿用 resource.authors_meta 的按位数据。
    """
    if preserve_meta is None:
        meta = normalized_author_meta(resource)
    else:
        by_name = {
            _normalized_name(entry.get("name")): entry
            for entry in preserve_meta
            if isinstance(entry, dict) and _normalized_name(entry.get("name"))
        }
        authors = [_clean_name(name) for name in (getattr(resource, "authors", None) or [])]
        raw = [by_name.get(_normalized_name(name), {}) for name in authors]
        meta = normalized_author_meta(resource, raw_meta=raw)
    resource.authors_meta = meta
    return meta


def mark_position_claimed(
    resource: Any,
    position: int | None,
    user_id: int,
    *,
    user_email: str | None = None,
    user_username: str | None = None,
) -> bool:
    """把 1-based 署名位标记为已绑定；越界时不做任何写入。

    这里刻意不再“夹到有效范围”：越界通常意味着申请提交后作者列表被改过，
    静默绑到最后一位会把认领挂到错的人身上。调用方应自行报 409。
    """
    meta = normalized_author_meta(resource)
    if not meta:
        return False
    pos = position or 1
    if pos < 1 or pos > len(meta):
        return False
    index = pos - 1
    entry = dict(meta[index])
    entry["claimed"] = True
    entry["user_id"] = int(user_id)
    if user_email:
        entry["email"] = user_email
    if user_username:
        entry["username"] = user_username
    meta[index] = entry
    resource.authors_meta = meta
    return True


def mark_owner_position(
    resource: Any,
    *,
    user_id: int,
    username: str | None = None,
    display_name: str | None = None,
    real_name: str | None = None,
    user_email: str | None = None,
) -> int | None:
    """把主归属人在署名列表里的实际位置标成已认领。

    发布物化和存量回填共用。先按显示名、真实姓名、用户名与每个署名位
    做精确/词集合/前后缀匹配；匹配到唯一位置才写。多作者且完全匹配不上
    时不猜第一作者，宁可留空让人工认领。单作者稿没有别的可能，直接算
    第 1 位。
    """
    meta = normalized_author_meta(resource)
    if not meta:
        return None

    # 已经明确属于 owner 的位，不重复写。
    for index, entry in enumerate(meta):
        if entry.get("claimed") is True and entry.get("user_id") == int(user_id):
            return index + 1

    identities: list[str] = []
    for value in (display_name, real_name, username):
        text = _clean_name(value)
        if text and text not in identities:
            identities.append(text)

    scores: list[tuple[int, int]] = []
    for index, entry in enumerate(meta):
        author = _clean_name(entry.get("name"))
        author_norm = _normalized_name(author)
        author_tokens = _name_tokens(author)
        best = 0
        for identity in identities:
            identity_norm = _normalized_name(identity)
            identity_tokens = _name_tokens(identity)
            if not identity_norm or not author_norm:
                continue
            if identity_norm == author_norm or identity_tokens == author_tokens:
                score = 5
            elif identity_tokens and identity_tokens < author_tokens:
                score = 4
            elif len(identity_norm) >= 2 and (
                author_norm.startswith(identity_norm) or author_norm.endswith(identity_norm)
            ):
                score = 3
            elif len(identity_norm) >= 3 and identity_norm in author_norm:
                score = 2
            else:
                score = 0
            best = max(best, score)
        if best:
            scores.append((best, index + 1))

    if scores:
        top = max(score for score, _ in scores)
        winners = [position for score, position in scores if score == top]
        if top >= 3 and len(winners) == 1:
            current = meta[winners[0] - 1]
            if current.get("claimed") and int(current.get("user_id") or 0) != int(user_id):
                # 自动匹配到别人已绑定的位：交给调用方显式处理，不能覆盖。
                return None
            mark_position_claimed(
                resource,
                winners[0],
                user_id,
                user_email=user_email,
                user_username=username,
            )
            return winners[0]

    if len(meta) == 1:
        mark_position_claimed(
            resource,
            1,
            user_id,
            user_email=user_email,
            user_username=username,
        )
        return 1
    return None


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
