"""举报要有回音。

举报之后没下文的站点，用户下次就不举报了，改成在楼里吵。这里只守一条：
举报被处置（成立或驳回）之后，举报人收到一条结果通知，并知道去哪看。
"""

from __future__ import annotations

import pytest
from conftest import auth_headers, register_user
from httpx import AsyncClient

from tests.test_catalog import _SAMPLE


async def _chief(
    client: AsyncClient, admin_user: dict, name: str = "chiefreport"
) -> dict[str, str]:
    chief = await register_user(client, email=f"{name}@example.com", username=name)
    res = await client.post(
        f"/api/admin/users/{chief['user_id']}/roles",
        json={"role": "chief_editor"},
        headers=auth_headers(admin_user),
    )
    assert res.status_code == 201, res.text
    return auth_headers(chief)


@pytest.mark.asyncio
async def test_reporter_gets_result_after_dismiss(
    client: AsyncClient, test_user: dict, admin_user: dict
) -> None:
    chief_headers = await _chief(client, admin_user)
    topic = (
        await client.post(
            "/api/forum/topics",
            json={"title": "举报回执测试", "body": "正文足够长，能正常发出去。"},
            headers=auth_headers(test_user),
        )
    ).json()
    reporter = await register_user(client, email="reporter-a@example.com", username="reportera")
    report = await client.post(
        "/api/forum/reports",
        json={"topic_id": topic["id"], "reason": "垃圾"},
        headers=auth_headers(reporter),
    )
    assert report.status_code == 201, report.text

    action = await client.patch(
        f"/api/forum/reports/{report.json()['id']}",
        json={"action": "dismiss", "note": "看过，属正常讨论"},
        headers=chief_headers,
    )
    assert action.status_code == 200, action.text

    inbox = (await client.get("/api/notifications", headers=auth_headers(reporter))).json()["data"]
    hit = next(n for n in inbox if n["type"] == "forum.report_result")
    assert "未成立" in hit["title"]
    assert "正常讨论" in (hit["body"] or "")
    assert hit["related_type"] == "forum_topic"
    assert hit["related_id"] == str(topic["id"])


@pytest.mark.asyncio
async def test_reporter_gets_result_after_content_removed(
    client: AsyncClient, test_user: dict, admin_user: dict
) -> None:
    chief_headers = await _chief(client, admin_user, name="chiefreport2")
    topic = (
        await client.post(
            "/api/forum/topics",
            json={"title": "会被撤下的帖子", "body": "正文足够长，能正常发出去。"},
            headers=auth_headers(test_user),
        )
    ).json()
    reporter = await register_user(client, email="reporter-b@example.com", username="reporterb")
    report = await client.post(
        "/api/forum/reports",
        json={"topic_id": topic["id"], "reason": "广告"},
        headers=auth_headers(reporter),
    )
    assert report.status_code == 201, report.text

    action = await client.patch(
        f"/api/forum/reports/{report.json()['id']}",
        json={"action": "remove_content"},
        headers=chief_headers,
    )
    assert action.status_code == 200, action.text

    inbox = (await client.get("/api/notifications", headers=auth_headers(reporter))).json()["data"]
    hit = next(n for n in inbox if n["type"] == "forum.report_result")
    assert "已移除" in hit["title"]
    assert hit["related_id"] == str(topic["id"])


