"""Migration 094: normalise the historical submission status alias."""

from __future__ import annotations

import importlib.util
from pathlib import Path
from types import ModuleType

from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import create_engine, text
from sqlalchemy.pool import StaticPool

_MIGRATION_PATH = (
    Path(__file__).resolve().parents[1] / "alembic" / "versions" / "094_submission_status.py"
)


def _load_migration() -> ModuleType:
    spec = importlib.util.spec_from_file_location("migration_094", _MIGRATION_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_upgrade_maps_approved_to_accepted() -> None:
    migration = _load_migration()
    engine = create_engine(
        "sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
    )
    with engine.begin() as conn:
        conn.execute(text("CREATE TABLE submissions (id INTEGER PRIMARY KEY, status TEXT)"))
        conn.execute(
            text(
                "INSERT INTO submissions (id, status) VALUES "
                "(1, 'approved'), (2, 'accepted'), (3, 'rejected')"
            )
        )
        migration.op = Operations(MigrationContext.configure(conn))
        migration.upgrade()
        rows = conn.execute(text("SELECT id, status FROM submissions ORDER BY id")).all()
        assert [(row[0], row[1]) for row in rows] == [
            (1, "accepted"),
            (2, "accepted"),
            (3, "rejected"),
        ]
