"""迁移 122：免费资源批次应可重复执行，也能整体回滚（SQLite 口径）。"""

from __future__ import annotations

import importlib.util
from pathlib import Path
from types import ModuleType

from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import create_engine, text
from sqlalchemy.pool import StaticPool

_MIGRATION_PATH = (
    Path(__file__).resolve().parents[1] / "alembic" / "versions" / "122_toolbox_free.py"
)


def _load_migration() -> ModuleType:
    spec = importlib.util.spec_from_file_location("migration_122", _MIGRATION_PATH)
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
            CREATE TABLE toolbox_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tenant_id TEXT NOT NULL,
                slug TEXT NOT NULL,
                name TEXT NOT NULL,
                url TEXT NOT NULL,
                category TEXT NOT NULL,
                summary TEXT NOT NULL,
                caveat TEXT NOT NULL,
                tags TEXT,
                sort_order INTEGER NOT NULL DEFAULT 0,
                is_active BOOLEAN NOT NULL DEFAULT 1,
                created_at DATETIME NOT NULL
            )
            """
        )
    )
    conn.execute(text("INSERT INTO tenants (id) VALUES ('t1'), ('t2')"))
    conn.execute(
        text(
            """
            INSERT INTO toolbox_items
                (tenant_id, slug, name, url, category, summary, caveat, tags,
                 sort_order, is_active, created_at)
            VALUES
                ('t1', 'legacy-item', '旧条目', 'https://example.org/', 'free',
                 '旧摘要', '旧代价', '旧标签', 1, 1, CURRENT_TIMESTAMP)
            """
        )
    )


def _run(conn, module: ModuleType, action: str) -> None:
    ctx = MigrationContext.configure(conn)
    with Operations.context(ctx):
        getattr(module, action)()


def test_122_seed_rows_are_complete_and_ordered() -> None:
    module = _load_migration()
    seed = module.SEED

    assert len(seed) == 89
    assert len({row[0] for row in seed}) == len(seed)
    assert len({row[3] for row in seed}) == len(seed)
    assert all(row[1] == "free" for row in seed)
    assert all(row[3].startswith(("http://", "https://")) for row in seed)
    assert all(row[4].strip() and row[5].strip() for row in seed)
    # 与 ToolboxItem 的列长度保持一致，别等 Postgres 在迁移时才报错。
    limits = (40, 16, 80, 300, 200, 200, 120)
    assert all(all(len(row[i]) <= limits[i] for i in range(7)) for row in seed)
    assert len({row[7] for row in seed}) == len(seed)


def test_122_inserts_free_items_and_is_idempotent() -> None:
    module = _load_migration()
    engine = _engine()
    with engine.begin() as conn:
        _seed(conn)
    with engine.begin() as conn:
        _run(conn, module, "upgrade")
        _run(conn, module, "upgrade")

    with engine.connect() as conn:
        total = conn.execute(text("SELECT COUNT(*) FROM toolbox_items")).scalar_one()
        free = conn.execute(
            text("SELECT COUNT(*) FROM toolbox_items WHERE category = 'free'")
        ).scalar_one()
        empty = conn.execute(
            text("SELECT COUNT(*) FROM toolbox_items WHERE caveat = '' OR summary = ''")
        ).scalar_one()
        per_tenant = conn.execute(
            text(
                "SELECT tenant_id, COUNT(*) FROM toolbox_items GROUP BY tenant_id ORDER BY tenant_id"
            )
        ).all()

    assert total == 179  # 1 条旧数据 + 89 条 × 2 个租户，重复执行不翻倍
    assert free == 179
    assert empty == 0
    assert per_tenant == [("t1", 90), ("t2", 89)]


def test_122_downgrade_removes_only_seeded_slugs() -> None:
    module = _load_migration()
    engine = _engine()
    with engine.begin() as conn:
        _seed(conn)
    with engine.begin() as conn:
        _run(conn, module, "upgrade")
        _run(conn, module, "downgrade")

    with engine.connect() as conn:
        rows = conn.execute(text("SELECT slug FROM toolbox_items")).all()
    assert rows == [("legacy-item",)]
