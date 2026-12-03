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

from app.core.time import utcnow
from app.domain.catalog.models import Issue, Resource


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
    """SQL conditions a record must satisfy to be publicly visible."""
    moment = now or utcnow()
    return [
        Resource.publication_status == "published",
        or_(Resource.publish_at.is_(None), Resource.publish_at <= moment),
    ]


def in_public_issue(tenant_id: UUID) -> ColumnElement[bool]:
    live_issues = select(Issue.id).where(Issue.tenant_id == tenant_id, Issue.status == "live")
    return or_(Resource.issue_id.is_(None), Resource.issue_id.in_(live_issues))


def is_public(resource: Resource | None, now: datetime | None = None) -> bool:
    """Python-side equivalent of ``public_conditions`` for a loaded row."""
    if resource is None:
        return False
    if resource.publication_status != "published":
        return False
    moment = now or utcnow()
    publish_at = as_aware(resource.publish_at)
    return publish_at is None or publish_at <= moment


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
    "public_conditions",
    "viewer_can_read_bodies",
]
