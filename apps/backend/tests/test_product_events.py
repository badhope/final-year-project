"""Product funnel telemetry tests: anonymous event + admin aggregation."""

from __future__ import annotations

from conftest import auth_headers
from httpx import AsyncClient


async def _event(
    client: AsyncClient,
    *,
    event: str,
    session_id: str,
    path: str = "/catalog/1",
    resource_id: int | None = 1,
) -> None:
    r = await client.post(
        "/api/telemetry/event",
        json={
            "event": event,
            "path": path,
            "resource_id": resource_id,
            "session_id": session_id,
        },
    )
    assert r.status_code == 204


async def test_product_events_are_counted_by_distinct_session(
    client: AsyncClient, admin_user: dict
) -> None:
    # 同一会话只算一次漏斗步骤；另一会话只到阅读就停了。
    await _event(client, event="visit", session_id="sess_alpha_0001", path="/")
    await _event(client, event="read_work", session_id="sess_alpha_0001")
    await _event(client, event="read_complete", session_id="sess_alpha_0001")
    await _event(
        client, event="submit_start", session_id="sess_alpha_0001", path="/submissions/new"
    )
    await _event(client, event="visit", session_id="sess_beta_0002", path="/")
    await _event(client, event="read_work", session_id="sess_beta_0002")
    # 未登记事件不写入，也不出现在漏斗里。
    await _event(client, event="not_a_real_event", session_id="sess_gamma_0003")

    r = await client.get("/api/admin/analytics/summary?days=7", headers=auth_headers(admin_user))
    assert r.status_code == 200
    funnel = r.json()["funnel"]
    by_key = {row["key"]: row for row in funnel}
    assert by_key["visit"]["sessions"] == 2
    assert by_key["read_work"]["sessions"] == 2
    assert by_key["read_complete"]["sessions"] == 1
    assert by_key["submit_start"]["sessions"] == 1
    assert by_key["submit_success"]["sessions"] == 0


async def test_product_event_rejects_offsite_path_and_bad_session(
    client: AsyncClient, admin_user: dict
) -> None:
    # 站外路径静默丢弃；坏 session 记录事件但不再计入去重会话。
    await _event(client, event="visit", session_id="sess_delta_0004", path="https://evil.test/")
    await _event(client, event="read_work", session_id="bad session!", path="/catalog/1")

    r = await client.get("/api/admin/analytics/summary?days=7", headers=auth_headers(admin_user))
    funnel = r.json()["funnel"]
    by_key = {row["key"]: row for row in funnel}
    assert by_key["visit"]["total"] == 0
    assert by_key["read_work"]["total"] == 1
    assert by_key["read_work"]["sessions"] == 0


async def test_editor_brief_is_copyable_and_admin_only(
    client: AsyncClient, admin_user: dict
) -> None:
    await _event(client, event="visit", session_id="sess_brief_0005", path="/")
    await _event(client, event="read_work", session_id="sess_brief_0005")

    anonymous = await client.get("/api/admin/editor-brief")
    assert anonymous.status_code in (401, 403)

    r = await client.get("/api/admin/editor-brief?days=7", headers=auth_headers(admin_user))
    assert r.status_code == 200
    body = r.json()
    assert body["period"]["end"]
    assert body["metrics"]["submissions"] == 0
    assert len(body["funnel"]) == 6
    assert body["actions"]
    assert "# 本周编辑简报" in body["summary_markdown"]
    assert "访问：1" in body["summary_markdown"]
