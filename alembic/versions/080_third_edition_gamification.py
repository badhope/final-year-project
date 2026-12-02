"""080 — third-edition collection move, GitHub star claims, cosmetic looks.

Data changes:
- Move the 14 pieces that landed in 1/07 after 2026-11-24 into 2/03
  ("第三版 · 日常观察"). The move is written for any tenant that has the
  target issue; it is a no-op on a fresh database without those rows.
- Add profile frames / titles and the GitHub Star claim table.
- Seed four cosmetic shop items. No new permissions are introduced.
"""

from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "080_third_edition_gamification"
down_revision = "079_author_claim_name"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("profile_frame", sa.String(length=32), nullable=False, server_default=""),
    )
    op.add_column(
        "users",
        sa.Column("custom_title", sa.String(length=40), nullable=False, server_default=""),
    )
    op.add_column(
        "users",
        sa.Column("owned_frames", sa.JSON(), nullable=False, server_default="[]"),
    )
    op.add_column(
        "users",
        sa.Column("owned_titles", sa.JSON(), nullable=False, server_default="[]"),
    )

    op.create_table(
        "github_star_claims",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("tenant_id", sa.Uuid(), nullable=False),
        sa.Column(
            "user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("github_username", sa.String(length=64), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False, server_default="pending"),
        sa.Column("reward_xp", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("checked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.UniqueConstraint("tenant_id", "user_id", name="uq_github_star_claim_user"),
        sa.UniqueConstraint(
            "tenant_id", "github_username", name="uq_github_star_claim_github"
        ),
    )
    op.create_index("ix_github_star_claims_tenant_status", "github_star_claims", ["tenant_id", "status"])

    op.execute("ALTER TABLE github_star_claims ENABLE ROW LEVEL SECURITY")
    op.execute(
        """
        CREATE POLICY tenant_isolation ON github_star_claims
        USING (tenant_id = current_setting('app.current_tenant_id', true)::uuid)
        WITH CHECK (tenant_id = current_setting('app.current_tenant_id', true)::uuid)
        """
    )

    op.execute(
        """
        DO $$
        DECLARE
          t uuid;
          target_issue integer;
        BEGIN
          FOR t IN SELECT id FROM tenants LOOP
            PERFORM set_config('app.current_tenant_id', t::text, true);

            SELECT i.id INTO target_issue
            FROM issues i
            JOIN volumes v ON v.id = i.volume_id AND v.tenant_id = i.tenant_id
            WHERE i.tenant_id = t AND v.number = '2' AND i.number = '03'
            LIMIT 1;

            IF target_issue IS NOT NULL THEN
              UPDATE resources
              SET issue_id = target_issue,
                  volume = '2',
                  issue = '03',
                  publish_at = COALESCE(publish_at, created_at)
              WHERE tenant_id = t
                AND volume = '1'
                AND (issue = '07' OR issue = '7');
            END IF;
          END LOOP;
        END $$;
        """
    )

    # 四件纯展示装扮：兑换后用积分，不给权限、不改变任何 require_role 结果。
    for name, description, price, stock, effect, order in [
        (
            "手稿边 · 头像框",
            "一圈像旧稿纸边缘的细线，安静，不抢头像。兑换后可反复切换。",
            30,
            None,
            "frame:manuscript",
            40,
        ),
        (
            "朱印 · 头像框",
            "像稿末那枚小印，暗红，克制。限 30 枚，兑完为止。",
            45,
            30,
            "frame:seal",
            45,
        ),
        (
            "称号 · 夜航员",
            "给总在深夜读稿的人。戴上后身份卡会显示这四个字，不影响权限。",
            60,
            None,
            "title:夜航员",
            50,
        ),
        (
            "称号 · 拾荒者",
            "给把别人不要的句子捡回来的人。戴上后身份卡会显示这四个字，不影响权限。",
            60,
            None,
            "title:拾荒者",
            55,
        ),
    ]:
        op.execute(
            f"""
            INSERT INTO coin_shop_items
              (tenant_id, name, description, price_coin, stock, is_active, sort_order, effect)
            SELECT t.id, '{name}', '{description}', {price}, {str(stock) if stock is not None else 'NULL'}, true, {order}, '{effect}'
            FROM tenants t
            WHERE NOT EXISTS (
              SELECT 1 FROM coin_shop_items s
              WHERE s.tenant_id = t.id AND s.name = '{name}'
            )
            """
        )


def downgrade() -> None:
    op.execute("DROP POLICY IF EXISTS tenant_isolation ON github_star_claims")
    op.drop_index("ix_github_star_claims_tenant_status", table_name="github_star_claims")
    op.drop_table("github_star_claims")
    op.drop_column("users", "owned_titles")
    op.drop_column("users", "owned_frames")
    op.drop_column("users", "custom_title")
    op.drop_column("users", "profile_frame")
