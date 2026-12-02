"""1.20.38 回归：共同作者申领 + 自动配齐互评。"""

from __future__ import annotations

from types import SimpleNamespace

from conftest import register_reviewer
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.catalog.author_meta import mark_owner_position, sync_author_meta
from app.domain.catalog.models import Resource
from app.domain.review.models import ReviewAssignment
from app.domain.submission.models import Submission
from app.models import Tenant, User


async def _tenant(db: AsyncSession) -> Tenant:
    return (await db.execute(select(Tenant).where(Tenant.slug == "default"))).scalar_one()


async def test_coauthor_claim_and_approve_keeps_primary_owner(
    client: AsyncClient, db_session: AsyncSession, admin_user: dict, test_user: dict
) -> None:
    tenant = await _tenant(db_session)
    resource = Resource(
        tenant_id=tenant.id,
        title="两位作者的文章",
        type="paper",
        authors=["adminuser", "乙作者"],
        year=2026,
        discipline="computer-science",
        tags=[],
        abstract="abstract body",
        preview="preview",
        publication_status="published",
        owner_id=admin_user["user_id"],
    )
    db_session.add(resource)
    await db_session.commit()
    await db_session.refresh(resource)
    sync_author_meta(resource)
    assert (
        mark_owner_position(
            resource,
            user_id=admin_user["user_id"],
            username=str(admin_user["username"]),
            user_email=str(admin_user["email"]),
        )
        == 1
    )
    await db_session.commit()

    hdr = {"Authorization": f"Bearer {test_user['token']}"}

    # 主归属人自己不再看到申领入口。
    st_owner = await client.get(
        f"/api/catalog/{resource.id}/claim-status",
        headers={"Authorization": f"Bearer {admin_user['token']}"},
    )
    assert st_owner.status_code == 200
    assert st_owner.json()["claimable"] is False

    # 第二位作者可以申领第 2 署名位。
    st = await client.get(f"/api/catalog/{resource.id}/claim-status", headers=hdr)
    body = st.json()
    assert body["claimable"] is True
    assert body["state"] == "coauthor_open"
    assert body["mode"] == "coauthor"
    assert [item["position"] for item in body["author_positions"] if not item["claimed"]] == [2]

    resp = await client.post(
        f"/api/catalog/{resource.id}/claim",
        json={
            "author_position": 2,
            "evidence_type": "manuscript_id",
            "evidence_value": "RUB-A-2603-00634",
            "note": "我是第二作者",
        },
        headers=hdr,
    )
    assert resp.status_code == 200, resp.text
    claim_id = resp.json()["id"]

    st_pending = await client.get(f"/api/catalog/{resource.id}/claim-status", headers=hdr)
    pending_body = st_pending.json()
    assert pending_body["claimable"] is False
    assert pending_body["state"] == "pending_review"
    assert pending_body["author_positions"][1]["pending"] is True

    # 已绑定的位置不能重复申领。
    dup = await client.post(
        f"/api/catalog/{resource.id}/claim",
        json={"author_position": 2},
        headers=hdr,
    )
    assert dup.status_code == 409, dup.text

    decide = await client.post(
        f"/api/admin/claims/{claim_id}/decision",
        json={"action": "approve"},
        headers={"Authorization": f"Bearer {admin_user['token']}"},
    )
    assert decide.status_code == 200, decide.text

    await db_session.refresh(resource)
    assert resource.owner_id == admin_user["user_id"]  # 共同署名不抢主归属
    assert resource.authors_meta is not None
    assert resource.authors_meta[1]["claimed"] is True
    assert resource.authors_meta[1]["user_id"] == test_user["user_id"]

    linked = (
        await db_session.execute(
            select(Submission).where(
                Submission.resource_id == resource.id,
                Submission.submitted_by == test_user["user_id"],
                Submission.status == "accepted",
            )
        )
    ).scalar_one_or_none()
    assert linked is not None  # 乙作者的作品列表能查到这篇


