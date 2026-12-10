"""把工具库两张表的权限补给应用角色。

背景：1.37.63 上线后匿名点「我用了」直接 500——
``permission denied for sequence toolbox_item_uses_id_seq``。生产上应用用
非 superuser 的 ``rubbish_app`` 连库，表的所有者是执行迁移的角色；106 的
种子是在迁移事务里插的（迁移角色有权限），所以问题一直藏到第一次应用写。

这里显式补表与序列权限，并对所有「可登录的非超级用户角色」授权，避免
下次换角色名又踩一遍。SQLite（测试库）跳过。
"""

import sqlalchemy as sa

from alembic import op

revision = "108_grants_toolbox"
down_revision = "107_toolbox_item_uses"
branch_labels = None
depends_on = None

_GRANT = """
DO $$
DECLARE r record;
BEGIN
    FOR r IN
        SELECT rolname FROM pg_roles
        WHERE rolcanlogin AND NOT rolsuper AND rolname <> current_user
    LOOP
        EXECUTE format(
            'GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE toolbox_items, toolbox_item_uses TO %I',
            r.rolname
        );
        EXECUTE format(
            'GRANT USAGE, SELECT ON SEQUENCE toolbox_items_id_seq, toolbox_item_uses_id_seq TO %I',
            r.rolname
        );
    END LOOP;
END $$;
"""


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name != "postgresql":
        return
    op.execute(sa.text(_GRANT))


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name != "postgresql":
        return
    op.execute(
        sa.text(
            """
DO $$
DECLARE r record;
BEGIN
    FOR r IN
        SELECT rolname FROM pg_roles
        WHERE rolcanlogin AND NOT rolsuper AND rolname <> current_user
    LOOP
        EXECUTE format('REVOKE ALL ON TABLE toolbox_items, toolbox_item_uses FROM %I', r.rolname);
        EXECUTE format('REVOKE ALL ON SEQUENCE toolbox_items_id_seq, toolbox_item_uses_id_seq FROM %I', r.rolname);
    END LOOP;
END $$;
"""
        )
    )
