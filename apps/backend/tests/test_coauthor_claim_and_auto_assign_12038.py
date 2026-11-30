"""1.20.38 回归：共同作者申领 + 自动配齐互评。"""

from __future__ import annotations

from conftest import register_reviewer
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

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
