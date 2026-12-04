"""posts: public social posts about projects and launchpad feeds

Revision ID: 0003
Revises: 0002
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TS = sa.DateTime(timezone=True)


def upgrade() -> None:
    op.create_table(
        "posts",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("source", sa.String(length=16), nullable=False),
        sa.Column("external_id", sa.String(length=64), nullable=False),
        sa.Column("project_id", sa.Integer(), nullable=True),
        sa.Column("matched_by", sa.String(length=128), nullable=False),
        sa.Column("url", sa.String(length=512), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("posted_at", TS, nullable=False),
        sa.Column("author_handle", sa.String(length=64), nullable=False),
        sa.Column("author_name", sa.String(length=256), nullable=True),
        sa.Column("author_followers", sa.Integer(), nullable=True),
        sa.Column("author_created_at", TS, nullable=True),
        sa.Column("author_verified", sa.Boolean(), nullable=True),
        sa.Column("author_automated", sa.Boolean(), nullable=True),
        sa.Column("likes", sa.Integer(), nullable=True),
        sa.Column("reposts", sa.Integer(), nullable=True),
        sa.Column("replies", sa.Integer(), nullable=True),
        sa.Column("quotes", sa.Integer(), nullable=True),
        sa.Column("views", sa.Integer(), nullable=True),
        sa.Column("sentiment", sa.String(length=16), nullable=True),
        sa.Column("sentiment_model", sa.String(length=64), nullable=True),
        sa.Column("fetched_at", TS, nullable=False),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("source", "external_id"),
    )
    op.create_index("ix_posts_project_id", "posts", ["project_id"])
    op.create_index("ix_posts_posted_at", "posts", ["posted_at"])


def downgrade() -> None:
    op.drop_index("ix_posts_posted_at", table_name="posts")
    op.drop_index("ix_posts_project_id", table_name="posts")
    op.drop_table("posts")
