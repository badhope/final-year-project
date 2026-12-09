"""工具库公开接口：只读，所有人可见。

条目由运营维护（迁移/后台），读者看；板块里的讨论另走 `/api/forum`。
"""

from __future__ import annotations

import re

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict
from sqlalchemy import case, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_chief_editor, require_tenant_id
from app.core.db import get_db
from app.domain.toolbox.models import ToolboxItem
from app.models import AuditLog, User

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
        # 分类按 CATEGORY_LABELS 的顺序（查文献在前），而不是字母序，
        # 否则「全部」视图第一条会是课程。
        .order_by(
            case(
                {key: idx for idx, (key, _label) in enumerate(CATEGORY_LABELS)},
                value=ToolboxItem.category,
                else_=99,
            ),
            ToolboxItem.sort_order,
            ToolboxItem.id,
        )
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


# ---------------------------------------------------------------------------
# 运营维护（只给主编级）：加一条、改一句代价、下架，不用再发迁移。
# ---------------------------------------------------------------------------

_SLUG_RE = re.compile(r"^[a-z0-9-]{2,40}$")


class ToolboxItemCreate(BaseModel):
    slug: str
    name: str
    url: str
    category: str = "tool"
    summary: str
    caveat: str
    tags: str | None = None
    sort_order: int = 0
    is_active: bool = True


class ToolboxItemUpdate(BaseModel):
    slug: str | None = None
    name: str | None = None
    url: str | None = None
    category: str | None = None
    summary: str | None = None
    caveat: str | None = None
    tags: str | None = None
    sort_order: int | None = None
    is_active: bool | None = None


def _item_dict(item: ToolboxItem) -> dict[str, object]:
    return {
        "id": item.id,
        "slug": item.slug,
        "name": item.name,
        "url": item.url,
        "category": item.category,
        "summary": item.summary,
        "caveat": item.caveat,
        "tags": item.tags,
        "sort_order": item.sort_order,
        "is_active": item.is_active,
    }


def _validate(payload: ToolboxItemCreate | ToolboxItemUpdate) -> None:
    """字段级检查：分类必须在册、代价不能空、外链必须是 http(s)。"""
    if payload.category is not None and payload.category not in {k for k, _ in CATEGORY_LABELS}:
        raise HTTPException(status_code=422, detail="分类只能是 finder / tool / data / course")
    if payload.caveat is not None and not payload.caveat.strip():
        raise HTTPException(status_code=422, detail="代价不能空：不写代价的推荐不算推荐")
    if payload.url is not None and not payload.url.strip().startswith(("http://", "https://")):
        raise HTTPException(status_code=422, detail="链接要以 http:// 或 https:// 开头")


@router.get("/admin/items")
async def admin_list_items(
    db: AsyncSession = Depends(get_db),
    _admin: User = Depends(require_chief_editor),
) -> dict[str, object]:
    tenant_id = require_tenant_id()
    rows = (
        (
            await db.execute(
                select(ToolboxItem)
                .where(ToolboxItem.tenant_id == tenant_id)
                .order_by(
                    case(
                        {key: idx for idx, (key, _label) in enumerate(CATEGORY_LABELS)},
                        value=ToolboxItem.category,
                        else_=99,
                    ),
                    ToolboxItem.sort_order,
                    ToolboxItem.id,
                )
            )
        )
        .scalars()
        .all()
    )
    return {"data": [_item_dict(item) for item in rows]}


