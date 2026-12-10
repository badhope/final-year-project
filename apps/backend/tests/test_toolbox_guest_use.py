"""Guest usage of a toolbox item is counted once without naming the reader."""

from __future__ import annotations

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_guest_tool_use_counts_once(client: AsyncClient, admin_user: dict) -> None:
    headers = {"Authorization": f"Bearer {admin_user['token']}"}
    created = await client.post(
        "/api/toolbox/admin/items",
        json={
            "slug": "anon-used",
            "name": "匿名点",
            "url": "https://example.org/",
            "category": "tool",
            "summary": "用途",
            "caveat": "代价",
        },
        headers=headers,
    )
    assert created.status_code == 201, created.text
    item_id = created.json()["id"]
    first = await client.post(f"/api/toolbox/items/{item_id}/used")
    assert first.status_code == 200, first.text
    assert first.json() == {"used_count": 1, "already": False}
    again = await client.post(f"/api/toolbox/items/{item_id}/used")
    assert again.status_code == 200, again.text
    assert again.json() == {"used_count": 1, "already": True}
    detail = await client.get("/api/toolbox/anon-used")
    assert detail.json()["item"]["used_by_me"] is True
    assert detail.json()["users"] == []
