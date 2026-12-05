"""Full-text index backfill for Meilisearch (idempotent, safe to re-run).

Usage (inside the backend venv, with the app's env loaded):

    RUBBISH_MEILISEARCH_URL=http://127.0.0.1:7700 \
    RUBBISH_MEILISEARCH_API_KEY=... \
    python -m app.cli.backfill_search [--batch 200] [--dry-run]

Why a script instead of a migration: the index is derived data. It must be
rebuildable at any time without touching the source of truth, and a failed
backfill must never block a deploy. The DB stays authoritative — search
results are always re-fetched through the publication filter before display.
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from typing import Any

from sqlalchemy import select

from app.core.config import get_settings
from app.core.db import async_session_factory, dispose_engine
from app.core.search import (
    PRIMARY_KEY,
    _get_client,
    _index_name,
    _to_document,
    search_enabled,
)
from app.core.tenant import TENANT_CONTEXT_VAR


async def _tenant_ids() -> list[Any]:
    """All tenant ids, read before any tenant context is set."""
    from app.models import Tenant

    async with async_session_factory() as session:
        return list((await session.execute(select(Tenant.id))).scalars().all())


async def _resource_ids(tenant_id: Any) -> list[int]:
    from app.domain.catalog.models import Resource

    async with async_session_factory() as session:
        return list(
            (
                await session.execute(
                    select(Resource.id).where(Resource.tenant_id == tenant_id).order_by(Resource.id)
                )
            )
            .scalars()
            .all()
        )


async def _documents(tenant_id: Any, ids: list[int]) -> list[dict[str, Any]]:
    from app.domain.catalog.models import Resource

    async with async_session_factory() as session:
        rows = (
            await session.execute(
                select(Resource).where(Resource.tenant_id == tenant_id, Resource.id.in_(ids))
            )
        ).scalars()
        return [_to_document(r) for r in rows]


async def backfill(batch: int, dry_run: bool) -> int:
    if not search_enabled():
        print("RUBBISH_MEILISEARCH_URL is empty — nothing to do (search stays on DB ILIKE).")
        return 1
    client = await _get_client()
    if client is None:
        print("Meilisearch client unavailable (server down or SDK missing).")
        return 2

    index = client.index(_index_name())
    total = 0
    for tenant_id in await _tenant_ids():
        TENANT_CONTEXT_VAR.set(tenant_id)
        ids = await _resource_ids(tenant_id)
        print(f"tenant {tenant_id}: {len(ids)} resources")
        for start in range(0, len(ids), batch):
            chunk = ids[start : start + batch]
            docs = await _documents(tenant_id, chunk)
            if dry_run:
                print(f"  [dry-run] would index {len(docs)} docs")
                continue
            task = await index.add_documents(docs, PRIMARY_KEY)
            # Wait for the batch to be processed so progress is observable;
            # raise_for_status makes a rejected batch (e.g. bad primary key)
            # fail loudly instead of leaving a silently empty index.
            await client.wait_for_task(
                task.task_uid, timeout_in_ms=60_000, raise_for_status=True
            )
            total += len(docs)
            print(f"  indexed {start + len(docs)}/{len(ids)}")
    if not dry_run:
        stats = await index.get_stats()
        print(f"done: pushed {total} docs; index has {stats.number_of_documents} docs")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Backfill the Meilisearch resource index.")
    parser.add_argument("--batch", type=int, default=200)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    if not get_settings().database_url:
        print("DATABASE_URL is not set; run with the app env loaded.", file=sys.stderr)
        return 3
    return asyncio.run(_run(args))


async def _run(args: argparse.Namespace) -> int:
    try:
        return await backfill(batch=args.batch, dry_run=args.dry_run)
    finally:
        await dispose_engine()


if __name__ == "__main__":
    raise SystemExit(main())
