"""101 — answer invitations for forum questions.

A question can invite specific users to answer. The row is only a lightweight
record of who invited whom; the invitee's answer is the acceptance signal.

Revision ID: 101_forum_answer_invites
Revises: 100_forum_questions
Create Date: 2026-12-08
"""

from __future__ import annotations

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision = "101_forum_answer_invites"
down_revision = "100_forum_questions"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "forum_answer_invites",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("tenant_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("topic_id", sa.Integer(), nullable=False),
        sa.Column("inviter_id", sa.Integer(), nullable=False),
        sa.Column("invitee_id", sa.Integer(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenants.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["topic_id"], ["forum_topics.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["inviter_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["invitee_id"], ["users.id"], ondelete="CASCADE"),
        sa.UniqueConstraint(
            "tenant_id",
            "topic_id",
            "invitee_id",
            name="uq_forum_invites_tenant_topic_invitee",
        ),
    )
    op.create_index(
        "ix_forum_answer_invites_topic_id",
        "forum_answer_invites",
        ["topic_id"],
        unique=False,
    )
    op.create_index(
        "ix_forum_answer_invites_inviter_id",
        "forum_answer_invites",
        ["inviter_id"],
        unique=False,
    )
    op.create_index(
        "ix_forum_answer_invites_invitee_id",
        "forum_answer_invites",
        ["invitee_id"],
        unique=False,
    )
    op.create_index(
        "ix_forum_invites_tenant_invitee_created",
        "forum_answer_invites",
        ["tenant_id", "invitee_id", "created_at"],
        unique=False,
    )

    bind = op.get_bind()
    if bind.dialect.name != "postgresql":
        return
    op.execute("ALTER TABLE forum_answer_invites ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE forum_answer_invites FORCE ROW LEVEL SECURITY")
    op.execute(
        """
        CREATE POLICY tenant_isolation ON forum_answer_invites
            USING (tenant_id::text = current_setting('app.current_tenant_id', true))
            WITH CHECK (tenant_id::text = current_setting('app.current_tenant_id', true))
        """
    )


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("DROP POLICY IF EXISTS tenant_isolation ON forum_answer_invites")
        op.execute("ALTER TABLE forum_answer_invites NO FORCE ROW LEVEL SECURITY")
        op.execute("ALTER TABLE forum_answer_invites DISABLE ROW LEVEL SECURITY")
    op.drop_index("ix_forum_invites_tenant_invitee_created", table_name="forum_answer_invites")
    op.drop_index("ix_forum_answer_invites_invitee_id", table_name="forum_answer_invites")
    op.drop_index("ix_forum_answer_invites_inviter_id", table_name="forum_answer_invites")
    op.drop_index("ix_forum_answer_invites_topic_id", table_name="forum_answer_invites")
    op.drop_table("forum_answer_invites")
