"""First-party anonymous page-view collection.

No IP, no User-Agent, no user id: only the public path and the referrer
the browser already sends. The table is tenant-scoped and RLS-protected.
"""

from __future__ import annotations

import re
from datetime import UTC, datetime, timedelta
from typing import Any, cast
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_tenant_id, require_chief_editor
from app.core.db import get_db
from app.domain.catalog.models import PageView, ProductEvent

router = APIRouter(tags=["telemetry"])

# 漏斗只认这几步。事件名由前端常量决定，服务端再做一次白名单，
# 避免公开端点被写成任意日志表。
PRODUCT_EVENTS = frozenset(
    {
        "visit",
        "read_work",
        "search",
        "comment_open",
        "comment_submit",
        "submit_start",
        "submit_success",
    }
)
FUNNEL_STEPS = (
    ("visit", "访问"),
    ("read_work", "阅读作品"),
    ("search", "主动搜索"),
    ("submit_start", "开始投稿"),
    ("submit_success", "提交成功"),
)
_SESSION_RE = re.compile(r"^[A-Za-z0-9_-]{8,64}$")


class PageViewIn(BaseModel):
    path: str = Field(min_length=1, max_length=300)
    referrer: str | None = Field(default=None, max_length=500)


class ProductEventIn(BaseModel):
    event: str = Field(min_length=1, max_length=40)
    path: str = Field(min_length=1, max_length=300)
    resource_id: int | None = Field(default=None, ge=1)
    session_id: str | None = Field(default=None, max_length=64)
    detail: str | None = Field(default=None, max_length=120)


def _clean_public_path(value: str) -> str | None:
    path = value.split("?", 1)[0].split("#", 1)[0][:300]
    return path if path.startswith("/") else None


@router.post("/telemetry/pageview", status_code=204)
async def record_page_view(
    payload: PageViewIn,
    db: AsyncSession = Depends(get_db),
) -> None:
    tenant_id = get_current_tenant_id()
    if tenant_id is None:
        raise HTTPException(status_code=400, detail="Tenant context not resolved")
    # 只接受站内路径，避免被当作任意 URL 存储/回显。
    path = _clean_public_path(payload.path)
    if path is None:
        return None
    db.add(
        PageView(
            tenant_id=tenant_id,
            path=path,
            referrer=(payload.referrer or None),
        )
    )
    await db.commit()
    return None


@router.post("/telemetry/event", status_code=204)
async def record_product_event(
    payload: ProductEventIn,
    db: AsyncSession = Depends(get_db),
) -> None:
    """记录一条匿名漏斗事件。

    事件名必须白名单；路径只留站内部分；会话 ID 是前端随机生成、只存在
    sessionStorage 的短字符串，不是账号标识。未知事件静默丢弃，避免公开
    端点成为任意写入接口。
    """
    tenant_id = get_current_tenant_id()
    if tenant_id is None:
        raise HTTPException(status_code=400, detail="Tenant context not resolved")
    if payload.event not in PRODUCT_EVENTS:
        return None
    path = _clean_public_path(payload.path)
    if path is None:
        return None
    session_id = payload.session_id
    if session_id and not _SESSION_RE.fullmatch(session_id):
        session_id = None
    detail = (payload.detail or "").strip()[:120] or None
    db.add(
        ProductEvent(
            tenant_id=tenant_id,
            event=payload.event,
            path=path,
            resource_id=payload.resource_id,
            session_id=session_id,
            detail=detail,
        )
    )
    await db.commit()
    return None


@router.get("/admin/analytics/summary")
async def analytics_summary(
    days: int = Query(default=7, ge=1, le=90),
    db: AsyncSession = Depends(get_db),
    _admin: Any = Depends(require_chief_editor),
) -> dict[str, object]:
    # 以中国时区的自然日切分，避免“近 7 天”在 UTC 17:00 后跨日错位。
    local_now = datetime.now(ZoneInfo("Asia/Shanghai"))
    start_local = (local_now - timedelta(days=days - 1)).replace(
        hour=0, minute=0, second=0, microsecond=0
    )
    since = start_local.astimezone(UTC)
    total = (
        await db.execute(
            select(func.count(PageView.id)).where(
                PageView.tenant_id == get_current_tenant_id(),
                PageView.created_at >= since,
            )
        )
    ).scalar_one()
    unique_paths = (
        await db.execute(
            select(func.count(func.distinct(PageView.path))).where(
                PageView.tenant_id == get_current_tenant_id(),
                PageView.created_at >= since,
            )
        )
    ).scalar_one()
    # 按自然日分桶；没有访问的日期补 0，前端才能画出连续的轴。
    # SQLite（单机演示与本地/E2E 部署）没有 timezone() 函数，直接用
    # date(..., '+8 hours') 做同样的中国时区切日；PostgreSQL 仍走 timezone()。
    if db.get_bind().dialect.name == "sqlite":
        local_day = func.date(PageView.created_at, "+8 hours").label("day")
    else:
        local_day = func.date(func.timezone("Asia/Shanghai", PageView.created_at)).label("day")
    daily_rows = (
        await db.execute(
            select(local_day, func.count(PageView.id).label("views"))
            .where(
                PageView.tenant_id == get_current_tenant_id(),
                PageView.created_at >= since,
            )
            .group_by(local_day)
            .order_by(local_day)
        )
    ).all()
    daily_map = {str(day): int(cast("int", views)) for day, views in daily_rows}
    daily = [
        {
            "date": (start_local.date() + timedelta(days=offset)).isoformat(),
            "views": daily_map.get((start_local.date() + timedelta(days=offset)).isoformat(), 0),
        }
        for offset in range(days)
    ]
    top_paths = (
        await db.execute(
            select(PageView.path, func.count(PageView.id).label("views"))
            .where(PageView.tenant_id == get_current_tenant_id(), PageView.created_at >= since)
            .group_by(PageView.path)
            .order_by(func.count(PageView.id).desc())
            .limit(20)
        )
    ).all()
    top_refs = (
        await db.execute(
            select(func.coalesce(PageView.referrer, ""), func.count(PageView.id))
            .where(PageView.tenant_id == get_current_tenant_id(), PageView.created_at >= since)
            .group_by(PageView.referrer)
            .order_by(func.count(PageView.id).desc())
            .limit(10)
        )
    ).all()
    funnel_rows = (
        await db.execute(
            select(
                ProductEvent.event,
                func.count(func.distinct(ProductEvent.session_id)).label("sessions"),
                func.count(ProductEvent.id).label("total"),
            )
            .where(
                ProductEvent.tenant_id == get_current_tenant_id(),
                ProductEvent.created_at >= since,
            )
            .group_by(ProductEvent.event)
        )
    ).all()
    funnel_map = {
        str(event): (int(cast("int", sessions)), int(cast("int", total)))
        for event, sessions, total in funnel_rows
    }
    funnel = [
        {
            "key": key,
            "label": label,
            "sessions": funnel_map.get(key, (0, 0))[0],
            "total": funnel_map.get(key, (0, 0))[1],
        }
        for key, label in FUNNEL_STEPS
    ]
    return {
        "days": days,
        "total": total,
        "unique_paths": unique_paths,
        "daily": daily,
        "paths": [{"path": p, "views": c} for p, c in top_paths],
        "referrers": [{"referrer": r, "views": c} for r, c in top_refs],
        "funnel": funnel,
    }