@pytest.mark.asyncio
async def test_batch_dismiss_reports_leaves_content_and_notifies(
    client: AsyncClient, test_user: dict, admin_user: dict
) -> None:
    chief_headers = await _chief(client, admin_user, name="chiefreport3")
    reporter = await register_user(client, email="reporter-c@example.com", username="reporterc")
    ids = []
    topics = []
    for index, reason in enumerate(("广告", "刷屏", "重复灌水")):
        topic = (
            await client.post(
                "/api/forum/topics",
                json={"title": f"批量驳回测试 {index}", "body": "正文足够长，能正常发出去。"},
                headers=auth_headers(test_user),
            )
        ).json()
        topics.append(topic)
        report = await client.post(
            "/api/forum/reports",
            json={"topic_id": topic["id"], "reason": reason},
            headers=auth_headers(reporter),
        )
        assert report.status_code == 201, report.text
        ids.append(report.json()["id"])

    batch = await client.post(
        "/api/forum/reports/batch-dismiss",
        json={"forum_ids": ids, "note": "重复举报，合并驳回"},
        headers=chief_headers,
    )
    assert batch.status_code == 200, batch.text
    assert batch.json()["dismissed"] == 3
    assert batch.json()["skipped"] == []

    still_open = await client.get("/api/forum/reports", headers=chief_headers)
    assert still_open.status_code == 200
    assert all(row["id"] not in ids for row in still_open.json())

    inbox = (await client.get("/api/notifications", headers=auth_headers(reporter))).json()["data"]
    hits = [n for n in inbox if n["type"] == "forum.report_result"]
    assert len(hits) >= 3
    assert "合并驳回" in (hits[0]["body"] or "")

    # 内容没有被批量驳回误删。
    for topic in topics:
        detail = await client.get(
            f"/api/forum/topics/{topic['id']}", headers=auth_headers(test_user)
        )
        assert detail.status_code == 200, detail.text


@pytest.mark.asyncio
async def test_batch_dismiss_mixed_forum_and_content_reports(
    client: AsyncClient, admin_user: dict, test_user: dict
) -> None:
    """论坛举报和评论举报可以同批驳回；评论仍在，举报人各收一条回执。"""
    chief_headers = await _chief(client, admin_user, name="chiefreport4")
    resource_res = await client.post(
        "/api/catalog",
        json={
            **_SAMPLE,
            "title": "批量内容举报基准",
            "abstract": "用于评论举报批量驳回的公开文章摘要。",
        },
        headers=auth_headers(admin_user),
    )
    assert resource_res.status_code == 201, resource_res.text
    resource = resource_res.json()
    comment_ids = []
    content_report_ids = []
    for index in range(2):
        comment = (
            await client.post(
                "/api/comments",
                json={"resource_id": resource["id"], "body": f"会被批量驳回的评论 {index}"},
                headers=auth_headers(admin_user),
            )
        ).json()
        comment_ids.append(comment["id"])
        report = await client.post(
            "/api/forum/content-reports",
            json={
                "target_type": "comment",
                "target_id": comment["id"],
                "reason": f"评论举报 {index}",
            },
            headers=auth_headers(test_user),
        )
        assert report.status_code == 201, report.text
        content_report_ids.append(report.json()["id"])

    topic = (
        await client.post(
            "/api/forum/topics",
            json={"title": "混批论坛帖", "body": "正文足够长，能正常发出去。"},
            headers=auth_headers(admin_user),
        )
    ).json()
    forum_report = await client.post(
        "/api/forum/reports",
        json={"topic_id": topic["id"], "reason": "混批论坛举报"},
        headers=auth_headers(test_user),
    )
    assert forum_report.status_code == 201, forum_report.text

    batch = await client.post(
        "/api/forum/reports/batch-dismiss",
        json={
            "forum_ids": [forum_report.json()["id"]],
            "content_ids": content_report_ids,
            "note": "混批合并驳回",
        },
        headers=chief_headers,
    )
    assert batch.status_code == 200, batch.text
    assert batch.json()["dismissed"] == 1
    assert batch.json()["content_dismissed"] == 2
    assert batch.json()["skipped"] == []
    assert batch.json()["content_skipped"] == []

    queue = (
        await client.get(
            "/api/forum/reports", params={"status_filter": "open"}, headers=chief_headers
        )
    ).json()
    assert all(
        not (row["source"] == "content" and row["id"] in content_report_ids) for row in queue
    )

    still_there = (
        await client.get("/api/comments", params={"resource_id": resource["id"], "page_size": 50})
    ).json()["data"]
    assert {row["id"] for row in still_there} >= set(comment_ids)

    inbox = (await client.get("/api/notifications", headers=auth_headers(test_user))).json()["data"]
    hits = [n for n in inbox if n["type"] == "forum.report_result"]
    assert len(hits) >= 3
    assert all("混批合并驳回" in (hit["body"] or "") for hit in hits[:3])
