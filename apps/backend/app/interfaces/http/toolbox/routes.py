"""工具库公开接口：只读，所有人可见。

条目由运营维护（迁移/后台），读者看；板块里的讨论另走 `/api/forum`。
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_tenant_id
from app.core.db import get_db
from app.domain.toolbox.models import ToolboxItem

router = APIRouter(prefix="/toolbox", tags=["toolbox"])

CATEGORY_LABELS: tuple[tuple[str, str], ...] = (
    ("finder", "查文献"),
    ("tool", "写作与工具"),
    ("data", "数据"),
    ("course", "课程"),
)


class ToolboxItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    slug: str
    name: str
    url: str
    category: str
    summary: str
    caveat: str
    tags: str | None = None
    sort_order: int


class ToolboxCategoryOut(BaseModel):
    key: str
    label: str
    count: int


class ToolboxResponse(BaseModel):
    items: list[ToolboxItemOut]
    categories: list[ToolboxCategoryOut]


@router.get("", response_model=ToolboxResponse)
async def list_toolbox(
    category: str | None = Query(default=None, max_length=16),
    q: str | None = Query(default=None, max_length=60),
    db: AsyncSession = Depends(get_db),
) -> ToolboxResponse:
    tenant_id = require_tenant_id()
    stmt = (
        select(ToolboxItem)
        .where(ToolboxItem.tenant_id == tenant_id, ToolboxItem.is_active.is_(True))
        .order_by(ToolboxItem.category, ToolboxItem.sort_order, ToolboxItem.id)
    )
    if category:
        stmt = stmt.where(ToolboxItem.category == category)
    if q and q.strip():
        pattern = f"%{q.strip()}%"
        stmt = stmt.where(
            or_(
                ToolboxItem.name.ilike(pattern),
                ToolboxItem.summary.ilike(pattern),
                ToolboxItem.tags.ilike(pattern),
            )
        )
    items = (await db.execute(stmt)).scalars().all()

    counts = dict(
        (
            await db.execute(
                select(ToolboxItem.category, func.count(ToolboxItem.id))
                .where(ToolboxItem.tenant_id == tenant_id, ToolboxItem.is_active.is_(True))
                .group_by(ToolboxItem.category)
            )
        ).all()
    )
    categories = [
        ToolboxCategoryOut(key=key, label=label, count=int(counts.get(key, 0)))
        for key, label in CATEGORY_LABELS
    ]
    return ToolboxResponse(
        items=[ToolboxItemOut.model_validate(item) for item in items],
        categories=categories,
    )
