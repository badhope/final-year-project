"""1.20.40: 作者署名位纯函数回归。

重点：认领位越界时不能被静默夹到最后一位。
"""

from __future__ import annotations

from types import SimpleNamespace

from app.domain.catalog.author_meta import mark_position_claimed, sync_author_meta


def test_mark_position_claimed_out_of_range_is_noop() -> None:
    resource = SimpleNamespace(
        authors=["Alice", "Bob"],
        authors_meta=[{"name": "Alice"}, {"name": "Bob"}],
    )
    assert (
        mark_position_claimed(resource, 99, 42, user_email="a@example.com", user_username="alice")
        is False
    )
    assert resource.authors_meta == [{"name": "Alice"}, {"name": "Bob"}]


def test_mark_position_claimed_in_range_binds_exact_position() -> None:
    resource = SimpleNamespace(
        authors=["Alice", "Bob"],
        authors_meta=[{"name": "Alice"}, {"name": "Bob"}],
    )
    assert (
        mark_position_claimed(resource, 2, 42, user_email="b@example.com", user_username="bob")
        is True
    )
    assert resource.authors_meta[0].get("claimed") is False
    assert resource.authors_meta[1]["claimed"] is True
    assert resource.authors_meta[1]["user_id"] == 42


def test_sync_preserve_by_name_drops_stale_mismatched_meta() -> None:
    """旧结构长度/姓名对不上时，不能按位继承旧字段（资源 109 的修法）。"""
    resource = SimpleNamespace(
        authors=["Songzi", "Yueyue", "David Wu"],
        authors_meta=[{"name": "长达三年的冰箱潜伏史年幼无知", "orcid": "0000-0002-1825-0097"}],
    )
    sync_author_meta(resource, preserve_meta=list(resource.authors_meta or []))
    assert [entry["name"] for entry in resource.authors_meta] == [
        "Songzi",
        "Yueyue",
        "David Wu",
    ]
    assert all("orcid" not in entry for entry in resource.authors_meta)
