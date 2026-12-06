"""导出任务的处理函数注册。

放在 interfaces 层：domain 的 worker 只认识「kind → callable」，
不能反向依赖 HTTP 路由（domain 不许 import interfaces）。
"""

from __future__ import annotations

from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession


async def export_documents_job(db: AsyncSession, payload: dict[str, Any]) -> dict[str, Any]:
    from app.interfaces.http.export.routes import build_documents_export

    return await build_documents_export(
        db, list(payload.get("ids") or []), str(payload.get("format") or "pdf")
    )


async def export_issue_job(db: AsyncSession, payload: dict[str, Any]) -> dict[str, Any]:
    from app.interfaces.http.export.routes import build_issue_export

    return await build_issue_export(
        db, str(payload.get("volume") or ""), str(payload.get("issue") or "")
    )
