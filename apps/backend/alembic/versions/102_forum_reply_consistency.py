"""Repair reply counts, orphan comments and withdrawn accepted answers in existing topics."""

import sqlalchemy as sa

from alembic import op

revision = "102_forum_reply_consistency"
down_revision = "101_forum_answer_invites"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    postgres = bind.dialect.name == "postgresql"
    if postgres:
        # Keep writes from the draining slot outside the backfill snapshot.
        bind.execute(sa.text("LOCK TABLE forum_topics, forum_replies IN SHARE ROW EXCLUSIVE MODE"))
    for tenant_id in bind.execute(sa.text("SELECT id FROM tenants")).scalars().all():
        args = {"tid": tenant_id}
        if postgres:
            bind.execute(
                sa.text("SELECT set_config('app.current_tenant_id', :tid, true)"),
                {"tid": str(tenant_id)},
            )
        # Forum threads have two levels. Promote a comment whose root was removed.
        bind.execute(
            sa.text("""
            UPDATE forum_replies AS r SET parent_id = NULL
            WHERE r.tenant_id = :tid AND r.deleted_at IS NULL AND r.parent_id IS NOT NULL
              AND NOT EXISTS (SELECT 1 FROM forum_replies p WHERE p.id = r.parent_id
                              AND p.topic_id = r.topic_id AND p.tenant_id = r.tenant_id
                              AND p.deleted_at IS NULL)
        """),
            args,
        )
        bind.execute(
            sa.text("""
            WITH counts AS (
              SELECT t.id, count(r.id) AS replies,
                     count(CASE WHEN r.id IS NOT NULL AND r.parent_id IS NULL THEN 1 END) AS answers,
                     max(CASE WHEN r.id = t.accepted_reply_id AND r.parent_id IS NULL
                              THEN r.id END) AS accepted
              FROM forum_topics t LEFT JOIN forum_replies r
                ON r.tenant_id = t.tenant_id AND r.topic_id = t.id AND r.deleted_at IS NULL
              WHERE t.tenant_id = :tid GROUP BY t.id
            )
            UPDATE forum_topics AS t
               SET reply_count = c.replies, answer_count = c.answers, accepted_reply_id = c.accepted
              FROM counts c WHERE t.id = c.id AND t.tenant_id = :tid
                AND (t.reply_count <> c.replies OR t.answer_count <> c.answers
                     OR (t.accepted_reply_id IS NOT NULL AND c.accepted IS NULL))
        """),
            args,
        )


def downgrade() -> None:
    # Restoring incorrect counts or associations would discard subsequent user activity.
    pass
