"""Author workbench: only my action items and comments on my works."""

from __future__ import annotations

from conftest import auth_headers, register_user
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.catalog.models import Resource
from app.domain.submission.models import Submission
from app.models import Tenant
from tests.test_catalog import _SAMPLE


async def _submission(db: AsyncSession, user_id: int, **overrides) -> Submission:
    tenant = (await db.execute(select(Tenant).where(Tenant.slug == "default"))).scalar_one()
    data = {
        "tenant_id": tenant.id,
        "submitted_by": user_id,
        "status": "under_review",
        "title": "作者工作台测试稿",
        "type": "paper",
        "authors": ["Test Author"],
        "year": 2026,
        "discipline": "computer-science",
        "tags": [],
        "keywords": [],
        "jel_codes": [],
        "abstract": "这是一篇用于验证作者工作台的测试稿。",
        "preview": "这是一篇用于验证作者工作台的测试稿。",
    }
    data.update(overrides)
    row = Submission(**data)
    db.add(row)
    await db.commit()
    await db.refresh(row)
    return row


async def test_author_workbench_lists_actions_and_unanswered_comments(
    client: AsyncClient,
    db_session: AsyncSession,
    admin_user: dict,
    test_user: dict,
) -> None:
    created = await client.post(
        "/api/catalog",
        json={**_SAMPLE, "title": "作者工作台评论目标"},
        headers=auth_headers(admin_user),
    )
    assert created.status_code == 201
    resource_id = created.json()["id"]
    resource = (
        await db_session.execute(select(Resource).where(Resource.id == resource_id))
    ).scalar_one()
    resource.owner_id = int(test_user["user_id"])
    await db_session.commit()

    action = await _submission(
        db_session, int(test_user["user_id"]), status="major_revision", resource_id=resource_id
    )
    await _submission(
        db_session, int(test_user["user_id"]), status="under_review", title="还在审的稿"
    )
    await _submission(
        db_session, int(test_user["user_id"]), status="accepted", title="已经公开的稿"
    )

    reader = await register_user(
        client, email="author-workbench-reader@example.com", username="aw_reader"
    )
    comment = await client.post(
        "/api/comments",
        json={"resource_id": resource_id, "body": "这条留言需要作者回应"},
        headers=auth_headers(reader),
    )
    assert comment.status_code == 201

    r = await client.get("/api/submissions/me/workbench", headers=auth_headers(test_user))
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["counts"]["total"] == 3
    assert body["counts"]["major_revision"] == 1
    assert body["counts"]["revision"] == 1
    assert body["needs_action_count"] == 1
    assert body["needs_action"][0]["submission_id"] == action.id
    assert body["needs_action"][0]["action_label"] == "按互评意见做大改"
    assert body["unanswered_comment_count"] == 1
    assert body["unanswered_comments"][0]["comment_id"] == comment.json()["id"]
    assert body["unanswered_comments"][0]["body_excerpt"] == "这条留言需要作者回应"
