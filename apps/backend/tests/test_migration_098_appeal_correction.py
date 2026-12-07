"""Migration 098: author corrections carry an optional public title."""

from __future__ import annotations

import importlib.util
from pathlib import Path
from types import ModuleType

from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.pool import StaticPool

_MIGRATION_PATH = (
    Path(__file__).resolve().parents[1] / "alembic" / "versions" / "098_appeal_correction.py"
)


def _load_migration() -> ModuleType:
    spec = importlib.util.spec_from_file_location("migration_098", _MIGRATION_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_upgrade_adds_nullable_title_and_downgrade_drops_it() -> None:
    migration = _load_migration()
    engine = create_engine(
        "sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
    )
    with engine.begin() as conn:
        conn.execute(
            text(
                "CREATE TABLE appeals (id INTEGER PRIMARY KEY, tenant_id TEXT, kind TEXT, reason TEXT)"
            )
        )
        migration.op = Operations(MigrationContext.configure(conn))
        migration.upgrade()

        columns = {col["name"]: col for col in inspect(conn).get_columns("appeals")}
        assert columns["title"]["nullable"] is True
        assert columns["title"]["type"].length == 120

        migration.downgrade()
        assert "title" not in {col["name"] for col in inspect(conn).get_columns("appeals")}
