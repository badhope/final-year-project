"""Author workbench: only my action items and comments on my works."""

from __future__ import annotations

from datetime import timedelta

from conftest import auth_headers, register_reviewer, register_user, review_scores
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.time import utcnow
from app.domain.catalog.models import Resource
from app.domain.review.models import ReviewAssignment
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


async def test_profile_cards_match_filtered_submissions_and_distinct_public_works(
    client: AsyncClient, db_session: AsyncSession, admin_user: dict, test_user: dict
) -> None:
    headers = auth_headers(test_user)
    owner = int(test_user["user_id"])
    result = await client.post("/api/catalog", headers=auth_headers(admin_user), json=_SAMPLE)
    assert result.status_code == 201
    work_id = result.json()["id"]
    for state in (
        "pending",
        "under_review",
        "resubmitted",
        "major_revision",
        "minor_revision",
        "rework_requested",
    ):
        await _submission(db_session, owner, status=state)
    for state in ("accepted", "approved"):
        await _submission(db_session, owner, status=state, resource_id=work_id)
    stats = (await client.get("/api/me/profile", headers=headers)).json()["work_stats"]
    for status, key in (("reviewing", "under_review"), ("needs_revision", "revision")):
        page = (
            await client.get("/api/submissions/me", params={"status": status}, headers=headers)
        ).json()
        assert page["meta"]["total"] == stats[key] == 3
    creator = (await client.get("/api/me/creator", headers=headers)).json()
    assert creator["published"] == stats["published"] == 1
    assert [work["id"] for work in creator["works"]] == [work_id]
    resource = await db_session.get(Resource, work_id)
    assert resource
    resource.publication_status = "draft"
    await db_session.commit()
    assert (await client.get("/api/me/profile", headers=headers)).json()["work_stats"][
        "published"
    ] == 0
    assert (await client.get("/api/me/creator", headers=headers)).json()["published"] == 0


async def test_pending_preview_preserves_reviewer_totals_and_full_queue(
    client: AsyncClient, db_session: AsyncSession, admin_user: dict, test_user: dict
) -> None:
    reviewer = await register_reviewer(
        client, admin_user, "preview_reviewer", "preview@example.com"
    )
    resource = await client.post(
        "/api/catalog", headers=auth_headers(admin_user), json={**_SAMPLE, "quality_score": 36}
    )
    assert resource.status_code == 201
    for state in ("pending", "accepted", "declined", "completed", "pending"):
        submission = await _submission(
            db_session,
            int(test_user["user_id"]),
            resource_id=resource.json()["id"],
            content_track="essay",
        )
        db_session.add(
            ReviewAssignment(
                tenant_id=submission.tenant_id,
                submission_id=submission.id,
                reviewer_id=reviewer["user_id"],
                due_date=utcnow() - timedelta(days=1),
                status=state,
            )
        )
    await db_session.commit()
    headers = auth_headers(reviewer)
    full = (await client.get("/api/review/workbench", headers=headers)).json()
    preview = (
        await client.get("/api/review/workbench", headers=headers, params={"pending_preview": 2})
    ).json()
    assert full["pending"]["count"] == preview["pending"]["count"] == 3
    assert full["completed"]["count"] == preview["completed"]["count"] == 1
    assert preview["pending"]["items"] == full["pending"]["items"][:2]
    assert preview["completed"]["items"] == []
    matrix = await client.get(
        f"/api/review/submissions/{submission.id}/matrix", headers=auth_headers(admin_user)
    )
    assert matrix.status_code == 200
    assert matrix.json()["quality_score"] == 36
    assert matrix.json()["assignments"][0]["status"] == "overdue"
    assert matrix.json()["assignments"][0]["username"] == reviewer["username"]
    detail = await client.get(f"/api/submissions/{submission.id}", headers=auth_headers(test_user))
    assert detail.json()["content_track"] == "essay"
    assignment_id = preview["pending"]["items"][0]["assignment_id"]
    accept = await client.post(f"/api/review/assignments/{assignment_id}/accept", headers=headers)
    assert accept.status_code == 200, accept.text
    report = await client.post(
        f"/api/review/assignments/{assignment_id}/submit",
        headers=headers,
        json={
            "recommendation": "accept",
            "scores": review_scores(82),
            "comments_to_author": "The argument is complete and the result can be checked.",
        },
    )
    assert report.status_code == 201, report.text
    refreshed = (
        await client.get("/api/review/workbench", headers=headers, params={"pending_preview": 2})
    ).json()
    assert refreshed["completed"]["count"] == 2
    assert refreshed["pending"]["count"] == 2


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
