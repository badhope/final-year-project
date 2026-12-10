"""Move the official Android client out of the writing-tools category.

It is the site's own client, not an external writing tool. Keeping it under
``tool`` made the badge read "写作与工具" and inflated that category's count.

Revision ID: 119_toolbox_client_category
Revises: 118_toolbox_android
"""

import sqlalchemy as sa

from alembic import op

revision = "119_toolbox_client_category"
down_revision = "118_toolbox_android"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.get_bind().execute(
        sa.text(
            """
            UPDATE toolbox_items
            SET category = 'client'
            WHERE slug = 'rubbish-android'
            """
        )
    )


def downgrade() -> None:
    op.get_bind().execute(
        sa.text(
            """
            UPDATE toolbox_items
            SET category = 'tool'
            WHERE slug = 'rubbish-android'
            """
        )
    )
