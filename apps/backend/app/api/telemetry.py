"""First-party anonymous page-view collection.

No IP, no User-Agent, no user id: only the public path, the referrer
the browser already sends, and a narrow same-tab entry source. The table
is tenant-scoped and RLS-protected.
"""

from __future__ import annotations

import re
from datetime import UTC, datetime, timedelta
from typing import Any, Literal, cast
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_tenant_id, require_chief_editor
from app.core.db import get_db
from app.domain.catalog.models import PageView, ProductEvent, Resource
from app.domain.comments.models import Comment
from app.domain.forum.models import ForumReply, ForumTopic
from app.domain.submission.models import Submission
from app.models import User

router = APIRouter(tags=["telemetry"])

# 报表能回看的最大窗口。必须 ≤ 匿名统计的留存天数（app.core.retention），
# 否则报表会去读已经被清掉的行，数字悄悄变少。
ANALYTICS_MAX_WINDOW_DAYS = 90

# 漏斗只认这几步。事件名由前端常量决定，服务端再做一次白名单，
# 避免公开端点被写成任意日志表。
PRODUCT_EVENTS = frozenset(
    {
        "visit",
        "read_work",
        "read_complete",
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
    ("read_complete", "读到文末"),
    ("search", "主动搜索"),
    ("submit_start", "开始投稿"),
    ("submit_success", "提交成功"),
)
_SESSION_RE = re.compile(r"^[A-Za-z0-9_-]{8,64}$")


TrafficSource = Literal["home", "search", "following", "series", "internal", "external", "direct"]


class PageViewIn(BaseModel):
    path: str = Field(min_length=1, max_length=300)
    referrer: str | None = Field(default=None, max_length=500)
    source: TrafficSource | None = None


class ProductEventIn(BaseModel):
    event: str = Field(min_length=1, max_length=40)
    path: str = Field(min_length=1, max_length=300)
    resource_id: int | None = Field(default=None, ge=1)
    session_id: str | None = Field(default=None, max_length=64)
    detail: str | None = Field(default=None, max_length=120)


def _clean_public_path(value: str) -> str | None:
    path = value.split("?", 1)[0].split("#", 1)[0][:300]
    return path if path.startswith("/") else None


def _local_period(days: int) -> tuple[datetime, datetime, datetime]:
    """Return (start_local, since_utc, local_now) using China natural days."""
    local_now = datetime.now(ZoneInfo("Asia/Shanghai"))
    start_local = (local_now - timedelta(days=days - 1)).replace(
        hour=0, minute=0, second=0, microsecond=0
    )
    return start_local, start_local.astimezone(UTC), local_now


async def _funnel_counts(
    db: AsyncSession, tenant_id: Any, since: datetime
) -> list[dict[str, object]]:
    rows = (
        await db.execute(
            select(
                ProductEvent.event,
                func.count(func.distinct(ProductEvent.session_id)).label("sessions"),
                func.count(ProductEvent.id).label("total"),
            )
            .where(
                ProductEvent.tenant_id == tenant_id,
                ProductEvent.created_at >= since,
            )
            .group_by(ProductEvent.event)
        )
    ).all()
    funnel_map = {
        str(event): (int(cast("int", sessions)), int(cast("int", total)))
        for event, sessions, total in rows
    }
    return [
        {
            "key": key,
            "label": label,
            "sessions": funnel_map.get(key, (0, 0))[0],
            "total": funnel_map.get(key, (0, 0))[1],
        }
        for key, label in FUNNEL_STEPS
    ]


async def _count_rows(db: AsyncSession, model: Any, *conditions: Any) -> int:
    return int((await db.execute(select(func.count(model.id)).where(*conditions))).scalar_one())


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
            source=payload.source,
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
    days: int = Query(default=7, ge=1, le=ANALYTICS_MAX_WINDOW_DAYS),
    db: AsyncSession = Depends(get_db),
    _admin: Any = Depends(require_chief_editor),
) -> dict[str, object]:
    # 以中国时区的自然日切分，避免“近 7 天”在 UTC 17:00 后跨日错位。
    start_local, since, _local_now = _local_period(days)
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
    funnel = await _funnel_counts(db, get_current_tenant_id(), since)
    return {
        "days": days,
        "total": total,
        "unique_paths": unique_paths,
        "daily": daily,
        "paths": [{"path": p, "views": c} for p, c in top_paths],
        "referrers": [{"referrer": r, "views": c} for r, c in top_refs],
        "funnel": funnel,
    }


