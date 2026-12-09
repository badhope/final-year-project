"""Allow anonymous forum posting: nullable author + guest key for rate limiting.

未登录访客也能发帖/回帖（讨论区开放，投稿仍要求登录）。匿名内容的作者用
`guest_key`（sha256(secret:tenant:ip) 的前 16 位）标识，只用于两件事：
按 IP 限流、在界面上显示一个固定的短码。不可逆，也不进任何导出。
"""

import sqlalchemy as sa

from alembic import op

revision = "103_anon_forum_posting"
down_revision = "102_forum_reply_consistency"
branch_labels = None
depends_on = None


def upgrade() -> None:
    for table in ("forum_topics", "forum_replies"):
        with op.batch_alter_table(table) as batch:
            batch.alter_column(
                "author_id", existing_type=sa.Integer(), nullable=True
            )
            batch.add_column(sa.Column("guest_key", sa.String(length=24), nullable=True))
            batch.create_index(f"ix_{table}_guest_key", ["guest_key"])


def downgrade() -> None:
    # 有匿名内容时不允许降级：作者列为空会让这些行无法回填。
    bind = op.get_bind()
    for table in ("forum_topics", "forum_replies"):
        rows = bind.execute(
            sa.text(f"SELECT count(*) FROM {table} WHERE author_id IS NULL")
        ).scalar_one()
        if rows:
            raise RuntimeError(f"{table} 仍有 {rows} 条匿名内容，先人工处理再降级")
    for table in ("forum_topics", "forum_replies"):
        with op.batch_alter_table(table) as batch:
            batch.drop_index(f"ix_{table}_guest_key")
            batch.drop_column("guest_key")
            batch.alter_column(
                "author_id", existing_type=sa.Integer(), nullable=False
            )
