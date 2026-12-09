"""「我用了」的记录表：给工具库条目加一个人数。

只建表，不加计数列——16 条一次的 count 查询比维护冗余列便宜，也不会
因为漏更新而数字漂。唯一键 (tenant_id, item_id, actor_key) 负责去重：
同一个人同一条目只算一次。
"""

import sqlalchemy as sa

from alembic import op

revision = "107_toolbox_item_uses"
down_revision = "106_toolbox_items"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "toolbox_item_uses",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("tenant_id", sa.Uuid(), nullable=False),
        sa.Column("item_id", sa.Integer(), nullable=False),
        sa.Column("actor_key", sa.String(length=64), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenants.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["item_id"], ["toolbox_items.id"], ondelete="CASCADE"),
        sa.UniqueConstraint(
            "tenant_id", "item_id", "actor_key", name="uq_toolbox_item_use_actor"
        ),
    )
    op.create_index("ix_toolbox_item_uses_tenant_id", "toolbox_item_uses", ["tenant_id"])
    op.create_index("ix_toolbox_item_uses_item_id", "toolbox_item_uses", ["item_id"])

    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("ALTER TABLE toolbox_item_uses ENABLE ROW LEVEL SECURITY")
        op.execute("ALTER TABLE toolbox_item_uses FORCE ROW LEVEL SECURITY")
        op.execute(
            """
            CREATE POLICY tenant_isolation ON toolbox_item_uses
                USING (tenant_id::text = current_setting('app.current_tenant_id', true))
                WITH CHECK (tenant_id::text = current_setting('app.current_tenant_id', true))
            """
        )


def downgrade() -> None:
    op.drop_index("ix_toolbox_item_uses_item_id", table_name="toolbox_item_uses")
    op.drop_index("ix_toolbox_item_uses_tenant_id", table_name="toolbox_item_uses")
    op.drop_table("toolbox_item_uses")