async def test_owner_position_can_be_later_author(
    client: AsyncClient, db_session: AsyncSession, admin_user: dict, test_user: dict
) -> None:
    tenant = await _tenant(db_session)
    resource = Resource(
        tenant_id=tenant.id,
        title="投稿人不是第一作者",
        type="paper",
        authors=["第一作者", "testuser"],
        year=2026,
        discipline="computer-science",
        tags=[],
        abstract="abstract body",
        preview="preview",
        publication_status="published",
        owner_id=test_user["user_id"],
    )
    db_session.add(resource)
    await db_session.commit()
    await db_session.refresh(resource)
    sync_author_meta(resource)
    assert (
        mark_owner_position(
            resource,
            user_id=test_user["user_id"],
            username=str(test_user["username"]),
            user_email=str(test_user["email"]),
        )
        == 2
    )
    await db_session.commit()

    st = await client.get(
        f"/api/catalog/{resource.id}/claim-status",
        headers={"Authorization": f"Bearer {admin_user['token']}"},
    )
    body = st.json()
    assert body["state"] == "coauthor_open"
    assert body["author_positions"][1]["claimed"] is True
    assert body["author_positions"][0]["claimed"] is False


def test_owner_name_match_is_not_forced_to_first_author() -> None:
    resource = SimpleNamespace(
        authors=["佳禾1", "图灵1*"],
        authors_meta=None,
        owner_id=46,
    )
    assert mark_owner_position(resource, user_id=46, username="艾伦图灵", display_name="图灵") == 2
    assert resource.authors_meta[0]["claimed"] is False
    assert resource.authors_meta[1]["claimed"] is True


async def test_auto_assign_prefers_discipline_then_load(
    client: AsyncClient, db_session: AsyncSession, admin_user: dict
) -> None:
    tenant = await _tenant(db_session)

    reviewer_a = await register_reviewer(client, admin_user, "auto_a", "auto_a@example.com")
    reviewer_b = await register_reviewer(client, admin_user, "auto_b", "auto_b@example.com")
    await register_reviewer(client, admin_user, "auto_c", "auto_c@example.com")

    for username, disciplines, affiliation in [
        ("auto_a", ["computer-science"], "甲大学"),
        ("auto_b", ["computer-science"], "乙大学"),
        ("auto_c", ["physics"], "丙大学"),
    ]:
        user = (
            await db_session.execute(select(User).where(User.username == username))
        ).scalar_one()
        user.reviewer_disciplines = disciplines
        user.affiliation = affiliation
    await db_session.commit()

    sub = Submission(
        tenant_id=tenant.id,
        submitted_by=admin_user["user_id"],
        status="pending",
        title="自动配齐测试稿",
        type="paper",
        track="serious",
        authors=["投稿作者"],
        year=2026,
        venue="测试刊",
        discipline="computer-science",
        subdiscipline=None,
        keywords=[],
        jel_codes=[],
        tags=[],
        abstract="这是一篇用于自动配齐互评的测试稿。",
        preview="自动配齐",
    )
    db_session.add(sub)
    await db_session.commit()
    await db_session.refresh(sub)

    resp = await client.post(
        "/api/editor/workbench/auto-assign",
        json={"submission_ids": [sub.id], "reviewers_per_paper": 2, "due_days": 14},
        headers={"Authorization": f"Bearer {admin_user['token']}"},
    )
    assert resp.status_code == 201, resp.text
    data = resp.json()
    assert data["created_count"] == 2

    rows = (
        (
            await db_session.execute(
                select(ReviewAssignment).where(
                    ReviewAssignment.submission_id == sub.id,
                    ReviewAssignment.tenant_id == tenant.id,
                )
            )
        )
        .scalars()
        .all()
    )
    assert len(rows) == 2
    assert {row.reviewer_id for row in rows} == {
        reviewer_a["user_id"],
        reviewer_b["user_id"],
    }
    # 投稿人本人不会被派给自己。
    assert sub.submitted_by not in {row.reviewer_id for row in rows}


