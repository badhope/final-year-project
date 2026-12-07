"""Migration 099: page views can carry a narrow entry source."""

from __future__ import annotations

import importlib.util
from pathlib import Path
from types import ModuleType

from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.pool import StaticPool

_MIGRATION_PATH = (
    Path(__file__).resolve().parents[1] / "alembic" / "versions" / "099_page_view_source.py"
)


def _load_migration() -> ModuleType:
    spec = importlib.util.spec_from_file_location("migration_099", _MIGRATION_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_upgrade_adds_nullable_source_and_downgrade_drops_it() -> None:
    migration = _load_migration()
    engine = create_engine(
        "sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
    )
    with engine.begin() as conn:
        conn.execute(
            text(
                "CREATE TABLE page_views (id INTEGER PRIMARY KEY, tenant_id TEXT, path TEXT, referrer TEXT)"
            )
        )
        conn.execute(
            text("INSERT INTO page_views (id, tenant_id, path) VALUES (1, 't1', '/catalog/1')")
        )
        migration.op = Operations(MigrationContext.configure(conn))
        migration.upgrade()

        columns = {col["name"]: col for col in inspect(conn).get_columns("page_views")}
        assert columns["source"]["nullable"] is True
        assert columns["source"]["type"].length == 20
        assert conn.execute(text("SELECT source FROM page_views")).scalar_one() is None

        migration.downgrade()
        assert "source" not in {col["name"] for col in inspect(conn).get_columns("page_views")}
