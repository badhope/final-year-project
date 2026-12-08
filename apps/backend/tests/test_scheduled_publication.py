"""Author-scheduled publication: due sweep, visibility gate, one-shot mark."""

from __future__ import annotations

from datetime import timedelta

from conftest import auth_headers
from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.time import utcnow
from app.domain.catalog.models import Resource
from app.domain.catalog.scheduled import (
    mark_author_works_notified,
    publish_due_author_works,
)
from app.domain.catalog.visibility import as_aware
from app.domain.notifications.models import Notification
from app.domain.submission.models import Submission, SubmissionVersion
from app.models import Tenant
from tests.test_catalog import _SAMPLE


async def _make_work(
    client: AsyncClient, admin_user: dict, db: AsyncSession, *, publisher: dict
) -> tuple[Resource, Submission, Tenant]:
    created = await client.post("/api/catalog", headers=auth_headers(admin_user), json=_SAMPLE)
    assert created.status_code == 201
    resource = await db.get(Resource, created.json()["id"])
    assert resource is not None
    tenant = (await db.execute(select(Tenant).where(Tenant.slug == "default"))).scalar_one()
    submission = Submission(
        tenant_id=tenant.id,
        submitted_by=int(publisher["user_id"]),
        status="accepted",
        resource_id=resource.id,
        title=resource.title,
        type="paper",
        authors=["Test Author"],
        year=2026,
        discipline="computer-science",
        tags=[],
        keywords=[],
        jel_codes=[],
        abstract="预约公开测试稿。",
        preview="预约公开测试稿。",
        publish_at=utcnow() - timedelta(minutes=1),
    )
    db.add(submission)
    await db.commit()
    await db.refresh(submission)
    return resource, submission, tenant


async def _notification_count(db: AsyncSession, user_id: int, type_: str) -> int:
    return int(
        (
            await db.execute(
                select(func.count(Notification.id)).where(
                    Notification.user_id == user_id,
                    Notification.type == type_,
                )
            )
        ).scalar_one()
    )


async def test_scheduled_work_notifies_once_when_public(
    client: AsyncClient, db_session: AsyncSession, admin_user: dict, test_user: dict
) -> None:
    resource, submission, tenant = await _make_work(
        client, admin_user, db_session, publisher=test_user
    )
    resource.publish_at = utcnow() - timedelta(minutes=1)
    await db_session.commit()

    stats = await publish_due_author_works(db_session, tenant_id=tenant.id)
    await db_session.commit()
    assert stats == {"due": 1, "notified": 1, "waiting": 0}
    await db_session.refresh(submission)
    assert submission.publish_notified_at is not None
    assert (
        await _notification_count(
            db_session, int(test_user["user_id"]), "publication.author_published"
        )
        == 1
    )

    again = await publish_due_author_works(db_session, tenant_id=tenant.id)
    await db_session.commit()
    assert again["due"] == 0
    assert (
        await _notification_count(
            db_session, int(test_user["user_id"]), "publication.author_published"
        )
        == 1
    )


async def test_scheduled_work_waits_for_visibility(
    client: AsyncClient, db_session: AsyncSession, admin_user: dict, test_user: dict
) -> None:
    resource, submission, tenant = await _make_work(
        client, admin_user, db_session, publisher=test_user
    )
    resource.publish_at = utcnow() - timedelta(minutes=1)
    resource.publication_status = "draft"
    await db_session.commit()

    stats = await publish_due_author_works(db_session, tenant_id=tenant.id)
    await db_session.commit()
    assert stats["waiting"] == 1
    await db_session.refresh(submission)
    assert submission.publish_notified_at is None

    resource.publication_status = "published"
    await db_session.commit()
    stats = await publish_due_author_works(db_session, tenant_id=tenant.id)
    await db_session.commit()
    assert stats["notified"] == 1


async def test_issue_release_mark_prevents_duplicate(
    client: AsyncClient, db_session: AsyncSession, admin_user: dict, test_user: dict
) -> None:
    resource, submission, tenant = await _make_work(
        client, admin_user, db_session, publisher=test_user
    )
    marked = await mark_author_works_notified(
        db_session, tenant_id=tenant.id, resource_ids=[resource.id]
    )
    await db_session.commit()
    assert marked == 1
    await db_session.refresh(submission)
    assert submission.publish_notified_at is not None
    stats = await publish_due_author_works(db_session, tenant_id=tenant.id)
    assert stats["due"] == 0


async def test_editor_accept_copies_schedule_onto_resource(
    client: AsyncClient, db_session: AsyncSession, admin_user: dict, test_user: dict
) -> None:
    tenant = (await db_session.execute(select(Tenant).where(Tenant.slug == "default"))).scalar_one()
    release_at = utcnow() + timedelta(hours=3)
    submission = Submission(
        tenant_id=tenant.id,
        submitted_by=int(test_user["user_id"]),
        status="under_review",
        title="预约三小时后公开的稿子",
        type="paper",
        authors=["Test Author"],
        year=2026,
        discipline="computer-science",
        tags=[],
        keywords=[],
        jel_codes=[],
        abstract="这是一篇用于验证录用时写入排期时间的测试稿。",
        preview="这是一篇用于验证录用时写入排期时间的测试稿。",
        publish_at=release_at,
    )
    db_session.add(submission)
    await db_session.flush()
    for version in (1, 2):
        db_session.add(
            SubmissionVersion(
                tenant_id=tenant.id,
                submission_id=submission.id,
                version=version,
                payload={"title": submission.title},
                created_by=int(test_user["user_id"]),
            )
        )
    await db_session.commit()

    decided = await client.patch(
        f"/api/submissions/{submission.id}/decision",
        json={"decision": "accept", "accept_after_revision": True},
        headers=auth_headers(admin_user),
    )
    assert decided.status_code == 200, decided.text
    body = decided.json()
    assert body["status"] == "accepted"
    assert body["publish_at"] is not None
    resource = await db_session.get(Resource, body["resource_id"])
    assert resource is not None
    assert resource.publish_at is not None
    resource_at = as_aware(resource.publish_at)
    assert resource_at is not None
    assert abs((resource_at - release_at).total_seconds()) < 1
    assert body["publish_notified_at"] is None
