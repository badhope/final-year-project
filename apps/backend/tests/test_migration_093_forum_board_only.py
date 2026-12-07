"""Migration 093: forum_topic.board_id becomes the only board identity."""

from __future__ import annotations

import importlib.util
from pathlib import Path
from types import ModuleType

import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.pool import StaticPool

_MIGRATION_PATH = (
    Path(__file__).resolve().parents[1] / "alembic" / "versions" / "093_forum_board_only.py"
)


def _load_migration() -> ModuleType:
    spec = importlib.util.spec_from_file_location("migration_093", _MIGRATION_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _engine():
    return create_engine(
        "sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
    )


def _seed(conn) -> None:
    conn.execute(text("CREATE TABLE tenants (id TEXT PRIMARY KEY)"))
    conn.execute(
        text(
            """
            CREATE TABLE forum_boards (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tenant_id TEXT NOT NULL,
                slug TEXT NOT NULL
            )
            """
        )
    )
    conn.execute(
        text(
            """
            CREATE TABLE forum_topics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tenant_id TEXT NOT NULL,
                category TEXT NOT NULL,
                board_id INTEGER
            )
            """
        )
    )
    conn.execute(text("INSERT INTO tenants (id) VALUES ('t1')"))
    conn.execute(
        text(
            """
            INSERT INTO forum_boards (tenant_id, slug)
            VALUES ('t1', 'discussion'), ('t1', 'life')
            """
        )
    )
    conn.execute(
        text(
            """
            INSERT INTO forum_topics (tenant_id, category, board_id)
            VALUES ('t1', 'discussion', 1), ('t1', 'life', NULL)
            """
        )
    )


def test_upgrade_backfills_and_keeps_category_for_old_slot() -> None:
    migration = _load_migration()
    engine = _engine()
    with engine.begin() as conn:
        _seed(conn)
        migration.op = Operations(MigrationContext.configure(conn))
        migration.upgrade()

        rows = conn.execute(
            text("SELECT board_id, COUNT(*) FROM forum_topics GROUP BY board_id")
        ).all()
        assert [(row[0], row[1]) for row in rows] == [(1, 1), (2, 1)]
        columns = {col["name"]: col for col in inspect(conn).get_columns("forum_topics")}
        assert "category" in columns
        assert columns["category"]["nullable"] is True
        assert columns["board_id"]["nullable"] is False


def test_upgrade_refuses_unresolved_board() -> None:
    migration = _load_migration()
    engine = _engine()
    with engine.begin() as conn:
        _seed(conn)
        conn.execute(text("UPDATE forum_topics SET category = 'unknown' WHERE board_id IS NULL"))
        migration.op = Operations(MigrationContext.configure(conn))
        with pytest.raises(RuntimeError, match="still have no board"):
            migration.upgrade()
