"""@提及 与 表态通知：注意力要能落到「谁被点到」「谁被赞同」。

两条规则值得单独守住：

- @提及 与「有人回复了本帖」是两种注意力请求，type 必须分开
  （forum.mention / forum.reply），否则「提及」分类会被普通回复淹掉。
- 表态通知对同一接收人、同一目标、同一文案只存在一条：用户可以
  反复点/取消，作者的通知栏不该跟着刷屏。
"""

from __future__ import annotations

import pytest
from conftest import auth_headers, register_user
from httpx import AsyncClient


async def _second_user(client: AsyncClient) -> dict:
    return await register_user(client, email="mention-friend@example.com", username="mentionfriend")


async def _topic(client: AsyncClient, user: dict, title: str = "被提到的人会收到通知") -> dict:
    r = await client.post(
        "/api/forum/topics",
        json={"title": title, "body": "正文足够长，能正常发出去。"},
        headers=auth_headers(user),
    )
    assert r.status_code == 201, r.text
    return r.json()


@pytest.mark.asyncio
async def test_mention_notifies_the_named_user(client: AsyncClient, test_user: dict) -> None:
    friend = await _second_user(client)
    topic = await _topic(client, test_user)

    reply = await client.post(
        f"/api/forum/topics/{topic['id']}/replies",
        json={"body": "@mentionfriend 这篇里提到的方法你试过吗？"},
        headers=auth_headers(test_user),
    )
    assert reply.status_code == 201, reply.text

    inbox = (
        await client.get(
            "/api/notifications", params={"category": "mention"}, headers=auth_headers(friend)
        )
    ).json()
    assert inbox["data"], "被 @ 的人应该在「提及」分类里看到这条"
    assert inbox["data"][0]["type"] == "forum.mention"
    # 「主题:楼层」：点通知要落到具体那一层，而不是整篇顶部。
    related = inbox["data"][0]["related_id"]
    assert inbox["data"][0]["related_type"] == "forum_topic_reply"
    assert related.split(":")[0] == str(topic["id"])
    assert related.split(":")[1] == str(reply.json()["id"])


@pytest.mark.asyncio
async def test_mention_is_not_a_plain_reply(client: AsyncClient, test_user: dict) -> None:
    """提及不能混进「回复」分类，否则分类筛选形同虚设。"""
    friend = await _second_user(client)
    topic = await _topic(client, test_user)
    await client.post(
        f"/api/forum/topics/{topic['id']}/replies",
        json={"body": "@mentionfriend 看见了吗"},
        headers=auth_headers(test_user),
    )

    community = (
        await client.get(
            "/api/notifications", params={"category": "community"}, headers=auth_headers(friend)
        )
    ).json()
    assert all(row["type"] != "forum.mention" for row in community["data"])


@pytest.mark.asyncio
async def test_mention_ignores_email_like_text(client: AsyncClient, test_user: dict) -> None:
    """`a@b.com` 不是提及：邮箱式文本不该给谁发通知。"""
    friend = await _second_user(client)
    topic = await _topic(client, test_user)
    await client.post(
        f"/api/forum/topics/{topic['id']}/replies",
        json={"body": "写信到 someone@mentionfriend 试试"},
        headers=auth_headers(test_user),
    )
    inbox = (
        await client.get(
            "/api/notifications", params={"category": "mention"}, headers=auth_headers(friend)
        )
    ).json()
    assert inbox["data"] == []


@pytest.mark.asyncio
async def test_reaction_notifies_author_once(client: AsyncClient, test_user: dict) -> None:
    friend = await _second_user(client)
    topic = await _topic(client, test_user)
    payload = {"target_type": "topic", "target_id": topic["id"], "kind": "insightful"}

    first = await client.post(
        "/api/forum/reactions/toggle", json=payload, headers=auth_headers(friend)
    )
    assert first.status_code == 200, first.text
    assert first.json()["active"] is True
    assert first.json()["counts"]["insightful"] == 1

    # 取消再点一次：作者只该有一条，不该被反复点刷出两条。
    await client.post("/api/forum/reactions/toggle", json=payload, headers=auth_headers(friend))
    await client.post("/api/forum/reactions/toggle", json=payload, headers=auth_headers(friend))

    inbox = (
        await client.get(
            "/api/notifications", params={"category": "community"}, headers=auth_headers(test_user)
        )
    ).json()
    reactions = [row for row in inbox["data"] if row["type"] == "forum.reaction"]
    assert len(reactions) == 1
    assert "受启发" in reactions[0]["title"]


@pytest.mark.asyncio
async def test_reaction_on_own_topic_does_not_notify(client: AsyncClient, test_user: dict) -> None:
    topic = await _topic(client, test_user)
    await client.post(
        "/api/forum/reactions/toggle",
        json={"target_type": "topic", "target_id": topic["id"], "kind": "agree"},
        headers=auth_headers(test_user),
    )
    inbox = (
        await client.get(
            "/api/notifications", params={"category": "community"}, headers=auth_headers(test_user)
        )
    ).json()
    assert all(row["type"] != "forum.reaction" for row in inbox["data"])


@pytest.mark.asyncio
async def test_bookmark_does_not_notify_author(client: AsyncClient, test_user: dict) -> None:
    """收藏是给自己看的标记，不是给作者的社交信号。"""
    friend = await _second_user(client)
    topic = await _topic(client, test_user)
    await client.post(
        "/api/forum/reactions/toggle",
        json={"target_type": "topic", "target_id": topic["id"], "kind": "bookmark"},
        headers=auth_headers(friend),
    )
    inbox = (
        await client.get(
            "/api/notifications", params={"category": "community"}, headers=auth_headers(test_user)
        )
    ).json()
    assert all(row["type"] != "forum.reaction" for row in inbox["data"])
