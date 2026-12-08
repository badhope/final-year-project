"""Author-scheduled single-work publication.

``Submission.publish_at`` is a promise the author made to themselves: after
review passes, the work should become visible at that moment.  Visibility
itself is already enforced by ``catalog.visibility.public_conditions`` — this
module only closes the loop that a scheduled work is announced once, when it
is actually readable.

Why a separate sweep: the release scheduler only knows issue manifests.  A
single accepted work has no manifest, so without this job it would silently
appear at ``publish_at`` with no notification to the author or followers.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, cast
from uuid import UUID

from sqlalchemy import CursorResult, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger
from app.core.time import utcnow
from app.domain.catalog.models import Resource
from app.domain.catalog.visibility import is_public_resource
from app.domain.follows.fanout import notify_publication
from app.domain.submission.models import Submission

logger = get_logger("rubbish.scheduled_publication")


async def publish_due_author_works(
    db: AsyncSession, *, tenant_id: UUID, now: datetime | None = None
) -> dict[str, int]:
    """Notify once for accepted works whose scheduled moment has passed.

    A row is left pending when the resource is still hidden by its issue (for
    example a draft issue): the notification must follow actual visibility,
    not the author's clock.  If the work was published immediately instead,
    the accept path marks it and this sweep never sees it.
    """
    moment = now or utcnow()
    stmt = (
        select(Submission)
        .where(
            Submission.tenant_id == tenant_id,
            Submission.status == "accepted",
            Submission.publish_at.is_not(None),
            Submission.publish_at <= moment,
            Submission.publish_notified_at.is_(None),
        )
        .order_by(Submission.publish_at.asc(), Submission.id.asc())
        .limit(200)
    )
    if db.get_bind().dialect.name == "postgresql":
        # 与手工“立即公开”并发时，只让一个执行者拿到这一行。另一个跳过，
        # 不会给同一篇作品发两张“已上线”卡。
        stmt = stmt.with_for_update(skip_locked=True)
    due = list((await db.execute(stmt)).scalars().all())

    stats = {"due": len(due), "notified": 0, "waiting": 0}
    for entry in due:
        if not entry.resource_id:
            stats["waiting"] += 1
            continue
        resource = (
            await db.execute(
                select(Resource).where(
                    Resource.id == entry.resource_id,
                    Resource.tenant_id == tenant_id,
                )
            )
        ).scalar_one_or_none()
        if resource is None:
            stats["waiting"] += 1
            continue
        if not await is_public_resource(db, resource, tenant_id, moment):
            stats["waiting"] += 1
            continue
        await notify_publication(
            db,
            tenant_id=tenant_id,
            resources=[resource],
            notify_authors=True,
            event_type="published",
        )
        entry.publish_notified_at = moment
        stats["notified"] += 1
        logger.info(
            "author_scheduled_work_published",
            submission_id=entry.id,
            resource_id=resource.id,
        )
    return stats


async def mark_author_works_notified(
    db: AsyncSession, *, tenant_id: UUID, resource_ids: list[int], now: datetime | None = None
) -> int:
    """Mark scheduled submissions already announced by an issue release.

    An accepted work can belong to an issue.  The release scheduler announces
    every resource in the issue; without this marker the per-work sweep would
    later send a duplicate card to the same author and followers.
    """
    if not resource_ids:
        return 0
    result = await db.execute(
        update(Submission)
        .where(
            Submission.tenant_id == tenant_id,
            Submission.resource_id.in_(resource_ids),
            Submission.publish_at.is_not(None),
            Submission.publish_notified_at.is_(None),
        )
        .values(publish_notified_at=now or utcnow())
    )
    return int(cast(CursorResult[Any], result).rowcount or 0)


__all__ = ["mark_author_works_notified", "publish_due_author_works"]
