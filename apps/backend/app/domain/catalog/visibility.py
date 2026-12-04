"""Public visibility rules for catalog records.

Two independent gates decide whether a record exists as far as the public is
concerned:

1. ``publication_status == "published"`` — editorial state (draft / in_review
   are never public).
2. ``publish_at`` — scheduled release. A published record whose ``publish_at``
   lies in the future is not yet visible: the issue sits in the editorial
   backlog and goes live on its date.

Keeping both conditions in one helper means every public surface (catalog
list, stats, facets, file, manuscript, comments, SEO, OAI, engagement) uses
the same rule. Divergence here is how a scheduled issue leaks.
"""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import ColumnElement, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.time import utcnow
from app.domain.catalog.models import Issue, Resource

# An archived issue is closed to new work but remains part of the public
# historical record. Draft and scheduled issues stay private.
PUBLIC_ISSUE_STATUSES = ("live", "archived")


def as_aware(value: datetime | None) -> datetime | None:
    """Normalise a stored timestamp to UTC-aware.

    SQLite (tests, local stack) drops tzinfo on round-trip; PostgreSQL returns
    aware values. Comparing naive with aware raises TypeError, so every
    Python-side comparison goes through this helper.
    """
    if value is None:
        return None
    return value if value.tzinfo is not None else value.replace(tzinfo=UTC)


def public_conditions(now: datetime | None = None) -> list[ColumnElement[bool]]:
    """SQL conditions a record must satisfy to be publicly visible.

    Includes the issue gate as well as the record state: an article assigned
    to a draft/scheduled issue is not public even when its own
    ``publication_status``/``publish_at`` say otherwise. Keeping the issue
    condition here means SEO, search, recommendations, forum links, feeds and
    exports cannot drift from the catalog list.

    The issue subquery is correlated to ``Resource.tenant_id`` rather than
    taking a separate tenant argument, so it stays safe when this helper is
    used inside a per-tenant query.
    """
    moment = now or utcnow()
    live_issues = select(Issue.id).where(
        Issue.tenant_id == Resource.tenant_id,
        Issue.status.in_(PUBLIC_ISSUE_STATUSES),
        or_(Issue.publish_at.is_(None), Issue.publish_at <= moment),
    )
    return [
        Resource.publication_status == "published",
        or_(Resource.publish_at.is_(None), Resource.publish_at <= moment),
        or_(Resource.issue_id.is_(None), Resource.issue_id.in_(live_issues)),
    ]


def in_public_issue(tenant_id: UUID, now: datetime | None = None) -> ColumnElement[bool]:
    """SQL gate for an issue that readers may see.

    ``live`` alone is not enough: an issue can be marked live while its own
    ``publish_at`` is still in the future. Keep the same date gate as
    ``public_conditions`` so scheduled issues cannot leak through a stale
    status flag.
    """
    moment = now or utcnow()
    live_issues = select(Issue.id).where(
        Issue.tenant_id == tenant_id,
        Issue.status.in_(PUBLIC_ISSUE_STATUSES),
        or_(Issue.publish_at.is_(None), Issue.publish_at <= moment),
    )
    return or_(Resource.issue_id.is_(None), Resource.issue_id.in_(live_issues))


def is_public(resource: Resource | None, now: datetime | None = None) -> bool:
    """Resource-state half of the public gate for a loaded row.

    This deliberately does not inspect the issue: a loaded ``Resource`` has
    no issue status in memory. Use :func:`is_public_resource` on any path that
    serves bytes or metadata without already applying a SQL issue filter.
    """
    if resource is None:
        return False
    if resource.publication_status != "published":
        return False
    moment = now or utcnow()
    publish_at = as_aware(resource.publish_at)
    return publish_at is None or publish_at <= moment


async def visible_issue_ids(
    db: AsyncSession,
    tenant_id: UUID,
    issue_ids: set[int],
    now: datetime | None = None,
) -> set[int]:
    """Return the subset of ``issue_ids`` that is public right now.

    Batch form used by reading-list rendering. Callers that already hold a
    single resource should use :func:`is_public_resource` instead.
    """
    if not issue_ids:
        return set()
    moment = now or utcnow()
    rows = (
        (
            await db.execute(
                select(Issue.id).where(
                    Issue.tenant_id == tenant_id,
                    Issue.id.in_(issue_ids),
                    Issue.status.in_(PUBLIC_ISSUE_STATUSES),
                    or_(Issue.publish_at.is_(None), Issue.publish_at <= moment),
                )
            )
        )
        .scalars()
        .all()
    )
    return {int(row) for row in rows}


async def is_public_resource(
    db: AsyncSession,
    resource: Resource | None,
    tenant_id: UUID,
    now: datetime | None = None,
) -> bool:
    """Public gate for a single loaded resource, including its issue.

    SQL list/detail paths apply ``public_conditions`` (which already includes
    the issue gate); file, manuscript, comment and reading-list paths must ask
    the same question before serving bytes or metadata. ``is_public`` alone
    cannot answer it because it only sees the resource row.
    """
    if resource is None or not is_public(resource, now):
        return False
    if resource.issue_id is None:
        return True
    return resource.issue_id in await visible_issue_ids(
        db, tenant_id, {int(resource.issue_id)}, now
    )


def viewer_can_read_bodies(viewer: object | None) -> bool:
    """Whether this viewer may read full manuscripts (and anything quoted from them).

    Mirrors the manuscript route: with the auth wall on (production), only a
    signed-in reader opens a body; overseas guests get metadata, abstracts and
    threads. Margin quotes and discovery opening lines are body text, so every
    surface that shows them asks this one question.
    """
    # The wall can be switched from the admin screen, so ask the same policy the
    # wall itself asks; the environment value is only its default.
    from app.core.site_settings import get_access_policy

    return viewer is not None or not get_access_policy().auth_wall_enabled


__all__ = [
    "as_aware",
    "in_public_issue",
    "is_public",
    "is_public_resource",
    "public_conditions",
    "viewer_can_read_bodies",
    "visible_issue_ids",
]
