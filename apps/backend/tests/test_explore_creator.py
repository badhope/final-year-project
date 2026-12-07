"""发现页、创作者中心与帖子收藏的集成测试。"""

from __future__ import annotations

import pytest
from conftest import auth_headers
from httpx import AsyncClient
from sqlalchemy import select

from app.domain.submission.models import Submission
from app.models import Tenant
from tests.test_catalog import _SAMPLE


async def _publish_for(
    client: AsyncClient, admin_user: dict, db_session, *, user_id: int, title: str
) -> int:
    created = await client.post(
        "/api/catalog",
        json={**_SAMPLE, "title": title, "doi": None},
        headers=auth_headers(admin_user),
    )
    assert created.status_code == 201, created.text
    resource_id = int(created.json()["id"])
    tenant = (await db_session.execute(select(Tenant).where(Tenant.slug == "default"))).scalar_one()
    db_session.add(
        Submission(
            tenant_id=tenant.id,
            submitted_by=user_id,
            status="accepted",
            resource_id=resource_id,
            title=title,
            type="paper",
            authors=["Alice Author"],
            year=2026,
            discipline="computer-science",
            tags=[],
            keywords=[],
            jel_codes=[],
            abstract="用于验证创作数据来源的占位摘要。",
            preview="用于验证创作数据来源的占位摘要。",
        )
    )
    await db_session.commit()
    return resource_id


@pytest.mark.asyncio
async def test_explore_overview_is_public_and_has_shape(client: AsyncClient) -> None:
    r = await client.get("/api/explore/overview")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["stats"]["resources"] == 0
    assert body["top_resources"] == []
    assert body["top_topics"] == []
    assert body["top_authors"] == []
    assert body["top_tags"] == []


@pytest.mark.asyncio
async def test_explore_following_requires_login(client: AsyncClient) -> None:
    assert (await client.get("/api/explore/following")).status_code == 401


@pytest.mark.asyncio
async def test_explore_following_returns_grouped_feeds(
    client: AsyncClient, test_user: dict
) -> None:
    r = await client.get("/api/explore/following", headers=auth_headers(test_user))
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["resources"] == []
    assert body["topics"] == []
    assert body["series"] == []
    assert body["followed_authors"] == 0
    assert body["subscribed_disciplines"] == 0
    assert body["followed_topics"] == 0


@pytest.mark.asyncio
async def test_creator_overview_requires_login_and_returns_zeroes(
    client: AsyncClient, test_user: dict
) -> None:
    assert (await client.get("/api/me/creator")).status_code == 401
    r = await client.get("/api/me/creator", headers=auth_headers(test_user))
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["published"] == 0
    assert body["totals"] == {"reads": 0, "downloads": 0, "saves": 0, "comments": 0}
    assert body["page_views"]["days"] == 30
    assert body["page_views"]["total"] == 0
    assert body["page_views"]["sources"] == []
    assert len(body["page_views"]["daily"]) == 30
    assert body["works"] == []
    assert body["recent_comments"] == []


@pytest.mark.asyncio
async def test_creator_reports_traffic_sources_with_legacy_fallback(
    client: AsyncClient, admin_user: dict, test_user: dict, db_session
) -> None:
    resource_id = await _publish_for(
        client,
        admin_user,
        db_session,
        user_id=int(test_user["user_id"]),
        title="来源统计作品",
    )
    path = f"/catalog/{resource_id}"
    for payload in (
        {"path": path, "source": "home"},
        {"path": path, "source": "search"},
        {"path": path, "source": "following"},
        {"path": path, "source": "external", "referrer": "https://example.com/post"},
        {"path": path},
        {"path": path, "referrer": "/search?q=县域"},
        {"path": path, "referrer": "https://another.example.com/note"},
    ):
        posted = await client.post("/api/telemetry/pageview", json=payload)
        assert posted.status_code == 204, posted.text

    invalid = await client.post("/api/telemetry/pageview", json={"path": path, "source": "twitter"})
    assert invalid.status_code == 422

    for event, session_id in (
        ("read_work", "sess_read_alpha1"),
        ("read_complete", "sess_read_alpha1"),
        ("read_work", "sess_read_beta02"),
        ("read_work", "sess_read_gamma3"),
        ("read_complete", "sess_read_gamma3"),
        ("read_complete", "sess_read_delta4"),
    ):
        recorded = await client.post(
            "/api/telemetry/event",
            json={
                "event": event,
                "path": path,
                "resource_id": resource_id,
                "session_id": session_id,
            },
        )
        assert recorded.status_code == 204, recorded.text

    body = (await client.get("/api/me/creator", headers=auth_headers(test_user))).json()
    sources = {item["key"]: item for item in body["page_views"]["sources"]}
    assert sources["home"]["views"] == 1
    assert sources["search"]["views"] == 2
    assert sources["following"]["views"] == 1
    assert sources["external"]["views"] == 2
    assert sources["direct"]["views"] == 1
    assert sources["search"]["label"] == "搜索"
    assert round(sum(item["percent"] for item in sources.values()), 1) == 100.0
    assert body["completion"] == {"tracked_reads": 4, "completed_reads": 3, "rate": 75.0}
    assert body["works"][0]["read_sessions"] == 4
    assert body["works"][0]["completed_sessions"] == 3
    assert body["works"][0]["completion_rate"] == 75.0

    single = await client.get(
        f"/api/me/resources/{resource_id}/analytics",
        params={"days": 30},
        headers=auth_headers(test_user),
    )
    assert single.status_code == 200, single.text
    detail = single.json()
    assert detail["total_views"] == 7
    assert detail["sources"][0]["key"] == "home"
    assert detail["completion"] == {"tracked_reads": 4, "completed_reads": 3, "rate": 75.0}


@pytest.mark.asyncio
async def test_bookmarked_topics_list_round_trip(client: AsyncClient, test_user: dict) -> None:
    topic = (
        await client.post(
            "/api/forum/topics",
            json={"title": "值得回看的帖子", "body": "收藏后应该出现在列表里。"},
            headers=auth_headers(test_user),
        )
    ).json()

    empty = await client.get("/api/forum/topics/bookmarks", headers=auth_headers(test_user))
    assert empty.status_code == 200
    assert empty.json()["data"] == []

    toggle = await client.post(
        "/api/forum/reactions/toggle",
        json={"target_type": "topic", "target_id": topic["id"], "kind": "bookmark"},
        headers=auth_headers(test_user),
    )
    assert toggle.status_code == 200, toggle.text
    assert toggle.json()["active"] is True

    listed = await client.get("/api/forum/topics/bookmarks", headers=auth_headers(test_user))
    assert listed.status_code == 200
    assert [row["id"] for row in listed.json()["data"]] == [topic["id"]]
