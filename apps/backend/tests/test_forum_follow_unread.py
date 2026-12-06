"""关注帖的未读点。

关注一篇文章之后，列表上要么写「关注中」，要么写「有新回复」——后者只在
真有新楼层、而本人还没打开过时亮。规则简单，但很容易写成「关注了就永远
亮」：这里守住「关注当下不算未读」「别人回一条才算」「点开就清」。
"""

from __future__ import annotations

import pytest
from conftest import auth_headers, register_user
from httpx import AsyncClient


async def _topic(client: AsyncClient, user: dict, title: str = "关注未读测试") -> dict:
    r = await client.post(
        "/api/forum/topics",
        json={"title": title, "body": "正文足够长，能正常发出去。"},
        headers=auth_headers(user),
    )
    assert r.status_code == 201, r.text
    return r.json()


@pytest.mark.asyncio
async def test_unread_lights_only_after_new_reply_then_clears(
    client: AsyncClient, test_user: dict
) -> None:
    reader = await register_user(client, email="reader-unread@example.com", username="readerunread")
    topic = await _topic(client, test_user)

    follow = await client.post(
        f"/api/forum/topics/{topic['id']}/follow", headers=auth_headers(reader)
    )
    assert follow.status_code == 200, follow.text
    assert follow.json()["following"] is True

    feed = (
        await client.get(
            "/api/forum/topics",
            params={"sort": "following"},
            headers=auth_headers(reader),
        )
    ).json()
    row = next(t for t in feed["data"] if t["id"] == topic["id"])
    assert row["viewer_unread"] is False, "刚关注时不能算未读"

    reply = await client.post(
        f"/api/forum/topics/{topic['id']}/replies",
        json={"body": "补一条：这个口径和上一段对不上。"},
        headers=auth_headers(test_user),
    )
    assert reply.status_code == 201, reply.text

    feed = (
        await client.get(
            "/api/forum/topics",
            params={"sort": "following"},
            headers=auth_headers(reader),
        )
    ).json()
    row = next(t for t in feed["data"] if t["id"] == topic["id"])
    assert row["viewer_unread"] is True

    read = await client.post(
        f"/api/forum/topics/{topic['id']}/follow/read", headers=auth_headers(reader)
    )
    assert read.status_code == 200, read.text

    feed = (
        await client.get(
            "/api/forum/topics",
            params={"sort": "following"},
            headers=auth_headers(reader),
        )
    ).json()
    row = next(t for t in feed["data"] if t["id"] == topic["id"])
    assert row["viewer_unread"] is False, "点开过就该清掉"

    # 非关注者调用标已读：允许，但不该伪造关注关系
    stranger = await register_user(
        client, email="stranger-unread@example.com", username="strangerun"
    )
    read2 = await client.post(
        f"/api/forum/topics/{topic['id']}/follow/read", headers=auth_headers(stranger)
    )
    assert read2.status_code == 200
    assert read2.json()["following"] is False


@pytest.mark.asyncio
async def test_explore_following_marks_unread_topics(client: AsyncClient, test_user: dict) -> None:
    reader = await register_user(client, email="reader-feed@example.com", username="readerfeed")
    topic = await _topic(client, test_user, title="关注流里的未读点")
    await client.post(f"/api/forum/topics/{topic['id']}/follow", headers=auth_headers(reader))
    await client.post(
        f"/api/forum/topics/{topic['id']}/replies",
        json={"body": "有人接了一句，关注的人该看到未读。"},
        headers=auth_headers(test_user),
    )
    feed = (await client.get("/api/explore/following", headers=auth_headers(reader))).json()
    hit = next(t for t in feed["topics"] if t["id"] == topic["id"])
    assert hit["viewer_unread"] is True
