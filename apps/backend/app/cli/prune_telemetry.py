"""Prune anonymous telemetry past its retention window (idempotent).

Usage (backend venv, app env loaded):

    python -m app.cli.prune_telemetry [--days 90] [--dry-run]

``/api/privacy`` promises匿名页面访问记录保留 90 天; nothing used to enforce it,
so ``page_views``/``product_events`` grew forever. Analytics endpoints cap
their window at 90 days, so pruning at 90 never removes a row a report still
reads. Safe to run daily from cron; a partial failure leaves older rows behind
rather than touching recent data.
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, func, select

from app.core import db as db_module
from app.core.config import get_settings
from app.core.retention import PAGE_VIEW_RETENTION_DAYS, PRODUCT_EVENT_RETENTION_DAYS
from app.domain.catalog.models import PageView, ProductEvent


async def _prune(
    model: type[PageView] | type[ProductEvent], cutoff: datetime, dry_run: bool
) -> int:
    column = model.created_at
    async with db_module.async_session_factory() as session:
        doomed = (
            await session.execute(select(func.count(model.id)).where(column < cutoff))
        ).scalar_one()
        if dry_run or doomed == 0:
            return int(doomed)
        await session.execute(delete(model).where(column < cutoff))
        await session.commit()
        return int(doomed)


async def prune(days: int, dry_run: bool) -> int:
    now = datetime.now(UTC)
    cutoff = now - timedelta(days=days)
    print(f"cutoff: {cutoff.isoformat()} (keep last {days} days)")
    total = 0
    for model, days_default in (
        (PageView, PAGE_VIEW_RETENTION_DAYS),
        (ProductEvent, PRODUCT_EVENT_RETENTION_DAYS),
    ):
        if days > days_default:
            print(f"{model.__name__}: skipped (window {days}d exceeds policy {days_default}d)")
            continue
        removed = await _prune(model, cutoff, dry_run)
        print(f"{model.__name__}: {'[dry-run] would delete' if dry_run else 'deleted'} {removed}")
        total += removed
    print(f"total: {total}")
    return total


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Prune anonymous telemetry rows.")
    parser.add_argument("--days", type=int, default=PAGE_VIEW_RETENTION_DAYS)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    if not get_settings().database_url:
        print("DATABASE_URL is not set; run with the app env loaded.", file=sys.stderr)
        return 3
    return asyncio.run(_run(args))


async def _run(args: argparse.Namespace) -> int:
    try:
        return await prune(days=args.days, dry_run=args.dry_run)
    finally:
        await db_module.dispose_engine()


if __name__ == "__main__":
    raise SystemExit(main())
