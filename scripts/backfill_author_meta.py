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
from copy import deepcopy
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
from app.domain.catalog.author_meta import (
    mark_owner_position,
    mark_position_claimed,
    sync_author_meta,
)
from app.domain.catalog.models import Resource
from app.models import AuditLog, User
from sqlalchemy import select, text
from sqlalchemy.orm.attributes import flag_modified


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
    parser.add_argument(
        "--repair", action="store_true", help="修复缺失、长度或姓名不一致的署名结构"
    )
    parser.add_argument("--bind-owner", default="", help="资源id:署名位，人工确认后绑定主归属人")
    parser.add_argument(
        "--backfill-claimed-identity",
        action="store_true",
        help="把已认领作者位缺失的 username/email 从账号资料回填（默认 dry-run）",
    )
    parser.add_argument("--apply", action="store_true", help="与 --backfill-claimed-identity 搭配，真正写库")
    parser.add_argument("--ids", default="", help="逗号分隔的资源 id")
    parser.add_argument("--limit", type=int, default=0)
    args = parser.parse_args()
    if not (
        args.all
        or args.audit
        or args.ids
        or args.repair
        or args.bind_owner
        or args.backfill_claimed_identity
    ):
        parser.error("需要 --all、--audit、--repair、--bind-owner、--ids 或 --backfill-claimed-identity")

    async with async_session_factory() as db:
        tenant_id = await _active_tenant(db)

        if args.backfill_claimed_identity:
            stmt = (
                select(Resource)
                .where(Resource.tenant_id == tenant_id)
                .order_by(Resource.id.asc())
            )
            if args.ids:
                stmt = stmt.where(Resource.id.in_([int(x) for x in args.ids.split(",") if x.strip()]))
            if args.limit:
                stmt = stmt.limit(args.limit)
            resources = (await db.execute(stmt)).scalars().all()

            user_ids = {
                int(entry.get("user_id"))
                for resource in resources
                for entry in (resource.authors_meta or [])
                if isinstance(entry, dict)
                and entry.get("claimed")
                and entry.get("user_id") is not None
                and (not entry.get("username") or not entry.get("email"))
            }
            users = {}
            if user_ids:
                rows = (
                    await db.execute(select(User).where(User.id.in_(user_ids)))
                ).scalars()
                users = {int(user.id): user for user in rows}

            report: list[dict[str, object]] = []
            changed_resources = 0
            filled_fields = 0
            unresolved = 0
            for resource in resources:
                meta = deepcopy(list(resource.authors_meta or []))
                changed = False
                entries: list[dict[str, object]] = []
                for index, entry in enumerate(meta):
                    if not isinstance(entry, dict) or not entry.get("claimed"):
                        continue
                    user_id = entry.get("user_id")
                    user = users.get(int(user_id)) if user_id is not None else None
                    missing_username = not entry.get("username")
                    missing_email = not entry.get("email")
                    if not (missing_username or missing_email):
                        continue
                    patch: dict[str, object] = {}
                    if user is not None:
                        if missing_username and user.username:
                            patch["username"] = user.username
                        if missing_email and user.email:
                            patch["email"] = user.email
                    if patch:
                        entry.update(patch)
                        changed = True
                        filled_fields += len(patch)
                    else:
                        unresolved += 1
                    entries.append(
                        {
                            "position": index + 1,
                            "name": entry.get("name"),
                            "user_id": user_id,
                            "missing_username": missing_username,
                            "missing_email": missing_email,
                            "resolved_username": bool(entry.get("username")),
                            "resolved_email": bool(entry.get("email")),
                        }
                    )
                if changed:
                    resource.authors_meta = meta
                    # JSONB 的嵌套 dict 原地改不会被 SQLAlchemy 判脏；显式标脏。
                    flag_modified(resource, "authors_meta")
                    changed_resources += 1
                    db.add(
                        AuditLog(
                            tenant_id=tenant_id,
                            actor_user_id=None,
                            action="catalog.resource.author_identity_backfill",
                            target_type="resource",
                            target_id=str(resource.id),
                            payload={"source": "script", "fields": "username,email"},
                        )
                    )
                    if args.apply:
                        await db.commit()
                report.append(
                    {
                        "id": resource.id,
                        "title": resource.title,
                        "changed": changed,
                        "entries": entries,
                    }
                )
            if not args.apply:
                await db.rollback()
            print(
                json.dumps(
                    {
                        "tenant": str(tenant_id),
                        "mode": "apply" if args.apply else "dry-run",
                        "resources_scanned": len(resources),
                        "resources_changed": changed_resources,
                        "fields_filled": filled_fields,
                        "unresolved_entries": unresolved,
                        "rows": report,
                    },
                    ensure_ascii=False,
                )
            )
            return 0

        if args.bind_owner:
            try:
                resource_id, position = (int(x) for x in args.bind_owner.split(":", 1))
            except ValueError:
                parser.error("--bind-owner 格式应为 资源id:署名位")
            resource = (
                await db.execute(
                    select(Resource).where(
                        Resource.id == resource_id, Resource.tenant_id == tenant_id
                    )
                )
            ).scalar_one_or_none()
            if resource is None:
                parser.error(f"资源 {resource_id} 不存在")
            if resource.owner_id is None:
                parser.error(f"资源 {resource_id} 没有主归属人")
            if not 1 <= position <= len(resource.authors or []):
                parser.error(f"署名位必须在 1–{len(resource.authors or [])} 之间")
            owner = (
                await db.execute(select(User).where(User.id == resource.owner_id))
            ).scalar_one()
            # 按姓名接收旧位，而不是按下标：结构已坏（长度或姓名对不上）时，
            # 旧条目里的 ORCID/认领不能顺势挂到新名字上。
            before = list(resource.authors_meta or [])
            sync_author_meta(resource, preserve_meta=before)
            mark_position_claimed(
                resource,
                position,
                owner.id,
                user_email=owner.email,
                user_username=owner.username,
            )
            db.add(
                AuditLog(
                    tenant_id=tenant_id,
                    actor_user_id=None,
                    action="catalog.resource.author_position_bind",
                    target_type="resource",
                    target_id=str(resource_id),
                    payload={"owner_id": owner.id, "position": position, "source": "script"},
                )
            )
            await db.commit()
            print(
                json.dumps(
                    {
                        "tenant": str(tenant_id),
                        "resource_id": resource_id,
                        "owner_id": owner.id,
                        "position": position,
                        "meta": [
                            {
                                "position": index + 1,
                                "name": entry.get("name"),
                                "claimed": bool(entry.get("claimed")),
                            }
                            for index, entry in enumerate(resource.authors_meta or [])
                        ],
                    },
                    ensure_ascii=False,
                )
            )
            return 0

        ids = [int(x) for x in args.ids.split(",") if x.strip()]
        stmt = select(Resource).where(Resource.tenant_id == tenant_id).order_by(Resource.id.asc())
        if not args.repair:
            stmt = stmt.where(Resource.authors_meta.is_(None))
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

            # 与 bind-owner 同一规则：按姓名接收旧位。长度或姓名对不上的
            # 旧结构（例如资源 109 只剩一条错名 meta）不能把字段顺位继承。
            before = list(resource.authors_meta or [])
            sync_author_meta(resource, preserve_meta=before)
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
            if before != (resource.authors_meta or []):
                db.add(
                    AuditLog(
                        tenant_id=tenant_id,
                        actor_user_id=None,
                        action="catalog.resource.author_meta_repair",
                        target_type="resource",
                        target_id=str(resource.id),
                        payload={"source": "script"},
                    )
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
