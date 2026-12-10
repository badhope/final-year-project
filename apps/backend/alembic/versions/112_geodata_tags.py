"""给地球系统科学数据中心补一个「气象」标签。

它的目录里本来就有气象再分析数据，但因为标签只写了地理、生态，推荐永远
挂不到中国气象数据网上。标签是给人看得懂的线索，不是分类主键。
"""

import sqlalchemy as sa

from alembic import op

revision = "112_geodata_tags"
down_revision = "111_toolbox_batch3"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.get_bind().execute(
        sa.text("UPDATE toolbox_items SET tags = '地理,生态,气象' WHERE slug = 'geodata'")
    )


def downgrade() -> None:
    op.get_bind().execute(
        sa.text("UPDATE toolbox_items SET tags = '地理,生态' WHERE slug = 'geodata'")
    )
