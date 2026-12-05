"""一层楼回复：只能挂顶层评论、跨资源不行、列表能还原父子关系。"""

from __future__ import annotations

from conftest import auth_headers, register_user
from httpx import AsyncClient

from tests.test_catalog import _SAMPLE


async def _resource(client: AsyncClient, admin_user: dict, title: str) -> int:
    r = await client.post(
        "/api/catalog", json={**_SAMPLE, "title": title}, headers=auth_headers(admin_user)
    )
    assert r.status_code == 201
    return r.json()["id"]


async def _comment(
    client: AsyncClient, rid: int, body: str, token: str, parent_id: int | None = None
):
    payload = {"resource_id": rid, "body": body}
    if parent_id is not None:
        payload["parent_id"] = parent_id
    return await client.post(
        "/api/comments", json=payload, headers={"Authorization": f"Bearer {token}"}
    )


async def test_reply_is_attached_to_top_level_comment(
    client: AsyncClient, admin_user: dict
) -> None:
    reader = await register_user(client, email="thread-a@example.com", username="thread_a")
    rid = await _resource(client, admin_user, "Thread Root")
    root = await _comment(client, rid, "这个结论的样本量够吗？", reader["token"])
    assert root.status_code == 201
    root_id = root.json()["id"]

    reply = await _comment(client, rid, "我也想问这一点。", reader["token"], parent_id=root_id)
    assert reply.status_code == 201
    body = reply.json()
    assert body["parent_id"] == root_id

    listing = (await client.get(f"/api/comments?resource_id={rid}")).json()["data"]
    by_id = {row["id"]: row for row in listing}
    assert by_id[root_id]["parent_id"] is None
    assert by_id[body["id"]]["parent_id"] == root_id


async def test_reply_to_reply_is_rejected(client: AsyncClient, admin_user: dict) -> None:
    reader = await register_user(client, email="thread-b@example.com", username="thread_b")
    rid = await _resource(client, admin_user, "Thread Depth")
    root_id = (await _comment(client, rid, "顶层", reader["token"])).json()["id"]
    reply_id = (
        await _comment(client, rid, "第一层回复", reader["token"], parent_id=root_id)
    ).json()["id"]

    deep = await _comment(client, rid, "第二层回复", reader["token"], parent_id=reply_id)
    assert deep.status_code == 422
    assert "顶层" in deep.json()["detail"]


async def test_reply_to_foreign_or_missing_comment_is_404(
    client: AsyncClient, admin_user: dict
) -> None:
    reader = await register_user(client, email="thread-c@example.com", username="thread_c")
    rid_a = await _resource(client, admin_user, "Thread A")
    rid_b = await _resource(client, admin_user, "Thread B")
    root_a = (await _comment(client, rid_a, "A 的评论", reader["token"])).json()["id"]

    # 挂在别的资源的评论上：按「不存在」处理，不泄露是否真有这条评论
    cross = await _comment(client, rid_b, "跨资源回复", reader["token"], parent_id=root_a)
    assert cross.status_code == 404

    ghost = await _comment(client, rid_b, "回复不存在的评论", reader["token"], parent_id=999999)
    assert ghost.status_code == 404


async def test_reply_is_visible_to_anonymous_readers(client: AsyncClient, admin_user: dict) -> None:
    reader = await register_user(client, email="thread-d@example.com", username="thread_d")
    rid = await _resource(client, admin_user, "Thread Public")
    root_id = (await _comment(client, rid, "匿名也该看得到这条回复链", reader["token"])).json()[
        "id"
    ]
    await _comment(client, rid, "回复也要公开", reader["token"], parent_id=root_id)

    listing = (await client.get(f"/api/comments?resource_id={rid}")).json()["data"]
    assert len(listing) == 2
    assert {row["parent_id"] for row in listing} == {None, root_id}
