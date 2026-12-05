"""swaps and fund_payouts: buys through our Jupiter swap, and people's-fund payouts

Revision ID: 0007
Revises: 0006
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0007"
down_revision: str | None = "0006"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "swaps",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("signature", sa.String(length=128), nullable=False),
        sa.Column("wallet", sa.String(length=64), nullable=False),
        sa.Column("mint", sa.String(length=64), nullable=False),
        sa.Column("amount", sa.Float(), nullable=False),
        sa.Column("fee_mint", sa.String(length=64), nullable=False),
        sa.Column("fee_amount", sa.Float(), nullable=False),
        sa.Column("fee_usd", sa.Float(), nullable=True),
        sa.Column("at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("signature"),
    )
    op.create_index("ix_swaps_wallet", "swaps", ["wallet"])
    op.create_index("ix_swaps_mint", "swaps", ["mint"])
    op.create_index("ix_swaps_at", "swaps", ["at"])
    op.create_table(
        "fund_payouts",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("round", sa.String(length=32), nullable=False),
        sa.Column("wallet", sa.String(length=64), nullable=False),
        sa.Column("value_usd", sa.Float(), nullable=False),
        sa.Column("tokens", sa.JSON(), nullable=False),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_fund_payouts_round", "fund_payouts", ["round"])
    op.create_index("ix_fund_payouts_wallet", "fund_payouts", ["wallet"])


def downgrade() -> None:
    op.drop_table("fund_payouts")
    op.drop_table("swaps")
