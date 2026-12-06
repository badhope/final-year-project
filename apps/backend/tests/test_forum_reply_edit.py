"""楼层编辑 / 软删 / 分页。

写这份测试是因为「回帖发出去了就改不了」是站内最常被提到的摩擦：
作者打错一个字只能再补一条，读者也看不出哪句是后补的。规则定死为

- 改：作者本人或版主；锁帖后只有版主能动；改过留痕（edited_at）。
- 删：软删；被删的是根楼时，下面的回复挂回上一层，不跟着消失。
- 列表：默认一页，`before_id` 往更早翻，`X-Has-More` 说明还有没有。
"""

from __future__ import annotations

import pytest
from conftest import auth_headers, register_user
from httpx import AsyncClient


async def _topic(client: AsyncClient, user: dict, title: str = "楼层能不能改") -> dict:
    r = await client.post(
        "/api/forum/topics",
        json={"title": title, "body": "正文足够长，能正常发出去。"},
        headers=auth_headers(user),
    )
    assert r.status_code == 201, r.text
    return r.json()


async def _reply(client: AsyncClient, user: dict, topic_id: int, body: str) -> dict:
    r = await client.post(
        f"/api/forum/topics/{topic_id}/replies",
        json={"body": body},
        headers=auth_headers(user),
    )
    assert r.status_code == 201, r.text
    return r.json()


@pytest.mark.asyncio
async def test_author_edits_own_reply_and_leaves_a_mark(
    client: AsyncClient, test_user: dict
) -> None:
    topic = await _topic(client, test_user)
    reply = await _reply(client, test_user, topic["id"], "样本量写着 42，但没说怎么抽的。")

    r = await client.patch(
        f"/api/forum/topics/{topic['id']}/replies/{reply['id']}",
        json={"body": "样本量写着 42，抽法是自愿报名，这里要打折。"},
        headers=auth_headers(test_user),
    )
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["body"].startswith("样本量写着 42，抽法")
    assert data["edited_at"] is not None, "改过就要留痕"
    assert data["created_at"] != data["edited_at"]

    listed = (
        await client.get(
            f"/api/forum/topics/{topic['id']}/replies", headers=auth_headers(test_user)
        )
    ).json()
    assert listed[0]["edited_at"] is not None
    assert listed[0]["viewer_can_edit"] is True


@pytest.mark.asyncio
async def test_other_user_cannot_edit_or_delete(client: AsyncClient, test_user: dict) -> None:
    other = await register_user(client, email="reply-other@example.com", username="replyother")
    topic = await _topic(client, test_user)
    reply = await _reply(client, test_user, topic["id"], "这条是作者写的。")

    r = await client.patch(
        f"/api/forum/topics/{topic['id']}/replies/{reply['id']}",
        json={"body": "我替你改一句。"},
        headers=auth_headers(other),
    )
    assert r.status_code == 403
    d = await client.delete(
        f"/api/forum/topics/{topic['id']}/replies/{reply['id']}", headers=auth_headers(other)
    )
    assert d.status_code == 403

    # 旁观者看不到编辑入口
    listed = (await client.get(f"/api/forum/topics/{topic['id']}/replies")).json()
    assert listed[0]["viewer_can_edit"] is False
    assert listed[0]["viewer_can_delete"] is False


@pytest.mark.asyncio
async def test_delete_root_keeps_child_replies_visible(
    client: AsyncClient, test_user: dict
) -> None:
    other = await register_user(client, email="reply-child@example.com", username="replychild")
    topic = await _topic(client, test_user)
    root = await _reply(client, test_user, topic["id"], "根楼：这个结论缺收敛证明。")
    child = await client.post(
        f"/api/forum/topics/{topic['id']}/replies",
        json={"body": "接着根楼说一句：学习率也没给。", "parent_id": root["id"]},
        headers=auth_headers(other),
    )
    assert child.status_code == 201, child.text

    d = await client.delete(
        f"/api/forum/topics/{topic['id']}/replies/{root['id']}", headers=auth_headers(test_user)
    )
    assert d.status_code == 204

    listed = (
        await client.get(
            f"/api/forum/topics/{topic['id']}/replies", headers=auth_headers(test_user)
        )
    ).json()
    ids = [r["id"] for r in listed]
    assert root["id"] not in ids, "删掉的楼层不该还出现在列表里"
    assert child.json()["id"] in ids, "子回复不能跟着消失"
    kept = next(r for r in listed if r["id"] == child.json()["id"])
    assert kept["parent_id"] is None, "根楼没了，子回复挂回顶层"

    topic_after = (await client.get(f"/api/forum/topics/{topic['id']}")).json()
    assert topic_after["reply_count"] == 1


@pytest.mark.asyncio
async def test_replies_paginate_backwards(client: AsyncClient, test_user: dict) -> None:
    topic = await _topic(client, test_user)
    created = []
    for i in range(5):
        created.append(await _reply(client, test_user, topic["id"], f"第 {i + 1} 层"))

    first = await client.get(
        f"/api/forum/topics/{topic['id']}/replies",
        params={"limit": 2},
        headers=auth_headers(test_user),
    )
    assert first.status_code == 200
    assert first.headers["X-Has-More"] == "1"
    page = first.json()
    assert [r["id"] for r in page] == [created[3]["id"], created[4]["id"]], (
        "一页给最近的，顺序仍是正序"
    )

    older = await client.get(
        f"/api/forum/topics/{topic['id']}/replies",
        params={"limit": 2, "before_id": page[0]["id"]},
        headers=auth_headers(test_user),
    )
    assert older.headers["X-Has-More"] == "1"
    assert [r["id"] for r in older.json()] == [created[1]["id"], created[2]["id"]]

    oldest = await client.get(
        f"/api/forum/topics/{topic['id']}/replies",
        params={"limit": 2, "before_id": older.json()[0]["id"]},
        headers=auth_headers(test_user),
    )
    assert oldest.headers["X-Has-More"] == "0"
    assert [r["id"] for r in oldest.json()] == [created[0]["id"]]


@pytest.mark.asyncio
async def test_child_reply_carries_parent_excerpt(client: AsyncClient, test_user: dict) -> None:
    """只挂 parent_id 读者看不出在回哪句，列表里要带被回那句的摘录。"""
    topic = await _topic(client, test_user)
    root = await _reply(client, test_user, topic["id"], "根楼：样本量怎么算的？")
    child = await client.post(
        f"/api/forum/topics/{topic['id']}/replies",
        json={"body": "回根楼：42 是有效样本还是回收问卷数？", "parent_id": root["id"]},
        headers=auth_headers(test_user),
    )
    assert child.status_code == 201, child.text
    assert child.json()["parent_excerpt"] == "根楼：样本量怎么算的？"

    listed = (
        await client.get(
            f"/api/forum/topics/{topic['id']}/replies", headers=auth_headers(test_user)
        )
    ).json()
    excerpt = next(r for r in listed if r["id"] == child.json()["id"])["parent_excerpt"]
    assert excerpt and excerpt.startswith("根楼")

    root_out = next(r for r in listed if r["id"] == root["id"])
    assert root_out["parent_excerpt"] is None, "根楼没有可引用的上一句"
