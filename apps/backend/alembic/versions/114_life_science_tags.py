"""给 PubChem 与 RCSB PDB 补一个共同标签。

两条都是生命科学的数据源，但标签各写各的（化合物/化学 vs 结构生物/蛋白），
详情页的「同类还有」只能退回数据类开头那几条（CFPS、国家统计局）。补上
「生物」让它们彼此认得出。
"""

import sqlalchemy as sa

from alembic import op

revision = "114_life_science_tags"
down_revision = "113_toolbox_batch4"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    bind.execute(
        sa.text("UPDATE toolbox_items SET tags = '化合物,化学,生物' WHERE slug = 'pubchem'")
    )
    bind.execute(
        sa.text("UPDATE toolbox_items SET tags = '结构生物,蛋白,生物' WHERE slug = 'rcsb-pdb'")
    )


def downgrade() -> None:
    bind = op.get_bind()
    bind.execute(sa.text("UPDATE toolbox_items SET tags = '化合物,化学' WHERE slug = 'pubchem'"))
    bind.execute(
        sa.text("UPDATE toolbox_items SET tags = '结构生物,蛋白' WHERE slug = 'rcsb-pdb'")
    )
