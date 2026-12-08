"""作者申诉闭环：提交、后台队列、决定、通知与撤回下架。"""

from __future__ import annotations

from conftest import auth_headers, register_user
from httpx import AsyncClient
from sqlalchemy import select

from app.domain.catalog.models import Resource


async def _owned_resource(
    client: AsyncClient,
    admin: dict,
    db_session,
    *,
    owner_id: int,
    title: str,
) -> int:
    payload = {
        "type": "paper",
        "title": title,
        "authors": ["作者"],
        "year": 2026,
        "discipline": "计算机科学",
        "abstract": "用于验证作者申诉闭环的占位摘要。",
    }
    created = await client.post("/api/catalog", json=payload, headers=auth_headers(admin))
    assert created.status_code == 201, created.text
    resource_id = created.json()["id"]
    resource = (
        await db_session.execute(select(Resource).where(Resource.id == resource_id))
    ).scalar_one()
    resource.owner_id = owner_id
    await db_session.commit()
    return resource_id


async def _notifications(client: AsyncClient, user: dict, type_: str) -> list[dict]:
    response = await client.get(
        "/api/notifications",
        params={"page_size": 50},
        headers=auth_headers(user),
    )
    assert response.status_code == 200, response.text
    return [item for item in response.json()["data"] if item["type"] == type_]


async def test_author_submits_appeal_once_and_admin_is_notified(
    client: AsyncClient, admin_user: dict, test_user: dict, db_session
) -> None:
    resource_id = await _owned_resource(
        client, admin_user, db_session, owner_id=int(test_user["user_id"]), title="申诉目标作品"
    )
    reason = "这是一段完整申诉理由：" + "本文的评分与实际内容不符，" * 8
    first = await client.post(
        f"/api/catalog/{resource_id}/appeal",
        json={"kind": "rescore", "reason": reason},
        headers=auth_headers(test_user),
    )
    assert first.status_code == 201, first.text
    body = first.json()
    assert body["status"] == "pending"
    assert body["kind"] == "rescore"
    assert body["resource_title"] == "申诉目标作品"

    second = await client.post(
        f"/api/catalog/{resource_id}/appeal",
        json={"kind": "rescore", "reason": reason},
        headers=auth_headers(test_user),
    )
    assert second.status_code == 409
    assert second.json()["detail"]["code"] == "appeal_exists"

    mine = await client.get("/api/catalog/appeals/mine", headers=auth_headers(test_user))
    assert mine.status_code == 200
    assert [item["id"] for item in mine.json()["items"]] == [body["id"]]

    notifications = await _notifications(client, admin_user, "appeal.created")
    assert any(
        item["related_type"] == "appeal" and item["related_id"] == str(body["id"])
        for item in notifications
    )

    outsider = await register_user(client, email="outsider@example.com", username="outsider")
    denied = await client.post(
        f"/api/catalog/{resource_id}/appeal",
        json={"kind": "withdraw", "reason": reason},
        headers=auth_headers(outsider),
    )
    assert denied.status_code == 403


