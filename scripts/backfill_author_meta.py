#!/usr/bin/env python3
# ruff: noqa: E402
"""补齐存量文章的 authors_meta，并识别主归属人的实际署名位。

用法（在 apps/backend 下）::

    PYTHONPATH=. .venv/bin/python ../../scripts/backfill_author_meta.py --audit
    PYTHONPATH=. .venv/bin/python ../../scripts/backfill_author_meta.py --ids 326,327
    PYTHONPATH=. .venv/bin/python ../../scripts/backfill_author_meta.py --all

旧数据只有 authors 姓名数组而没有 authors_meta。认领状态过去靠“有 owner
就把第 1 位当成原提交人”兜底，会把“图灵”实际在第 2 位的稿子第 1 位错误
封住。这里按显示名/真名/用户名核对实际位置；多作者匹配不上时留空，不猜。
--audit 只读，--all 处理所有 authors_meta 为空的刊出文章，--ids 处理指定 id。
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path
from uuid import UUID

_ROOT = Path(__file__).resolve().parents[1]
# 本地仓库是 apps/backend；生产 /opt/rubbish-app 直接把 app 放在根下。
for _candidate in (_ROOT / "apps" / "backend", _ROOT):
    if (_candidate / "app").is_dir():
        sys.path.insert(0, str(_candidate))
        break

from sqlalchemy import select, text

import app.main  # noqa: F401  # 初始化模块与路由
from app.core.db import async_session_factory
from app.core.tenant import TENANT_CONTEXT_VAR
from app.domain.catalog.author_meta import mark_owner_position, sync_author_meta
from app.domain.catalog.models import Resource
from app.models import User


async def _active_tenant(db) -> UUID:
    tenant_id = (
        await db.execute(text("SELECT id FROM tenants WHERE is_active=true ORDER BY id LIMIT 1"))
    ).scalar_one()
    TENANT_CONTEXT_VAR.set(tenant_id)
    # 让下一次查询重新 BEGIN，触发 SET LOCAL app.current_tenant_id。
    await db.rollback()
    return tenant_id


async def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--all", action="store_true", help="处理所有 authors_meta 为空的文章")
    parser.add_argument("--audit", action="store_true", help="只审计，不落库")
    parser.add_argument("--ids", default="", help="逗号分隔的资源 id")
    parser.add_argument("--limit", type=int, default=0)
    args = parser.parse_args()
    if not (args.all or args.audit or args.ids):
        parser.error("需要 --all、--audit 或 --ids")

    async with async_session_factory() as db:
        tenant_id = await _active_tenant(db)
        ids = [int(x) for x in args.ids.split(",") if x.strip()]
        stmt = (
            select(Resource)
            .where(Resource.tenant_id == tenant_id, Resource.authors_meta.is_(None))
            .order_by(Resource.id.asc())
        )
        if ids:
            stmt = stmt.where(Resource.id.in_(ids))
        if args.limit:
            stmt = stmt.limit(args.limit)
        resources = (await db.execute(stmt)).scalars().all()

        rows: list[dict[str, object]] = []
        written = 0
        for resource in resources:
            owner = None
            if resource.owner_id is not None:
                owner = (
                    await db.execute(select(User).where(User.id == resource.owner_id))
                ).scalar_one_or_none()

            sync_author_meta(resource)
            position = None
            if owner is not None:
                position = mark_owner_position(
                    resource,
                    user_id=owner.id,
                    username=owner.username,
                    display_name=owner.display_name,
                    real_name=owner.real_name,
                    user_email=owner.email,
                )
            rows.append(
                {
                    "id": resource.id,
                    "title": resource.title,
                    "authors": list(resource.authors or []),
                    "owner_id": resource.owner_id,
                    "owner_username": owner.username if owner else None,
                    "owner_display": owner.display_name if owner else None,
                    "owner_position": position,
                    "meta": [
                        {
                            "position": index + 1,
                            "name": entry.get("name"),
                            "claimed": bool(entry.get("claimed")),
                        }
                        for index, entry in enumerate(resource.authors_meta or [])
                    ],
                }
            )
            if not args.audit:
                await db.commit()
                written += 1

        if args.audit:
            await db.rollback()
        print(
            json.dumps(
                {
                    "tenant": str(tenant_id),
                    "audit": bool(args.audit),
                    "total": len(resources),
                    "written": written,
                    "rows": rows,
                },
                ensure_ascii=False,
            )
        )
        return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
