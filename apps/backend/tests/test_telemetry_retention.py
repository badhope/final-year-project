"""匿名统计留存：策略声明 90 天，代码必须真的删得掉。

/api/privacy 写的是「匿名页面访问记录 … 保留 90 天」，统计端点的窗口上限也是
90 天；这两个数字必须与 ``app.core.retention`` 保持一致，否则删早了报表少一天、
删晚了政策形同虚设。
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import select

from app.api.telemetry import ANALYTICS_MAX_WINDOW_DAYS
from app.cli.prune_telemetry import prune
from app.core import db as db_module
from app.core.retention import PAGE_VIEW_RETENTION_DAYS, PRODUCT_EVENT_RETENTION_DAYS
from app.domain.catalog.models import PageView, ProductEvent


def test_windows_are_capped_at_retention() -> None:
    """统计端点的最大窗口不能超过留存天数（否则报表读到被删的数据）。"""
    assert ANALYTICS_MAX_WINDOW_DAYS <= PAGE_VIEW_RETENTION_DAYS


async def _tenant_id() -> uuid.UUID:
    from app.models import Tenant

    async with db_module.async_session_factory() as session:
        existing = (await session.execute(select(Tenant.id))).scalars().first()
        if existing is not None:
            return existing
        tenant = Tenant(slug="prune-test", name="Prune Test")
        session.add(tenant)
        await session.commit()
        return tenant.id


async def test_prune_deletes_old_rows_only(fresh_database) -> None:  # type: ignore[no-untyped-def]
    tenant_id = await _tenant_id()
    now = datetime.now(UTC)
    old = now - timedelta(days=PAGE_VIEW_RETENTION_DAYS + 5)
    fresh = now - timedelta(days=3)

    async with db_module.async_session_factory() as session:
        session.add(PageView(tenant_id=tenant_id, path="/old", created_at=old))
        session.add(PageView(tenant_id=tenant_id, path="/new", created_at=fresh))
        session.add(
            ProductEvent(tenant_id=tenant_id, event="page_view", path="/old", created_at=old)
        )
        await session.commit()

    # dry-run 只报数，不动数据。
    assert await prune(days=PAGE_VIEW_RETENTION_DAYS, dry_run=True) == 2
    async with db_module.async_session_factory() as session:
        assert set((await session.execute(select(PageView.path))).scalars().all()) == {
            "/old",
            "/new",
        }

    assert await prune(days=PAGE_VIEW_RETENTION_DAYS, dry_run=False) == 2

    async with db_module.async_session_factory() as session:
        paths = (await session.execute(select(PageView.path))).scalars().all()
        events = (await session.execute(select(ProductEvent.path))).scalars().all()
    assert set(paths) == {"/new"}
    assert events == []


def test_retention_constants_match_policy() -> None:
    assert PAGE_VIEW_RETENTION_DAYS == 90
    assert PRODUCT_EVENT_RETENTION_DAYS == 90
