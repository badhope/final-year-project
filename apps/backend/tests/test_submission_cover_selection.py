"""作者从站内图库选封面：白名单、清空与状态门禁。"""

from __future__ import annotations

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.submission.models import Submission
from app.models import Tenant


async def _default_tenant(db: AsyncSession) -> Tenant:
    return (await db.execute(select(Tenant).where(Tenant.slug == "default"))).scalar_one()


@pytest.mark.asyncio
async def test_author_can_select_and_clear_library_cover(
    client: AsyncClient, db_session: AsyncSession, test_user: dict
) -> None:
    tenant = await _default_tenant(db_session)
    submission = Submission(
        tenant_id=tenant.id,
        submitted_by=test_user["user_id"],
        status="pending",
        title="封面选择测试",
        type="paper",
        authors=["Test Author"],
        year=2026,
        discipline="humanities",
        tags=[],
        keywords=[],
        jel_codes=[],
        abstract="用于验证图库封面选择的测试稿。",
        preview="用于验证图库封面选择的测试稿。",
    )
    db_session.add(submission)
    await db_session.commit()
    await db_session.refresh(submission)

    headers = {"Authorization": f"Bearer {test_user['token']}"}
    chosen = await client.put(
        f"/api/submissions/{submission.id}/cover",
        json={"cover_image": "/covers/humanities-2.jpg", "opacity": 0.75},
        headers=headers,
    )
    assert chosen.status_code == 200, chosen.text
    assert chosen.json()["cover_image"] == "/covers/humanities-2.jpg"
    assert chosen.json()["cover_opacity"] == 0.75

    # 只传 opacity 时保留当前封面，只改图片不透明度。
    opacity_only = await client.put(
        f"/api/submissions/{submission.id}/cover",
        json={"opacity": 0.6},
        headers=headers,
    )
    assert opacity_only.status_code == 200, opacity_only.text
    assert opacity_only.json()["cover_image"] == "/covers/humanities-2.jpg"
    assert opacity_only.json()["cover_opacity"] == 0.6

    below_range = await client.put(
        f"/api/submissions/{submission.id}/cover",
        json={"opacity": 0.4},
        headers=headers,
    )
    assert below_range.status_code == 422, below_range.text

    # 任意 URL / 跨目录路径都不能写进 Resource.cover_image。
    rejected = await client.put(
        f"/api/submissions/{submission.id}/cover",
        json={"cover_image": "https://evil.example/cover.jpg"},
        headers=headers,
    )
    assert rejected.status_code == 400, rejected.text

    cleared = await client.put(
        f"/api/submissions/{submission.id}/cover",
        json={"cover_image": None},
        headers=headers,
    )
    assert cleared.status_code == 200, cleared.text
    assert cleared.json()["cover_image"] is None


@pytest.mark.asyncio
async def test_cover_selection_is_closed_after_acceptance(
    client: AsyncClient, db_session: AsyncSession, test_user: dict
) -> None:
    tenant = await _default_tenant(db_session)
    submission = Submission(
        tenant_id=tenant.id,
        submitted_by=test_user["user_id"],
        status="accepted",
        title="已接收作品",
        type="paper",
        authors=["Test Author"],
        year=2026,
        discipline="physics",
        tags=[],
        keywords=[],
        jel_codes=[],
        abstract="已接收作品的封面不能再改。",
        preview="已接收作品的封面不能再改。",
    )
    db_session.add(submission)
    await db_session.commit()
    await db_session.refresh(submission)

    response = await client.put(
        f"/api/submissions/{submission.id}/cover",
        json={"cover_image": "/covers/physics-1.jpg"},
        headers={"Authorization": f"Bearer {test_user['token']}"},
    )
    assert response.status_code == 400, response.text