async def test_admin_accepting_withdrawal_unpublishes_and_notifies_author(
    client: AsyncClient, admin_user: dict, test_user: dict, db_session
) -> None:
    resource_id = await _owned_resource(
        client, admin_user, db_session, owner_id=int(test_user["user_id"]), title="撤回目标作品"
    )
    reason = "这是一段完整申诉理由：" + "作品已经另有安排，请从公开目录撤回。" * 8
    created = await client.post(
        f"/api/catalog/{resource_id}/appeal",
        json={"kind": "withdraw", "reason": reason},
        headers=auth_headers(test_user),
    )
    assert created.status_code == 201, created.text
    appeal_id = created.json()["id"]

    non_admin = await client.patch(
        f"/api/catalog/admin/appeals/{appeal_id}",
        json={
            "status": "accepted",
            "editor_note": "这条决定不应该由普通成员发出，普通账号没有申诉处置权限。",
        },
        headers=auth_headers(test_user),
    )
    assert non_admin.status_code == 403

    decided = await client.patch(
        f"/api/catalog/admin/appeals/{appeal_id}",
        json={
            "status": "accepted",
            "editor_note": "确认撤回申请，作品已从公开目录下架并停止对外展示。",
        },
        headers=auth_headers(admin_user),
    )
    assert decided.status_code == 200, decided.text
    assert decided.json()["status"] == "accepted"

    db_session.expire_all()
    resource = (
        await db_session.execute(select(Resource).where(Resource.id == resource_id))
    ).scalar_one()
    assert resource.publication_status == "draft"

    notifications = await _notifications(client, test_user, "appeal.decision")
    assert any(item["related_id"] == str(appeal_id) for item in notifications)

    again = await client.patch(
        f"/api/catalog/admin/appeals/{appeal_id}",
        json={"status": "rejected", "editor_note": "重复处理应该被拒绝，这条申诉已经有最终结论。"},
        headers=auth_headers(admin_user),
    )
    assert again.status_code == 409
    assert again.json()["detail"]["code"] == "appeal_already_decided"


async def test_rejecting_rescore_keeps_resource_public_and_audits(
    client: AsyncClient, admin_user: dict, test_user: dict, db_session
) -> None:
    resource_id = await _owned_resource(
        client, admin_user, db_session, owner_id=int(test_user["user_id"]), title="重审被驳回作品"
    )
    reason = "这是一段完整申诉理由：" + "评分维度存在明显偏差，请重新核对五项评分。" * 8
    created = await client.post(
        f"/api/catalog/{resource_id}/appeal",
        json={"kind": "rescore", "reason": reason},
        headers=auth_headers(test_user),
    )
    appeal_id = created.json()["id"]

    decided = await client.patch(
        f"/api/catalog/admin/appeals/{appeal_id}",
        json={"status": "rejected", "editor_note": "复核后维持原评分，现有理由不足以支持改判。"},
        headers=auth_headers(admin_user),
    )
    assert decided.status_code == 200, decided.text
    assert decided.json()["status"] == "rejected"

    db_session.expire_all()
    resource = (
        await db_session.execute(select(Resource).where(Resource.id == resource_id))
    ).scalar_one()
    assert resource.publication_status == "published"

    queue = await client.get(
        "/api/catalog/admin/appeals",
        params={"status": "rejected"},
        headers=auth_headers(admin_user),
    )
    assert queue.status_code == 200
    assert any(item["id"] == appeal_id for item in queue.json()["items"])
    assert queue.json()["meta"]["total"] >= 1


async def test_appeal_validation_and_short_reason(
    client: AsyncClient, admin_user: dict, test_user: dict, db_session
) -> None:
    resource_id = await _owned_resource(
        client, admin_user, db_session, owner_id=int(test_user["user_id"]), title="申诉校验作品"
    )
    short = await client.post(
        f"/api/catalog/{resource_id}/appeal",
        json={"kind": "rescore", "reason": "太短"},
        headers=auth_headers(test_user),
    )
    assert short.status_code == 422

    bad_kind = await client.post(
        f"/api/catalog/{resource_id}/appeal",
        json={"kind": "refund", "reason": "这是一段完整申诉理由：" + "理由" * 70},
        headers=auth_headers(test_user),
    )
    assert bad_kind.status_code == 422


