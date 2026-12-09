"""工具库公开接口：只读、分类计数、按词过滤。"""

from __future__ import annotations

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_toolbox_is_public_and_grouped(client: AsyncClient) -> None:
    r = await client.get("/api/toolbox")
    assert r.status_code == 200, r.text
    body = r.json()
    assert isinstance(body["items"], list)
    keys = [c["key"] for c in body["categories"]]
    assert keys == ["finder", "tool", "data", "course"]


@pytest.mark.asyncio
async def test_toolbox_category_filter_accepted(client: AsyncClient) -> None:
    r = await client.get("/api/toolbox", params={"category": "tool"})
    assert r.status_code == 200
    assert all(item["category"] == "tool" for item in r.json()["items"])


@pytest.mark.asyncio
async def test_toolbox_search_accepts_words(client: AsyncClient) -> None:
    r = await client.get("/api/toolbox", params={"q": "文献"})
    assert r.status_code == 200


@pytest.mark.asyncio
async def test_admin_can_create_and_delete_item(
    client: AsyncClient, admin_user: dict
) -> None:
    headers = {"Authorization": f"Bearer {admin_user['token']}"}
    payload = {
        "slug": "test-tool-x",
        "name": "测试工具",
        "url": "https://example.org/",
        "category": "tool",
        "summary": "一句用途。",
        "caveat": "一句代价。",
        "tags": "测试",
        "sort_order": 9,
    }
    created = await client.post("/api/toolbox/admin/items", json=payload, headers=headers)
    assert created.status_code == 201, created.text
    item_id = created.json()["id"]

    public = await client.get("/api/toolbox")
    assert any(i["slug"] == "test-tool-x" for i in public.json()["items"])

    patched = await client.patch(
        f"/api/toolbox/admin/items/{item_id}",
        json={"summary": "改过的用途。", "is_active": False},
        headers=headers,
    )
    assert patched.status_code == 200
    assert patched.json()["summary"] == "改过的用途。"

    public_again = await client.get("/api/toolbox")
    assert not any(i["slug"] == "test-tool-x" for i in public_again.json()["items"])

    removed = await client.delete(f"/api/toolbox/admin/items/{item_id}", headers=headers)
    assert removed.status_code == 204


@pytest.mark.asyncio
async def test_create_requires_caveat(client: AsyncClient, admin_user: dict) -> None:
    headers = {"Authorization": f"Bearer {admin_user['token']}"}
    r = await client.post(
        "/api/toolbox/admin/items",
        json={
            "slug": "no-caveat",
            "name": "没有代价",
            "url": "https://example.org/",
            "category": "tool",
            "summary": "一句用途。",
            "caveat": "   ",
        },
        headers=headers,
    )
    assert r.status_code == 422


@pytest.mark.asyncio
async def test_normal_user_cannot_manage(client: AsyncClient, test_user: dict) -> None:
    headers = {"Authorization": f"Bearer {test_user['token']}"}
    r = await client.get("/api/toolbox/admin/items", headers=headers)
    assert r.status_code == 403


@pytest.mark.asyncio
async def test_used_counter_counts_once_per_actor(
    client: AsyncClient, admin_user: dict
) -> None:
    headers = {"Authorization": f"Bearer {admin_user['token']}"}
    created = await client.post(
        "/api/toolbox/admin/items",
        json={
            "slug": "used-test",
            "name": "计数测试",
            "url": "https://example.org/",
            "category": "tool",
            "summary": "一句用途。",
            "caveat": "一句代价。",
        },
        headers=headers,
    )
    assert created.status_code == 201, created.text
    item_id = created.json()["id"]

    first = await client.post(f"/api/toolbox/items/{item_id}/used", headers=headers)
    assert first.status_code == 200, first.text
    assert first.json() == {"used_count": 1, "already": False}

    again = await client.post(f"/api/toolbox/items/{item_id}/used", headers=headers)
    assert again.json() == {"used_count": 1, "already": True}

    listed = await client.get("/api/toolbox")
    row = next(i for i in listed.json()["items"] if i["slug"] == "used-test")
    assert row["used_count"] == 1
    assert row["used_by_me"] is False  # 这次请求是匿名视角

    listed_as_user = await client.get("/api/toolbox", headers=headers)
    row2 = next(i for i in listed_as_user.json()["items"] if i["slug"] == "used-test")
    assert row2["used_by_me"] is True


@pytest.mark.asyncio
async def test_toolbox_reports_recent_tool_board_threads(
    client: AsyncClient, test_user: dict, db_session
) -> None:
    # 测试库里板块按需落地，先显式保证默认板块存在
    from sqlalchemy import select

    from app.core.bootstrap import ensure_default_forum_boards
    from app.models import Tenant

    tenant = (await db_session.execute(select(Tenant))).scalars().first()
    assert tenant is not None
    await ensure_default_forum_boards(db_session, tenant.id)
    created = await client.post(
        "/api/forum/topics",
        json={
            "title": "[工具] 三个文献管理工具的实际取舍",
            "body": "Zotero 的那个坑，我先记一笔。",
            "board_slug": "tools",
        },
        headers={"Authorization": f"Bearer {test_user['token']}"},
    )
    assert created.status_code in (200, 201), created.text

    body = (await client.get("/api/toolbox")).json()
    titles = [d["title"] for d in body["discussions"]]
    assert "[工具] 三个文献管理工具的实际取舍" in titles
    assert len(titles) <= 3