@router.post("/admin/items", status_code=201)
async def create_item(
    payload: ToolboxItemCreate,
    current_user: User = Depends(require_chief_editor),
    db: AsyncSession = Depends(get_db),
) -> dict[str, object]:
    tenant_id = require_tenant_id()
    slug = payload.slug.strip().lower()
    if not _SLUG_RE.match(slug):
        raise HTTPException(status_code=422, detail="slug 只能是小写字母、数字、连字符（2-40 位）")
    _validate(payload)
    exists = (
        await db.execute(
            select(ToolboxItem.id).where(
                ToolboxItem.tenant_id == tenant_id, ToolboxItem.slug == slug
            )
        )
    ).scalar_one_or_none()
    if exists is not None:
        raise HTTPException(status_code=409, detail="slug 已存在")
    item = ToolboxItem(
        tenant_id=tenant_id,
        slug=slug,
        name=payload.name.strip(),
        url=payload.url.strip(),
        category=payload.category,
        summary=payload.summary.strip(),
        caveat=payload.caveat.strip(),
        tags=(payload.tags or "").strip() or None,
        sort_order=payload.sort_order,
        is_active=payload.is_active,
    )
    db.add(item)
    db.add(
        AuditLog(
            tenant_id=tenant_id,
            actor_user_id=current_user.id,
            action="toolbox.item.create",
            target_type="toolbox_item",
            target_id=slug,
            payload={"name": item.name, "category": item.category},
        )
    )
    await db.commit()
    await db.refresh(item)
    return _item_dict(item)


@router.patch("/admin/items/{item_id}")
async def update_item(
    item_id: int,
    payload: ToolboxItemUpdate,
    current_user: User = Depends(require_chief_editor),
    db: AsyncSession = Depends(get_db),
) -> dict[str, object]:
    tenant_id = require_tenant_id()
    item = (
        await db.execute(
            select(ToolboxItem).where(
                ToolboxItem.id == item_id, ToolboxItem.tenant_id == tenant_id
            )
        )
    ).scalar_one_or_none()
    if item is None:
        raise HTTPException(status_code=404, detail="条目不存在")
    _validate(payload)
    data = payload.model_dump(exclude_unset=True)
    if "slug" in data and data["slug"] is not None:
        slug = str(data["slug"]).strip().lower()
        if not _SLUG_RE.match(slug):
            raise HTTPException(status_code=422, detail="slug 只能是小写字母、数字、连字符（2-40 位）")
        if slug != item.slug:
            taken = (
                await db.execute(
                    select(ToolboxItem.id).where(
                        ToolboxItem.tenant_id == tenant_id, ToolboxItem.slug == slug
                    )
                )
            ).scalar_one_or_none()
            if taken is not None:
                raise HTTPException(status_code=409, detail="slug 已存在")
        data["slug"] = slug
    for key in ("name", "url", "summary", "caveat"):
        if key in data and data[key] is not None:
            data[key] = str(data[key]).strip()
    if "tags" in data:
        tags = (data["tags"] or "").strip()
        data["tags"] = tags or None
    for key, value in data.items():
        setattr(item, key, value)
    db.add(
        AuditLog(
            tenant_id=tenant_id,
            actor_user_id=current_user.id,
            action="toolbox.item.update",
            target_type="toolbox_item",
            target_id=item.slug,
            payload={k: v for k, v in data.items() if k != "caveat"},
        )
    )
    await db.commit()
    await db.refresh(item)
    return _item_dict(item)


@router.delete("/admin/items/{item_id}", status_code=204)
async def delete_item(
    item_id: int,
    current_user: User = Depends(require_chief_editor),
    db: AsyncSession = Depends(get_db),
) -> None:
    tenant_id = require_tenant_id()
    item = (
        await db.execute(
            select(ToolboxItem).where(
                ToolboxItem.id == item_id, ToolboxItem.tenant_id == tenant_id
            )
        )
    )
    row = item.scalar_one_or_none()
    if row is None:
        raise HTTPException(status_code=404, detail="条目不存在")
    db.add(
        AuditLog(
            tenant_id=tenant_id,
            actor_user_id=current_user.id,
            action="toolbox.item.delete",
            target_type="toolbox_item",
            target_id=row.slug,
            payload={"name": row.name},
        )
    )
    await db.delete(row)
    await db.commit()
