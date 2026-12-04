"""Regression for the third-edition move in migration 080.

The real migration runs inside PostgreSQL (`DO $$ ... $$` plus RLS), so this
test has two guards:

1. the migration file still contains the move and the `COALESCE` backfill;
2. the same update, expressed in portable SQL, moves `1/07` rows to `2/03`
   and leaves every other row alone.

The second half is the data-level regression: if the backfill is dropped,
`publish_at` stays null and this test fails.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

MIGRATION_PATH = (
    Path(__file__).resolve().parents[1]
    / "alembic"
    / "versions"
    / "080_third_edition_gamification.py"
)


def test_080_migration_still_moves_third_edition() -> None:
    source = MIGRATION_PATH.read_text(encoding="utf-8")
    for fragment in (
        "UPDATE resources",
        "SET issue_id = target_issue",
        "volume = '2'",
        "issue = '03'",
        "publish_at = COALESCE(publish_at, created_at)",
        "AND volume = '1'",
        "(issue = '07' OR issue = '7')",
    ):
        assert fragment in source, f"migration 080 lost: {fragment}"


def test_080_move_preserves_other_rows_and_backfills_publish_at() -> None:
    conn = sqlite3.connect(":memory:")
    conn.executescript(
        """
        CREATE TABLE volumes (
            id INTEGER PRIMARY KEY,
            tenant_id TEXT NOT NULL,
            number TEXT NOT NULL
        );
        CREATE TABLE issues (
            id INTEGER PRIMARY KEY,
            tenant_id TEXT NOT NULL,
            volume_id INTEGER NOT NULL,
            number TEXT NOT NULL
        );
        CREATE TABLE resources (
            id INTEGER PRIMARY KEY,
            tenant_id TEXT NOT NULL,
            volume TEXT NOT NULL,
            issue TEXT NOT NULL,
            issue_id INTEGER,
            publish_at TEXT,
            created_at TEXT NOT NULL
        );
        INSERT INTO volumes (id, tenant_id, number) VALUES (2, 'tenant-a', '2');
        INSERT INTO issues (id, tenant_id, volume_id, number)
            VALUES (20, 'tenant-a', 2, '03');
        INSERT INTO resources (id, tenant_id, volume, issue, issue_id, publish_at, created_at)
            VALUES
                (1, 'tenant-a', '1', '07', 7, NULL, '2026-11-24T10:00:00Z'),
                (2, 'tenant-a', '1', '7',  7, '2026-11-25T10:00:00Z', '2026-11-25T09:00:00Z'),
                (3, 'tenant-a', '1', '06', 6, NULL, '2026-11-20T10:00:00Z'),
                (4, 'tenant-b', '1', '07', 7, NULL, '2026-11-24T10:00:00Z');
        """
    )

    target_issue = conn.execute(
        """
        SELECT i.id
        FROM issues i
        JOIN volumes v ON v.id = i.volume_id AND v.tenant_id = i.tenant_id
        WHERE i.tenant_id = 'tenant-a' AND v.number = '2' AND i.number = '03'
        LIMIT 1
        """
    ).fetchone()[0]
    assert target_issue == 20

    conn.execute(
        """
        UPDATE resources
        SET issue_id = ?,
            volume = '2',
            issue = '03',
            publish_at = COALESCE(publish_at, created_at)
        WHERE tenant_id = 'tenant-a'
          AND volume = '1'
          AND (issue = '07' OR issue = '7')
        """,
        (target_issue,),
    )

    moved = conn.execute(
        "SELECT id, volume, issue, issue_id, publish_at FROM resources WHERE id IN (1, 2) ORDER BY id"
    ).fetchall()
    assert moved == [
        (1, "2", "03", 20, "2026-11-24T10:00:00Z"),
        (2, "2", "03", 20, "2026-11-25T10:00:00Z"),
    ]
    untouched = conn.execute(
        "SELECT id, volume, issue, issue_id, publish_at FROM resources WHERE id IN (3, 4) ORDER BY id"
    ).fetchall()
    assert untouched == [
        (3, "1", "06", 6, None),
        (4, "1", "07", 7, None),
    ]
    conn.close()
