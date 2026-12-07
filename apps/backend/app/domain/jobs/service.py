"""排队、取任务、收尾。worker 与 HTTP 层共用这一份状态机。"""

from __future__ import annotations

import uuid
from datetime import timedelta
from typing import Any

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.tenant import get_current_tenant_id
from app.core.time import utcnow
from app.domain.jobs.models import BackgroundJob

MAX_ATTEMPTS = 3
STALE_RUNNING = timedelta(minutes=15)


async def enqueue(
    db: AsyncSession, kind: str, payload: dict[str, Any], tenant_id: uuid.UUID | None = None
) -> BackgroundJob:
    tenant = tenant_id or get_current_tenant_id()
    if tenant is None:
        raise ValueError("background job requires a tenant context")
    job = BackgroundJob(kind=kind, status="queued", payload=payload, attempts=0, tenant_id=tenant)
    db.add(job)
    await db.flush()
    return job


async def claim(db: AsyncSession) -> BackgroundJob | None:
    """取一个待办任务；顺带把「跑着但进程已死」的任务放回队列。

    只有一个 worker（advisory lock 保证），不需要 SKIP LOCKED；但用
    ``FOR UPDATE`` 仍是对的——将来多 worker 时不用改这里。
    """
    stale = (
        (
            await db.execute(
                select(BackgroundJob).where(
                    BackgroundJob.status == "running",
                    BackgroundJob.started_at < utcnow() - STALE_RUNNING,
                )
            )
        )
        .scalars()
        .all()
    )
    for job in stale:
        job.status = "queued"

    candidate = (
        await db.execute(
            select(BackgroundJob)
            .where(BackgroundJob.status == "queued")
            .order_by(BackgroundJob.created_at.asc(), BackgroundJob.id.asc())
            .limit(1)
            .with_for_update()
        )
    ).scalar_one_or_none()
    if candidate is None:
        return None
    candidate.status = "running"
    candidate.started_at = utcnow()
    candidate.attempts += 1
    return candidate


async def succeed(db: AsyncSession, job_id: str, result: dict[str, Any]) -> None:
    await db.execute(
        update(BackgroundJob)
        .where(BackgroundJob.id == job_id)
        .values(status="succeeded", result=result, error=None, finished_at=utcnow())
    )


async def fail(db: AsyncSession, job_id: str, error: str) -> None:
    """前两次失败退回队列，第三次停在 failed（死信）。"""
    job = await db.get(BackgroundJob, job_id)
    if job is None:
        return
    err = error[:800]
    if job.attempts < MAX_ATTEMPTS:
        job.status = "queued"
        job.error = err
        job.started_at = None
    else:
        job.status = "failed"
        job.error = err
        job.finished_at = utcnow()


async def purge_old(db: AsyncSession, keep_days: int = 2) -> list[str]:
    """清掉两天前结束的任务，返回需要删除的产物路径。

    先查路径再改状态：worker 拿到列表后删文件，数据库里只留状态标记，
    不需要为了清理再扫一遍磁盘。
    """
    cutoff = utcnow() - timedelta(days=keep_days)
    rows = (
        (
            await db.execute(
                select(BackgroundJob).where(
                    BackgroundJob.status.in_(("succeeded", "failed")),
                    BackgroundJob.finished_at < cutoff,
                )
            )
        )
        .scalars()
        .all()
    )
    paths = [str(row.result.get("path")) for row in rows if row.result and row.result.get("path")]
    for row in rows:
        row.status = "purged"
        row.result = None
    return paths


__all__ = ["BackgroundJob", "claim", "enqueue", "fail", "purge_old", "succeed"]
