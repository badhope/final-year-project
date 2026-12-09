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