async def test_claim_approval_rejects_when_author_at_position_changed(
    client: AsyncClient, db_session: AsyncSession, admin_user: dict, test_user: dict
) -> None:
    """申请提交后作者列表被重排，不能让认领落到新坐这个位子的人身上。"""
    tenant = await _tenant(db_session)
    resource = Resource(
        tenant_id=tenant.id,
        title="作者重排后的认领",
        type="paper",
        authors=["甲作者", "乙作者"],
        year=2026,
        discipline="computer-science",
        tags=[],
        abstract="abstract body",
        preview="preview",
        publication_status="published",
        owner_id=admin_user["user_id"],
    )
    db_session.add(resource)
    await db_session.commit()
    await db_session.refresh(resource)
    sync_author_meta(resource)
    mark_owner_position(
        resource,
        user_id=admin_user["user_id"],
        username=str(admin_user["username"]),
        user_email=str(admin_user["email"]),
    )
    await db_session.commit()

    resp = await client.post(
        f"/api/catalog/{resource.id}/claim",
        json={"author_position": 2},
        headers={"Authorization": f"Bearer {test_user['token']}"},
    )
    assert resp.status_code == 200, resp.text
    claim_id = resp.json()["id"]

    before = list(resource.authors_meta or [])
    resource.authors = ["乙作者", "甲作者"]
    sync_author_meta(resource, preserve_meta=before)
    await db_session.commit()
    await db_session.refresh(resource)

    decide = await client.post(
        f"/api/admin/claims/{claim_id}/decision",
        json={"action": "approve"},
        headers={"Authorization": f"Bearer {admin_user['token']}"},
    )
    assert decide.status_code == 409, decide.text
    assert "变为" in decide.text
    await db_session.refresh(resource)
    assert resource.authors_meta is not None
    assert resource.authors_meta[1]["claimed"] is False


async def test_rejected_claim_can_be_reapplied_without_unique_conflict(
    client: AsyncClient, db_session: AsyncSession, admin_user: dict, test_user: dict
) -> None:
    """被驳回的申请再次提交时复用原行，不能撞唯一约束变成 500。"""
    tenant = await _tenant(db_session)
    resource = Resource(
        tenant_id=tenant.id,
        title="驳回后重新认领",
        type="paper",
        authors=["甲作者", "乙作者"],
        year=2026,
        discipline="computer-science",
        tags=[],
        abstract="abstract body",
        preview="preview",
        publication_status="published",
        owner_id=admin_user["user_id"],
    )
    db_session.add(resource)
    await db_session.commit()
    await db_session.refresh(resource)
    sync_author_meta(resource)
    mark_owner_position(
        resource,
        user_id=admin_user["user_id"],
        username=str(admin_user["username"]),
        user_email=str(admin_user["email"]),
    )
    await db_session.commit()

    hdr = {"Authorization": f"Bearer {test_user['token']}"}
    first = await client.post(
        f"/api/catalog/{resource.id}/claim",
        json={"author_position": 2},
        headers=hdr,
    )
    assert first.status_code == 200, first.text
    claim_id = first.json()["id"]

    rejected = await client.post(
        f"/api/admin/claims/{claim_id}/decision",
        json={"action": "reject", "note": "材料不足"},
        headers={"Authorization": f"Bearer {admin_user['token']}"},
    )
    assert rejected.status_code == 200, rejected.text

    second = await client.post(
        f"/api/catalog/{resource.id}/claim",
        json={"author_position": 2, "evidence_value": "补充材料"},
        headers=hdr,
    )
    assert second.status_code == 200, second.text
    assert second.json()["id"] == claim_id

    from app.domain.catalog.models import AuthorClaim

    rows = (
        (
            await db_session.execute(
                select(AuthorClaim).where(
                    AuthorClaim.resource_id == resource.id,
                    AuthorClaim.user_id == test_user["user_id"],
                )
            )
        )
        .scalars()
        .all()
    )
    assert len(rows) == 1
    assert rows[0].status == "pending"
    assert rows[0].decision_note is None