async def test_author_correction_becomes_public_record_once_pending(
    client: AsyncClient, admin_user: dict, test_user: dict, db_session
) -> None:
    resource_id = await _owned_resource(
        client, admin_user, db_session, owner_id=int(test_user["user_id"]), title="需要更正的作品"
    )
    payload = {
        "kind": "correction",
        "title": "更正图 2 的样本量标注",
        "reason": "图 2 的样本量原写作 120，实际为 108；结论方向不变，正文与图注需要同步更正。",
    }
    created = await client.post(
        f"/api/catalog/{resource_id}/appeal",
        json=payload,
        headers=auth_headers(test_user),
    )
    assert created.status_code == 201, created.text
    body = created.json()
    assert body["kind"] == "correction"
    assert body["title"] == payload["title"]
    appeal_id = body["id"]

    duplicate_pending = await client.post(
        f"/api/catalog/{resource_id}/appeal",
        json=payload,
        headers=auth_headers(test_user),
    )
    assert duplicate_pending.status_code == 409
    assert duplicate_pending.json()["detail"]["code"] == "appeal_exists"

    reader = await register_user(
        client, email="correction-reader@example.com", username="correctionreader"
    )
    follow = await client.post("/api/authors/作者/follow", headers=auth_headers(reader))
    assert follow.status_code == 200, follow.text

    decided = await client.patch(
        f"/api/catalog/admin/appeals/{appeal_id}",
        json={
            "status": "accepted",
            "editor_note": "已核对作者提供的原始表，样本量确为 108，同意登记更正。",
        },
        headers=auth_headers(admin_user),
    )
    assert decided.status_code == 200, decided.text
    assert decided.json()["status"] == "accepted"

    history = await client.get(
        f"/api/catalog/{resource_id}/history", headers=auth_headers(test_user)
    )
    assert history.status_code == 200, history.text
    events = history.json()["events"]
    assert any(
        event["event_type"] == "correction"
        and event["title"] == payload["title"]
        and event["body"] == payload["reason"]
        for event in events
    )

    # 关注作者的读者收到一张公开更正卡；作者本人只收 appeal.decision，
    # 不额外收到 publication.author_correction，避免同一件事两张卡。
    follower_cards = await _notifications(client, reader, "publication.follower_correction")
    assert any(
        item["related_type"] == "resource" and item["related_id"] == str(resource_id)
        for item in follower_cards
    )
    author_cards = await _notifications(client, test_user, "publication.author_correction")
    assert not author_cards
    decisions = await _notifications(client, test_user, "appeal.decision")
    assert any(item["related_id"] == str(appeal_id) for item in decisions)

    # 更正不是一次性永久锁死：上一次处理完，作者还可以再提下一次更正。
    second = await client.post(
        f"/api/catalog/{resource_id}/appeal",
        json={
            "kind": "correction",
            "title": "补充数据可得性说明",
            "reason": "补充说明匿名化数据可在合理请求下提供，原文漏写了这一段。",
        },
        headers=auth_headers(test_user),
    )
    assert second.status_code == 201, second.text


async def test_correction_cannot_be_registered_when_work_is_not_public(
    client: AsyncClient, admin_user: dict, test_user: dict, db_session
) -> None:
    resource_id = await _owned_resource(
        client, admin_user, db_session, owner_id=int(test_user["user_id"]), title="已下架作品"
    )
    created = await client.post(
        f"/api/catalog/{resource_id}/appeal",
        json={
            "kind": "correction",
            "title": "更正公开记录",
            "reason": "作者补一句更正说明，但作品已经不在公开目录，这条说明不该登记。",
        },
        headers=auth_headers(test_user),
    )
    appeal_id = created.json()["id"]

    db_session.expire_all()
    resource = (
        await db_session.execute(select(Resource).where(Resource.id == resource_id))
    ).scalar_one()
    resource.publication_status = "draft"
    await db_session.commit()

    refused = await client.patch(
        f"/api/catalog/admin/appeals/{appeal_id}",
        json={
            "status": "accepted",
            "editor_note": "作品已经下架，不能只登记公开更正说明；请先恢复公开目录中的作品，再重新处理这条请求。",
        },
        headers=auth_headers(admin_user),
    )
    assert refused.status_code == 409
    mines = await client.get("/api/catalog/appeals/mine", headers=auth_headers(test_user))
    assert any(
        item["id"] == appeal_id and item["status"] == "pending" for item in mines.json()["items"]
    )
