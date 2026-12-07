"""092 — 后台任务表。

导出类任务从「请求里同步跑 3 分钟」改成「排队 + worker」。表很小：
一行一个任务，payload/result 都是 JSONB，status 四态。
"""

from __future__ import annotations

from alembic import op

revision = "092_background_jobs"
down_revision = "091_topic_view_count"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS background_jobs (
            id VARCHAR(36) PRIMARY KEY,
            tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
            kind VARCHAR(40) NOT NULL,
            status VARCHAR(16) NOT NULL DEFAULT 'queued',
            payload JSONB NOT NULL DEFAULT '{}'::jsonb,
            result JSONB,
            error TEXT,
            attempts INTEGER NOT NULL DEFAULT 0,
            created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
            started_at TIMESTAMPTZ,
            finished_at TIMESTAMPTZ
        )
        """
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_background_jobs_tenant_id ON background_jobs (tenant_id)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_background_jobs_pick ON background_jobs (status, created_at)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_background_jobs_tenant_created"
        " ON background_jobs (tenant_id, created_at DESC)"
    )
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("ALTER TABLE background_jobs ENABLE ROW LEVEL SECURITY")
        op.execute("ALTER TABLE background_jobs FORCE ROW LEVEL SECURITY")
        op.execute(
            """
            CREATE POLICY tenant_isolation ON background_jobs
                USING (tenant_id::text = current_setting('app.current_tenant_id', true))
                WITH CHECK (tenant_id::text = current_setting('app.current_tenant_id', true))
            """
        )


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("DROP POLICY IF EXISTS tenant_isolation ON background_jobs")
        op.execute("ALTER TABLE background_jobs NO FORCE ROW LEVEL SECURITY")
        op.execute("ALTER TABLE background_jobs DISABLE ROW LEVEL SECURITY")
    op.execute("DROP TABLE IF EXISTS background_jobs")
