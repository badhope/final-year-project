#!/usr/bin/env python3
# ruff: noqa: E402
"""回填每篇刊出文章的持久 DOCX/PDF 预览资产。

用法（在 apps/backend 下）::

    PYTHONPATH=. .venv/bin/python ../../scripts/backfill_resource_previews.py --audit
    PYTHONPATH=. .venv/bin/python ../../scripts/backfill_resource_previews.py --all
    PYTHONPATH=. .venv/bin/python ../../scripts/backfill_resource_previews.py --ids 317,295

--audit 只读；--all 生成缺失/过期项；--force 连未过期也重做。
每次生成后立即 commit，长任务中断不会丢已完成的行。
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

import app.main  # noqa: F401  # 初始化模块与路由
from app.core.db import async_session_factory
from app.core.tenant import TENANT_CONTEXT_VAR
from app.domain.catalog.models import Resource
from app.domain.catalog.preview_assets import (
    audit_preview_assets,
    ensure_resource_preview,
)
from sqlalchemy import select, text


async def _active_tenant(db) -> UUID:
    tenant_id = (
        await db.execute(
            text("SELECT id FROM tenants WHERE is_active=true ORDER BY id LIMIT 1")
        )
    ).scalar_one()
    TENANT_CONTEXT_VAR.set(tenant_id)
    # 让下一次查询重新 BEGIN，触发 SET LOCAL app.current_tenant_id。
    await db.rollback()
    return tenant_id


async def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--all", action="store_true", help="生成所有缺失/过期项")
    parser.add_argument("--audit", action="store_true", help="只审计，不写文件")
    parser.add_argument("--force", action="store_true", help="忽略缓存强制重做")
    parser.add_argument("--ids", default="", help="逗号分隔的资源 id")
    parser.add_argument("--limit", type=int, default=0)
    args = parser.parse_args()

    async with async_session_factory() as db:
        tenant_id = await _active_tenant(db)
        if args.audit:
            report = await audit_preview_assets(db, tenant_id=tenant_id, check_stale=True, limit=10_000)
            print(json.dumps(report, ensure_ascii=False))
            return 0
        if not args.all and not args.ids:
            parser.error("需要 --all、--audit 或 --ids")

        ids = [int(x) for x in args.ids.split(",") if x.strip()]
        stmt = select(Resource).where(Resource.tenant_id == tenant_id).order_by(Resource.id.asc())
        if ids:
            stmt = stmt.where(Resource.id.in_(ids))
        if args.limit:
            stmt = stmt.limit(args.limit)
        resources = (await db.execute(stmt)).scalars().all()

        done = failed = cached = 0
        failures = []
        for resource in resources:
            try:
                result = await ensure_resource_preview(db, resource, force=args.force)
                await db.commit()
                if result.cached:
                    cached += 1
                else:
                    done += 1
                if result.pdf_error:
                    failures.append({"id": resource.id, "title": resource.title, "error": result.pdf_error})
            except Exception as exc:  # noqa: BLE001 - 单篇失败不影响整批
                await db.rollback()
                failed += 1
                failures.append({"id": resource.id, "title": resource.title, "error": f"{type(exc).__name__}: {exc}"[:300]})
        print(
            json.dumps(
                {
                    "tenant": str(tenant_id),
                    "total": len(resources),
                    "generated": done,
                    "cached": cached,
                    "failed": failed,
                    "failures": failures[:50],
                },
                ensure_ascii=False,
            )
        )
        return 1 if failed else 0

if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
