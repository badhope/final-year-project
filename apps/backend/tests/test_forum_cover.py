"""论坛封面：只收站内上传路径，能在列表/详情里读回，作者可换可撤。

外链封面被明确拒绝的理由是安全与真实性：封面会出现在公共列表页，
允许任意外链等于允许第三方在我们的页面上换图、统计访问，甚至把
「图床挂了」变成站点的破图。
"""

from __future__ import annotations

import pytest
from conftest import auth_headers
from httpx import AsyncClient


async def _create(client: AsyncClient, user: dict, **extra) -> dict:
    payload = {"title": "带封面的帖子", "body": "正文足够长，能正常发出去。", **extra}
    r = await client.post("/api/forum/topics", json=payload, headers=auth_headers(user))
    assert r.status_code == 201, r.text
    return r.json()


@pytest.mark.asyncio
async def test_topic_cover_round_trip(client: AsyncClient, test_user: dict) -> None:
    body = await _create(client, test_user, cover_image_url="/uploads/forum/cover-demo.webp")
    assert body["cover_image_url"] == "/uploads/forum/cover-demo.webp"

    detail = await client.get(f"/api/forum/topics/{body['id']}")
    assert detail.json()["cover_image_url"] == "/uploads/forum/cover-demo.webp"
    listed = (await client.get("/api/forum/topics")).json()["data"][0]
    assert listed["cover_image_url"] == "/uploads/forum/cover-demo.webp"


@pytest.mark.asyncio
async def test_topic_cover_accepts_media_upload_url(client: AsyncClient, test_user: dict) -> None:
    """前端上传走 /api/media/images，封面必须接受这个真实会出现的地址。"""
    body = await _create(client, test_user, cover_image_url="/api/media/images/abc123.webp")
    assert body["cover_image_url"] == "/api/media/images/abc123.webp"


@pytest.mark.asyncio
async def test_topic_cover_rejects_offsite_url(client: AsyncClient, test_user: dict) -> None:
    r = await client.post(
        "/api/forum/topics",
        json={
            "title": "外链封面",
            "body": "正文足够长，能正常发出去。",
            "cover_image_url": "https://evil.example.com/x.png",
        },
        headers=auth_headers(test_user),
    )
    assert r.status_code == 422
    assert "站内" in r.text


@pytest.mark.asyncio
async def test_author_can_replace_and_clear_cover(client: AsyncClient, test_user: dict) -> None:
    body = await _create(client, test_user, cover_image_url="/uploads/forum/a.webp")
    topic_id = body["id"]

    patched = await client.patch(
        f"/api/forum/topics/{topic_id}/edit",
        json={"cover_image_url": "/uploads/forum/b.webp"},
        headers=auth_headers(test_user),
    )
    assert patched.status_code == 200, patched.text
    assert patched.json()["cover_image_url"] == "/uploads/forum/b.webp"

    cleared = await client.patch(
        f"/api/forum/topics/{topic_id}/edit",
        json={"cover_image_url": ""},
        headers=auth_headers(test_user),
    )
    assert cleared.status_code == 200, cleared.text
    assert cleared.json()["cover_image_url"] is None


@pytest.mark.asyncio
async def test_bad_cover_edit_leaves_topic_untouched(client: AsyncClient, test_user: dict) -> None:
    body = await _create(client, test_user, cover_image_url="/uploads/forum/a.webp")
    r = await client.patch(
        f"/api/forum/topics/{body['id']}/edit",
        json={"title": "新标题", "cover_image_url": "javascript:alert(1)"},
        headers=auth_headers(test_user),
    )
    assert r.status_code == 422
    detail = await client.get(f"/api/forum/topics/{body['id']}")
    assert detail.json()["title"] == "带封面的帖子"
