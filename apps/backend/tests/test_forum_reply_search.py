"""楼层搜索：关键词只在讨论里出现过时，用户也能找得到。

列表接口搜标题和正文，这条接口搜楼层。两件事都要守住：只搜公开主题、
删掉的楼层不出现，跳转要落回那一层。
"""

from __future__ import annotations

import pytest
from conftest import auth_headers
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession


@pytest.mark.asyncio
async def test_reply_search_finds_floor_and_skips_deleted(
    client: AsyncClient, test_user: dict
) -> None:
    topic = (
        await client.post(
            "/api/forum/topics",
            json={"title": "搜索楼层测试", "body": "正文足够长，能正常发出去。"},
            headers=auth_headers(test_user),
        )
    ).json()
    keep = await client.post(
        f"/api/forum/topics/{topic['id']}/replies",
        json={"body": "这里提到 收敛半径 只有半页，后面没证明。"},
        headers=auth_headers(test_user),
    )
    assert keep.status_code == 201, keep.text
    gone = await client.post(
        f"/api/forum/topics/{topic['id']}/replies",
        json={"body": "这条也提到 收敛半径，但马上会被删。"},
        headers=auth_headers(test_user),
    )
    assert gone.status_code == 201, gone.text
    d = await client.delete(
        f"/api/forum/topics/{topic['id']}/replies/{gone.json()['id']}",
        headers=auth_headers(test_user),
    )
    assert d.status_code == 204

    hits = (await client.get("/api/forum/search/replies", params={"q": "收敛半径"})).json()
    ids = {h["reply_id"] for h in hits}
    assert keep.json()["id"] in ids
    assert gone.json()["id"] not in ids
    hit = next(h for h in hits if h["reply_id"] == keep.json()["id"])
    assert hit["topic_id"] == topic["id"]
    assert hit["topic_title"] == "搜索楼层测试"
    assert "收敛半径" in hit["excerpt"]


@pytest.mark.asyncio
async def test_reply_search_ignores_pending_topics(
    client: AsyncClient, test_user: dict, db_session: AsyncSession
) -> None:
    """人工核验中的主题不该被楼层搜索漏出来。"""
    from sqlalchemy import update

    from app.domain.forum.models import ForumTopic

    topic = (
        await client.post(
            "/api/forum/topics",
            json={"title": "待核验里的楼层", "body": "正文足够长，能正常发出去。"},
            headers=auth_headers(test_user),
        )
    ).json()
    reply = await client.post(
        f"/api/forum/topics/{topic['id']}/replies",
        json={"body": "这里有个 洛伦兹吸引子 的说法。"},
        headers=auth_headers(test_user),
    )
    assert reply.status_code == 201

    await db_session.execute(
        update(ForumTopic)
        .where(ForumTopic.id == topic["id"])
        .values(moderation_status="manual_review")
    )
    await db_session.commit()

    hits = (await client.get("/api/forum/search/replies", params={"q": "洛伦兹吸引子"})).json()
    assert all(h["reply_id"] != reply.json()["id"] for h in hits)
