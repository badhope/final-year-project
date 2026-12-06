"""精华标记：版主挑「值得先读」，普通用户不能自己给自己加。

置顶是位置（会占顶部），精华是内容标记（可以很多篇）。这里守住三件事：
默认不是精华、版主能开能关、列表 featured 筛选只给精华。
"""

from __future__ import annotations

import pytest
from conftest import auth_headers, register_user
from httpx import AsyncClient


async def _moderator(
    client: AsyncClient, admin_user: dict, name: str = "featuremod"
) -> dict[str, str]:
    mod = await register_user(client, email=f"{name}@example.com", username=name)
    res = await client.post(
        f"/api/admin/users/{mod['user_id']}/roles",
        json={"role": "editor"},
        headers=auth_headers(admin_user),
    )
    assert res.status_code == 201, res.text
    return auth_headers(mod)


async def _topic(client: AsyncClient, user: dict, title: str) -> dict:
    r = await client.post(
        "/api/forum/topics",
        json={"title": title, "body": "正文足够长，能正常发出去。"},
        headers=auth_headers(user),
    )
    assert r.status_code == 201, r.text
    return r.json()


@pytest.mark.asyncio
async def test_only_moderator_can_feature_a_topic(
    client: AsyncClient, test_user: dict, admin_user: dict
) -> None:
    topic = await _topic(client, test_user, "精华测试：一篇值得先读的帖子")
    assert topic["is_featured"] is False

    denied = await client.patch(
        f"/api/forum/topics/{topic['id']}",
        json={"is_featured": True},
        headers=auth_headers(test_user),
    )
    assert denied.status_code == 403

    mod_headers = await _moderator(client, admin_user)
    ok = await client.patch(
        f"/api/forum/topics/{topic['id']}",
        json={"is_featured": True},
        headers=mod_headers,
    )
    assert ok.status_code == 200, ok.text
    assert ok.json()["is_featured"] is True

    featured = (await client.get("/api/forum/topics", params={"sort": "featured"})).json()["data"]
    assert any(t["id"] == topic["id"] for t in featured)
    latest = (await client.get("/api/forum/topics", params={"limit": 20})).json()["data"]
    row = next(t for t in latest if t["id"] == topic["id"])
    assert row["is_featured"] is True
    assert row["is_pinned"] is False, "精华不是置顶，不该占顶部位置"

    off = await client.patch(
        f"/api/forum/topics/{topic['id']}",
        json={"is_featured": False},
        headers=mod_headers,
    )
    assert off.status_code == 200
    featured = (await client.get("/api/forum/topics", params={"sort": "featured"})).json()["data"]
    assert all(t["id"] != topic["id"] for t in featured)
