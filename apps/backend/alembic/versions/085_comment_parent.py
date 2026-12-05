"""085 — one-level replies for reader comments.

评论原来没有父子关系：想追问只能再发一条顶层评论，列表里看不出谁在回谁。
这里加 ``parent_id``（自引用，``ON DELETE CASCADE``）：顶层评论为空，回复挂
在顶层评论上。只允许一层——回复不能再被回复，否则分页、渲染和审核都会变成
一棵任意深的树，而实际对话里第三层已经很少见。

生产是 PostgreSQL，测试走 ``create_all``（不跑迁移），DDL 全部带 ``IF EXISTS``
以便重复执行。
"""

from __future__ import annotations

from alembic import op

revision = "085_comment_parent"
down_revision = "084_resource_sort_at"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    op.execute("ALTER TABLE comments ADD COLUMN IF NOT EXISTS parent_id INTEGER NULL")
    if bind.dialect.name == "postgresql":
        exists = bind.exec_driver_sql(
            "SELECT 1 FROM pg_constraint WHERE conname = 'fk_comments_parent' LIMIT 1"
        ).first()
        if exists is None:
            op.execute(
                "ALTER TABLE comments ADD CONSTRAINT fk_comments_parent "
                "FOREIGN KEY (parent_id) REFERENCES comments (id) ON DELETE CASCADE"
            )
    op.execute("CREATE INDEX IF NOT EXISTS ix_comments_parent_id ON comments (parent_id)")


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS ix_comments_parent_id")
    if op.get_bind().dialect.name == "postgresql":
        op.execute("ALTER TABLE comments DROP CONSTRAINT IF EXISTS fk_comments_parent")
    op.execute("ALTER TABLE comments DROP COLUMN IF EXISTS parent_id")
