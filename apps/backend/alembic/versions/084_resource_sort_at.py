"""084 — indexable newest-sort column for resources.

「最新发布」排序原来在 SQL 里现算 ``coalesce(publish_at, created_at)``，表达式
没法走索引；“发现”页 first-lines 与搜索兜底排序按它倒序取前 N 条时，只能整表
排序。这里把同一个值固化成存储生成列（值恒等于原表达式，口径不变），再建一个
``(tenant_id, sort_at DESC, id DESC)`` 的复合索引，租户过滤 + 倒序 + 兜底一个
索引走完。

PostgreSQL 的生成列在 ALTER TABLE 时自动为存量行计算，不需要回填。SQLite 由
create_all 从 metadata 建表（测试不跑迁移），所以非 PG 分支直接跳过。
"""

from __future__ import annotations

from alembic import op

revision = "084_resource_sort_at"
down_revision = "083_cover_opacity"
branch_labels = None
depends_on = None


def upgrade() -> None:
    if op.get_bind().dialect.name != "postgresql":
        return
    op.execute(
        "ALTER TABLE resources ADD COLUMN IF NOT EXISTS sort_at timestamptz "
        "GENERATED ALWAYS AS (coalesce(publish_at, created_at)) STORED"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_resources_tenant_sort "
        "ON resources (tenant_id, sort_at DESC, id DESC)"
    )


def downgrade() -> None:
    if op.get_bind().dialect.name != "postgresql":
        return
    op.execute("DROP INDEX IF EXISTS ix_resources_tenant_sort")
    op.execute("ALTER TABLE resources DROP COLUMN IF EXISTS sort_at")
