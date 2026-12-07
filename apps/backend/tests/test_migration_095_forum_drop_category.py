"""Migration 095: drop the duplicate forum category after the old slot drains."""

from __future__ import annotations

import importlib.util
from pathlib import Path
from types import ModuleType

from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.pool import StaticPool

_MIGRATION_PATH = (
    Path(__file__).resolve().parents[1] / "alembic" / "versions" / "095_forum_drop_category.py"
)


def _load_migration() -> ModuleType:
    spec = importlib.util.spec_from_file_location("migration_095", _MIGRATION_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_upgrade_drops_category_and_downgrade_restores_it() -> None:
    migration = _load_migration()
    engine = create_engine(
        "sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
    )
    with engine.begin() as conn:
        conn.execute(
            text("CREATE TABLE forum_boards (id INTEGER PRIMARY KEY, tenant_id TEXT, slug TEXT)")
        )
        conn.execute(
            text(
                """
                CREATE TABLE forum_topics (
                    id INTEGER PRIMARY KEY,
                    tenant_id TEXT,
                    board_id INTEGER NOT NULL,
                    category TEXT
                )
                """
            )
        )
        conn.execute(text("INSERT INTO forum_boards VALUES (1, 't1', 'discussion')"))
        conn.execute(text("INSERT INTO forum_topics VALUES (1, 't1', 1, NULL)"))
        migration.op = Operations(MigrationContext.configure(conn))
        migration.upgrade()
        assert "category" not in {col["name"] for col in inspect(conn).get_columns("forum_topics")}

        migration.downgrade()
        columns = {col["name"] for col in inspect(conn).get_columns("forum_topics")}
        assert "category" in columns
        assert conn.execute(text("SELECT category FROM forum_topics")).scalar_one() == "discussion"
