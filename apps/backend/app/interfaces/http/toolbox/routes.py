"""工具库公开接口：只读，所有人可见。

条目由运营维护（迁移/后台），读者看；板块里的讨论另走 `/api/forum`。
"""

from __future__ import annotations

import hashlib
import re

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, ConfigDict
from sqlalchemy import case, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user_optional, require_chief_editor, require_tenant_id
from app.core.config import get_settings
from app.core.db import get_db
from app.core.mainland_gate import client_ip
from app.domain.forum.models import ForumBoard, ForumTopic
from app.domain.toolbox.models import ToolboxItem, ToolboxItemUse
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
    used_count: int = 0
    used_by_me: bool = False


class ToolboxDiscussionOut(BaseModel):
    id: int
    title: str
    reply_count: int
    last_activity_at: object | None = None


class ToolboxCategoryOut(BaseModel):
    key: str
    label: str
    count: int


class ToolboxResponse(BaseModel):
    items: list[ToolboxItemOut]
    categories: list[ToolboxCategoryOut]
    discussions: list[ToolboxDiscussionOut] = []


class UsedResponse(BaseModel):
    used_count: int
    already: bool


def _actor_key(request: Request, tenant_id: object, viewer: User | None) -> str:
    """去重用的身份短码：登录走 u:<id>，匿名走 g:<访客短码>。"""
    if viewer is not None:
        return f"u:{viewer.id}"
    ip = client_ip(request)
    salt = get_settings().secret_key or "rubbish"
    return "g:" + hashlib.sha256(f"{salt}:{tenant_id}:{ip}".encode()).hexdigest()[:16]


@router.get("", response_model=ToolboxResponse)
async def list_toolbox(
    request: Request,
    category: str | None = Query(default=None, max_length=16),
    q: str | None = Query(default=None, max_length=60),
    db: AsyncSession = Depends(get_db),
    viewer: User | None = Depends(get_current_user_optional),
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
    ids = [item.id for item in items]
    used_counts: dict[int, int] = {}
    used_by_me: set[int] = set()
    if ids:
        used_counts = dict(
            (
                await db.execute(
                    select(ToolboxItemUse.item_id, func.count(ToolboxItemUse.id))
                    .where(
                        ToolboxItemUse.tenant_id == tenant_id,
                        ToolboxItemUse.item_id.in_(ids),
                    )
                    .group_by(ToolboxItemUse.item_id)
                )
            ).all()
        )
        used_by_me = set(
            (
                await db.execute(
                    select(ToolboxItemUse.item_id).where(
                        ToolboxItemUse.tenant_id == tenant_id,
                        ToolboxItemUse.item_id.in_(ids),
                        ToolboxItemUse.actor_key == _actor_key(request, tenant_id, viewer),
                    )
                )
            )
            .scalars()
            .all()
        )

    out_items = [
        ToolboxItemOut(
            id=item.id,
            slug=item.slug,
            name=item.name,
            url=item.url,
            category=item.category,
            summary=item.summary,
            caveat=item.caveat,
            tags=item.tags,
            sort_order=item.sort_order,
            used_count=int(used_counts.get(item.id, 0)),
            used_by_me=item.id in used_by_me,
        )
        for item in items
    ]

    discussions = await _recent_discussions(db, tenant_id)
    return ToolboxResponse(items=out_items, categories=categories, discussions=discussions)


async def _recent_discussions(
    db: AsyncSession, tenant_id: object, limit: int = 3
) -> list[ToolboxDiscussionOut]:
    """「资源与工具」板块最近三条：入口和讨论之间不该靠读者自己跳。"""
    board_id = (
        await db.execute(
            select(ForumBoard.id).where(
                ForumBoard.tenant_id == tenant_id, ForumBoard.slug == "tools"
            )
        )
    ).scalar_one_or_none()
    if board_id is None:
        return []
    rows = (
        (
            await db.execute(
                select(ForumTopic.id, ForumTopic.title, ForumTopic.reply_count, ForumTopic.last_reply_at)
                .where(ForumTopic.tenant_id == tenant_id, ForumTopic.board_id == board_id)
                .order_by(func.coalesce(ForumTopic.last_reply_at, ForumTopic.created_at).desc())
                .limit(limit)
            )
        )
        .all()
    )
    return [
        ToolboxDiscussionOut(
            id=int(row.id),
            title=row.title,
            reply_count=int(row.reply_count or 0),
            last_activity_at=row.last_reply_at,
        )
        for row in rows
    ]


@router.post("/items/{item_id}/used", response_model=UsedResponse)
async def mark_used(
    item_id: int,
    request: Request,
    db: AsyncSession = Depends(get_db),
    viewer: User | None = Depends(get_current_user_optional),
) -> UsedResponse:
    """记一次「我用了」。同一身份同一条目只算一次，所以这是人数。"""
    tenant_id = require_tenant_id()
    item = (
        await db.execute(
            select(ToolboxItem.id).where(
                ToolboxItem.id == item_id,
                ToolboxItem.tenant_id == tenant_id,
                ToolboxItem.is_active.is_(True),
            )
        )
    ).scalar_one_or_none()
    if item is None:
        raise HTTPException(status_code=404, detail="条目不存在或已下架")

    actor = _actor_key(request, tenant_id, viewer)
    already = (
        await db.execute(
            select(ToolboxItemUse.id).where(
                ToolboxItemUse.tenant_id == tenant_id,
                ToolboxItemUse.item_id == item_id,
                ToolboxItemUse.actor_key == actor,
            )
        )
    ).scalar_one_or_none()
    if already is None:
        db.add(
            ToolboxItemUse(tenant_id=tenant_id, item_id=item_id, actor_key=actor)
        )
        await db.commit()
    count = int(
        (
            await db.execute(
                select(func.count(ToolboxItemUse.id)).where(
                    ToolboxItemUse.tenant_id == tenant_id,
                    ToolboxItemUse.item_id == item_id,
                )
            )
        ).scalar_one()
    )
    return UsedResponse(used_count=count, already=already is not None)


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
    counts = dict(
        (
            await db.execute(
                select(ToolboxItemUse.item_id, func.count(ToolboxItemUse.id))
                .where(ToolboxItemUse.tenant_id == tenant_id)
                .group_by(ToolboxItemUse.item_id)
            )
        ).all()
    )
    return {
        "data": [
            {**_item_dict(item), "used_count": int(counts.get(item.id, 0))} for item in rows
        ]
    }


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
