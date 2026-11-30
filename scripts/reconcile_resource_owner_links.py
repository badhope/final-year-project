#!/usr/bin/env python3
# ruff: noqa: E402
"""补齐“目录资源已有 owner、但没有 accepted 关联投稿”的历史文章。

为什么需要：`/api/submissions/mine`、个人主页的发表统计、创作者中心的
已发表计数都从 ``submissions`` 读，而不是直接读 ``resources.owner_id``。
当一篇资源被后台直接设置 owner（或早期导入时只写了 owner）却没有对应的
accepted 记录，作者在“我的文章”里看不到它，统计也会少算。

本脚本只做反查补齐，不覆盖已有记录、不改资源归属：
- 对每个 owner_id 非空、且不存在 accepted/approved 关联投稿的资源，
  按资源字段创建一条 accepted 记录；
- 创建前逐条打印，默认 dry-run，加 ``--apply`` 才落库；
- 每条写入 AuditLog，便于追溯。

用法（在 apps/backend 下）::

    PYTHONPATH=. .venv/bin/python ../../scripts/reconcile_resource_owner_links.py
    PYTHONPATH=. .venv/bin/python ../../scripts/reconcile_resource_owner_links.py --apply
    ... --ids 154,206,253
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path
from uuid import UUID

_ROOT = Path(__file__).resolve().parents[1]
for _candidate in (_ROOT / "apps" / "backend", _ROOT):
    if (_candidate / "app").is_dir():
        sys.path.insert(0, str(_candidate))
        break

from sqlalchemy import select, text

import app.main  # noqa: F401
from app.core.db import async_session_factory
from app.core.tenant import TENANT_CONTEXT_VAR
from app.core.tracks import normalize_track
from app.domain.catalog.models import Resource
from app.domain.submission.models import Submission
from app.models import AuditLog, User


async def _active_tenant(db) -> UUID:
    tenant_id = (
        await db.execute(text("SELECT id FROM tenants WHERE is_active=true ORDER BY id LIMIT 1"))
    ).scalar_one()
    TENANT_CONTEXT_VAR.set(tenant_id)
    await db.rollback()
    return tenant_id


async def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true", help="真正落库；默认只打印")
    parser.add_argument("--ids", default="", help="逗号分隔的资源 id")
    parser.add_argument(
        "--include-unpublished",
        action="store_true",
        help="也处理草稿/审稿中的资源；默认只补已发表文章",
    )
    args = parser.parse_args()

    ids = [int(x) for x in args.ids.split(",") if x.strip()]
    async with async_session_factory() as db:
        tenant_id = await _active_tenant(db)
        stmt = select(Resource).where(
            Resource.tenant_id == tenant_id,
            Resource.owner_id.is_not(None),
        )
        if not args.include_unpublished:
            # 草稿/审稿中的资源还没发表，补 accepted 记录会提前出现在
            # “我的文章”和发表统计里；默认不碰，需要时显式放开。
            stmt = stmt.where(Resource.publication_status == "published")
        if ids:
            stmt = stmt.where(Resource.id.in_(ids))
        resources = (await db.execute(stmt.order_by(Resource.id.asc()))).scalars().all()

        rows: list[dict[str, object]] = []
        created = 0
        for resource in resources:
            existing = (
                await db.execute(
                    select(Submission.id).where(
                        Submission.resource_id == resource.id,
                        Submission.submitted_by == resource.owner_id,
                        Submission.tenant_id == tenant_id,
                        Submission.status.in_(("accepted", "approved")),
                    )
                )
            ).scalar_one_or_none()
            if existing is not None:
                continue
            owner = (
                await db.execute(select(User).where(User.id == resource.owner_id))
            ).scalar_one_or_none()
            row = {
                "resource_id": resource.id,
                "title": resource.title,
                "owner_id": resource.owner_id,
                "owner_username": owner.username if owner else None,
                "status": resource.publication_status,
            }
            rows.append(row)
            if not args.apply:
                continue
            db.add(
                Submission(
                    tenant_id=tenant_id,
                    submitted_by=resource.owner_id,
                    resource_id=resource.id,
                    title=resource.title,
                    type=resource.type,
                    authors=resource.authors,
                    year=resource.year,
                    venue=resource.venue,
                    discipline=resource.discipline,
                    subdiscipline=resource.subdiscipline,
                    track=normalize_track(resource.track),
                    keywords=resource.keywords or [],
                    jel_codes=[],
                    tags=resource.tags or [],
                    abstract=resource.abstract or "",
                    preview=resource.preview or "",
                    status="accepted",
                    admin_note="历史归属补齐：由资源 owner 反推的关联作品记录",
                )
            )
            db.add(
                AuditLog(
                    tenant_id=tenant_id,
                    actor_user_id=None,
                    action="catalog.resource.owner_link_backfill",
                    target_type="resource",
                    target_id=str(resource.id),
                    payload={"owner_id": resource.owner_id, "source": "script"},
                )
            )
            await db.commit()
            created += 1

        print(
            json.dumps(
                {
                    "tenant": str(tenant_id),
                    "apply": args.apply,
                    "candidates": len(rows),
                    "created": created,
                    "rows": rows,
                },
                ensure_ascii=False,
            )
        )
        return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
