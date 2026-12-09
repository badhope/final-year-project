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
