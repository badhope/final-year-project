"""081 — reader response kinds and a single author reply per comment.

- ``comments.kind``: ``note`` (legacy/general) / ``question`` / ``supplement``
  / ``challenge``. Existing rows default to ``note``.
- ``comments.author_response`` + ``author_responded_by`` + ``author_responded_at``:
  the resource owner (or an admin) can answer one reader response once. No
  nested threads; the reply is shown under the original response.

Reversible: dropping the three response columns and ``kind`` loses replies,
which is the intended downgrade boundary.
"""

from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "081_comment_reader_response"
down_revision = "080_third_edition_gamification"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "comments",
        sa.Column("kind", sa.String(length=16), nullable=False, server_default="note"),
    )
    op.add_column("comments", sa.Column("author_response", sa.Text(), nullable=True))
    op.add_column(
        "comments",
        sa.Column(
            "author_responded_by",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
    )
    op.add_column(
        "comments",
        sa.Column("author_responded_at", sa.DateTime(timezone=True), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("comments", "author_responded_at")
    op.drop_column("comments", "author_responded_by")
    op.drop_column("comments", "author_response")
    op.drop_column("comments", "kind")
