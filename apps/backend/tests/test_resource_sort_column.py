"""`resources.sort_at`：生成列的值必须与旧的 coalesce 口径一模一样。

「最新发布」排序原来现算 coalesce(publish_at, created_at)。为了能走索引，值固化
成存储生成列；一旦它对不上（例如漏算了排期稿），发现页与搜索的“最新”就静默跑偏。
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.catalog.models import Resource
from app.models import Tenant


async def _tenant(db: AsyncSession) -> Tenant:
    return (await db.execute(select(Tenant).where(Tenant.slug == "default"))).scalar_one()


def _resource(tenant: Tenant, *, title: str, publish_at: datetime | None) -> Resource:
    return Resource(
        tenant_id=tenant.id,
        type="paper",
        title=title,
        authors=["测试作者"],
        year=2026,
        discipline="计算机科学",
        tags=[],
        abstract="摘要",
        preview="预览",
        publish_at=publish_at,
    )


async def test_sort_at_equals_coalesce_publish_or_created(
    client: AsyncClient, fresh_database, db_session: AsyncSession  # type: ignore[no-untyped-def]
) -> None:
    # 单租户模式在第一次请求时才 bootstrap 出 default 租户。
    assert (await client.get("/api/health")).status_code == 200
    tenant = await _tenant(db_session)
    created = datetime(2026, 3, 1, 9, 0, tzinfo=UTC)

    scheduled = _resource(
        tenant, title="已排期但已发布", publish_at=created + timedelta(days=2)
    )
    scheduled.created_at = created
    plain = _resource(tenant, title="没有 publish_at", publish_at=None)
    plain.created_at = created + timedelta(days=5)
    db_session.add_all([scheduled, plain])
    await db_session.commit()

    rows = (
        (await db_session.execute(select(Resource).order_by(Resource.sort_at.desc())))
        .scalars()
        .all()
    )
    assert [r.title for r in rows] == ["没有 publish_at", "已排期但已发布"]
    # SQLite 读生成列回来是 naive datetime，比较时刻本身即可。
    assert rows[0].sort_at.replace(tzinfo=None) == plain.created_at.replace(tzinfo=None)
    assert rows[1].sort_at.replace(tzinfo=None) == scheduled.publish_at.replace(tzinfo=None)


def test_sort_index_is_declared() -> None:
    names = {index.name for index in Resource.__table__.indexes}
    assert "ix_resources_tenant_sort" in names
