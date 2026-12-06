"""浏览计数：只给别人的打开计数，作者自己刷新不算。

「活跃」排序原来只看回复数，零回复的帖子容易一直沉底。浏览数作为权重
进入排序，但这东西很容易被自己刷，所以至少先把作者自己排除掉。
"""

from __future__ import annotations

import pytest
from conftest import auth_headers, register_user
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_view_count_ignores_author_and_counts_readers(
    client: AsyncClient, test_user: dict
) -> None:
    topic = (
        await client.post(
            "/api/forum/topics",
            json={"title": "浏览计数测试", "body": "正文足够长，能正常发出去。"},
            headers=auth_headers(test_user),
        )
    ).json()
    assert topic["view_count"] == 0

    # 作者自己打开两次：不算浏览
    for _ in range(2):
        await client.get(f"/api/forum/topics/{topic['id']}", headers=auth_headers(test_user))

    reader = await register_user(client, email="view-reader@example.com", username="viewreader")
    for _ in range(2):
        r = await client.get(f"/api/forum/topics/{topic['id']}", headers=auth_headers(reader))
        assert r.status_code == 200

    # 匿名也算一次
    await client.get(f"/api/forum/topics/{topic['id']}")

    detail = (
        await client.get(f"/api/forum/topics/{topic['id']}", headers=auth_headers(test_user))
    ).json()
    assert detail["view_count"] == 3
