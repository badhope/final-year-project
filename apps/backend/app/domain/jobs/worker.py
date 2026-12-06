"""进程内任务 worker。

和 workflow_scheduler 一样用 PostgreSQL advisory lock 选主：蓝绿切换时两个
进程会短暂同时存在，只有一个能拿到锁，不会两个槽同时跑同一批任务。

一次只跑一个任务。导出是 CPU 密集型（PDF 排版），并发跑两个只会互相拖慢；
排队本来就是为了把压力从请求线程挪走，不是为了提高吞吐。
"""

from __future__ import annotations

import asyncio
from contextlib import suppress
from pathlib import Path
from typing import Any

from app.core import db as db_module
from app.core.config import settings
from app.core.leader_election import ELECTION_RETRY_SECONDS, PgLeaderElector
from app.core.logging import get_logger
from app.core.tenant import TENANT_CONTEXT_VAR
from app.core.time import utcnow
from app.domain.jobs.service import claim, fail, purge_old, succeed

logger = get_logger("rubbish.jobs")

Handler = Any  # async (db, payload) -> {"content": bytes, ...}
# 任务类型由 composition root（main.py）注册，domain 层不反向 import
# interfaces——tests/test_architecture_layers.py 守着这条边界。
HANDLERS: dict[str, Handler] = {}


def register_handler(kind: str, handler: Handler) -> None:
    HANDLERS[kind] = handler


jobs_elector = PgLeaderElector("jobs", (0x5255, 0x0003))
TICK_SECONDS = 2
PURGE_EVERY_SECONDS = 3600

_state: dict[str, Any] = {
    "started_at": None,
    "last_job_at": None,
    "last_job_id": None,
    "last_error": None,
    "jobs_run": 0,
    "purged": 0,
}
_task: asyncio.Task[None] | None = None


def jobs_worker_state() -> dict[str, Any]:
    return {
        **_state,
        **jobs_elector.state(),
        "task_alive": _task is not None and not _task.done(),
    }


async def _execute(job: Any) -> None:
    handler = HANDLERS.get(job.kind)
    if handler is None:
        async with db_module.async_session_factory() as db:
            await fail(db, job.id, f"unknown job kind: {job.kind}")
            await db.commit()
        return

    token = TENANT_CONTEXT_VAR.set(job.tenant_id)
    try:
        async with db_module.async_session_factory() as db:
            built = await handler(db, dict(job.payload or {}))
        root = Path(settings.job_dir)
        root.mkdir(parents=True, exist_ok=True)  # noqa: ASYNC240 - 一次建目录，可忽略
        extension = str(built.get("extension") or "bin")
        path = root / f"{job.id}.{extension}"
        await asyncio.to_thread(path.write_bytes, built["content"])  # type: ignore[arg-type]
        result = {
            "path": str(path),
            "filename": built.get("filename"),
            "content_type": built.get("content_type"),
            "extension": extension,
            "count": built.get("count"),
            "skipped_ids": built.get("skipped_ids") or [],
        }
        async with db_module.async_session_factory() as db:
            await succeed(db, job.id, result)
            await db.commit()
        _state.update(last_job_at=utcnow().isoformat(), last_job_id=job.id, last_error=None)
        _state["jobs_run"] = _state.get("jobs_run", 0) + 1
        logger.info("job_succeeded", job_id=job.id, kind=job.kind, attempts=job.attempts)
    except Exception as exc:
        logger.exception("job_failed", job_id=job.id, kind=job.kind)
        _state["last_error"] = str(exc)[:300]
        async with db_module.async_session_factory() as db:
            await fail(db, job.id, str(exc))
            await db.commit()
    finally:
        TENANT_CONTEXT_VAR.reset(token)


async def _loop() -> None:
    _state["started_at"] = utcnow().isoformat()
    last_purge = 0.0
    while True:
        try:
            if not jobs_elector.is_leader:
                if not await jobs_elector.acquire():
                    await asyncio.sleep(ELECTION_RETRY_SECONDS)
                    continue
            elif not await jobs_elector.heartbeat():
                await asyncio.sleep(ELECTION_RETRY_SECONDS)
                continue

            async with db_module.async_session_factory() as db:
                job = await claim(db)
                await db.commit()

            if job is not None:
                await _execute(job)
                continue

            now = asyncio.get_running_loop().time()
            if now - last_purge > PURGE_EVERY_SECONDS:
                last_purge = now
                async with db_module.async_session_factory() as db:
                    expired = await purge_old(db)
                    await db.commit()
                for raw in expired:
                    candidate = Path(raw)
                    if candidate.is_relative_to(Path(settings.job_dir)):
                        await asyncio.to_thread(candidate.unlink, True)
                _state["purged"] = _state.get("purged", 0) + len(expired)
            await asyncio.sleep(TICK_SECONDS)
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("jobs_loop_error")
            await asyncio.sleep(5)


def start_jobs_worker() -> None:
    global _task
    if _task is not None and not _task.done():
        return
    _task = asyncio.create_task(_loop(), name="jobs-worker")


async def stop_jobs_worker() -> None:
    global _task
    if _task is None:
        return
    _task.cancel()
    with suppress(asyncio.CancelledError):
        await _task
    _task = None
    await jobs_elector.release()
