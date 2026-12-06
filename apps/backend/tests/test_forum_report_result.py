"""举报要有回音。

举报之后没下文的站点，用户下次就不举报了，改成在楼里吵。这里只守一条：
举报被处置（成立或驳回）之后，举报人收到一条结果通知，并知道去哪看。
"""

from __future__ import annotations

import pytest
from conftest import auth_headers, register_user
from httpx import AsyncClient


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