@router.get("/admin/editor-brief")
async def editor_brief(
    days: int = Query(default=7, ge=1, le=ANALYTICS_MAX_WINDOW_DAYS),
    db: AsyncSession = Depends(get_db),
    _admin: Any = Depends(require_chief_editor),
) -> dict[str, object]:
    """Weekly editorial brief for the chief editor.

    Not a second dashboard: it is a short, copyable "what needs attention"
    note. All counts are natural-day windows in Asia/Shanghai; the funnel
    is deduplicated by anonymous session, same as the analytics panel.
    """
    tenant_id = get_current_tenant_id()
    if tenant_id is None:
        raise HTTPException(status_code=400, detail="Tenant context not resolved")
    start_local, since, local_now = _local_period(days)

    published = await _count_rows(
        db,
        Resource,
        Resource.tenant_id == tenant_id,
        Resource.publication_status == "published",
        Resource.created_at >= since,
    )
    submissions_new = await _count_rows(
        db,
        Submission,
        Submission.tenant_id == tenant_id,
        Submission.submitted_at >= since,
    )
    pending_statuses = ("pending", "under_review", "resubmitted")
    pending_submissions = await _count_rows(
        db,
        Submission,
        Submission.tenant_id == tenant_id,
        Submission.status.in_(pending_statuses),
    )
    oldest_pending = (
        await db.execute(
            select(func.min(Submission.submitted_at)).where(
                Submission.tenant_id == tenant_id,
                Submission.status.in_(pending_statuses),
            )
        )
    ).scalar_one_or_none()
    oldest_pending_days = (
        max(0, (local_now - oldest_pending.astimezone(ZoneInfo("Asia/Shanghai"))).days)
        if oldest_pending
        else 0
    )
    comments_new = await _count_rows(
        db,
        Comment,
        Comment.tenant_id == tenant_id,
        Comment.status == "published",
        Comment.created_at >= since,
    )
    unanswered_comments = await _count_rows(
        db,
        Comment,
        Comment.tenant_id == tenant_id,
        Comment.status == "published",
        Comment.author_response.is_(None),
    )
    forum_topics_new = await _count_rows(
        db,
        ForumTopic,
        ForumTopic.tenant_id == tenant_id,
        ForumTopic.moderation_status == "published",
        ForumTopic.created_at >= since,
    )
    forum_replies_new = await _count_rows(
        db,
        ForumReply,
        ForumReply.tenant_id == tenant_id,
        ForumReply.deleted_at.is_(None),
        ForumReply.created_at >= since,
    )
    manual_review_topics = await _count_rows(
        db,
        ForumTopic,
        ForumTopic.tenant_id == tenant_id,
        ForumTopic.moderation_status == "manual_review",
    )
    new_users = await _count_rows(
        db,
        User,
        User.tenant_id == tenant_id,
        User.created_at >= since,
    )

    # 热门作品取自真实的公开阅读路径；没读过的新文章不出现在这里。
    work_rows = (
        await db.execute(
            select(PageView.path, func.count(PageView.id).label("views"))
            .where(
                PageView.tenant_id == tenant_id,
                PageView.created_at >= since,
                PageView.path.like("/catalog/%"),
            )
            .group_by(PageView.path)
            .order_by(func.count(PageView.id).desc())
            .limit(8)
        )
    ).all()
    work_ids: set[int] = set()
    work_views: dict[int, int] = {}
    for path, views in work_rows:
        parts = str(path).rstrip("/").split("/")
        if len(parts) == 3 and parts[2].isdigit():
            rid = int(parts[2])
            if rid > 0:
                work_ids.add(rid)
                work_views[rid] = int(cast("int", views))
    titles: dict[int, str] = {}
    if work_ids:
        title_rows = (
            await db.execute(
                select(Resource.id, Resource.title).where(
                    Resource.tenant_id == tenant_id,
                    Resource.id.in_(sorted(work_ids)),
                )
            )
        ).all()
        titles = {int(rid): str(title or "") for rid, title in title_rows}
    top_works = [
        {"id": rid, "title": titles.get(rid, ""), "views": work_views[rid]}
        for rid in sorted(work_ids, key=lambda value: work_views[value], reverse=True)[:5]
        if titles.get(rid)
    ]

    funnel = await _funnel_counts(db, tenant_id, since)
    actions: list[dict[str, str]] = []
    if pending_submissions > 0:
        oldest = f"，最久 {oldest_pending_days} 天" if oldest_pending_days > 0 else ""
        actions.append(
            {
                "level": "urgent",
                "text": f"{pending_submissions} 篇投稿待初审{oldest}。",
            }
        )
    if manual_review_topics > 0:
        actions.append(
            {
                "level": "urgent",
                "text": f"{manual_review_topics} 个主题帖在人审队列，先去论坛后台处理。",
            }
        )
    if unanswered_comments > 0:
        actions.append(
            {
                "level": "watch",
                "text": f"{unanswered_comments} 条读者回应还没有作者回应；优先提醒作者回本周新留言。",
            }
        )
    submit_start = int(cast("int", funnel[3]["sessions"]))
    if int(cast("int", funnel[0]["sessions"])) > 0 and submit_start == 0:
        actions.append(
            {
                "level": "watch",
                "text": "本周有访问，但没有人开始投稿；先检查投稿入口和冷启动引导。",
            }
        )
    if new_users == 0:
        actions.append(
            {
                "level": "info",
                "text": "本周没有新注册；如果内容在站外有曝光，检查注册落点是否顺畅。",
            }
        )
    if not actions:
        actions.append(
            {
                "level": "info",
                "text": "本周没有堆积待办；可以安排下一期选题，或找一篇旧文做二次推荐。",
            }
        )

    period_start = start_local.date().isoformat()
    period_end = local_now.date().isoformat()
    lines = [
        f"# 本周编辑简报（{period_start} 至 {period_end}）",
        "",
        f"- 新投稿：{submissions_new}",
        f"- 待初审：{pending_submissions}",
        f"- 新留言：{comments_new}",
        f"- 未回应留言：{unanswered_comments}",
        f"- 新主题 / 回复：{forum_topics_new} / {forum_replies_new}",
        f"- 新注册：{new_users}",
        "",
        "## 待办",
        *[f"- {item['text']}" for item in actions],
        "",
        "## 漏斗（去重会话）",
        *[f"- {step['label']}：{step['sessions']}" for step in funnel],
    ]
    return {
        "days": days,
        "period": {"start": period_start, "end": period_end},
        "metrics": {
            "published": published,
            "submissions": submissions_new,
            "pending_submissions": pending_submissions,
            "oldest_pending_days": oldest_pending_days,
            "comments": comments_new,
            "unanswered_comments": unanswered_comments,
            "forum_topics": forum_topics_new,
            "forum_replies": forum_replies_new,
            "manual_review_topics": manual_review_topics,
            "new_users": new_users,
        },
        "funnel": funnel,
        "top_works": top_works,
        "actions": actions,
        "summary_markdown": "\n".join(lines),
    }
