"""Add multiple public portfolio items to specialist profiles."""
from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "0009"
down_revision: str | None = "0008"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "portfolio_items",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "specialist_profile_id",
            sa.Integer(),
            sa.ForeignKey("specialist_profiles.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("title", sa.String(length=120), nullable=False),
        sa.Column("description", sa.String(length=1000), nullable=True),
        sa.Column("url", sa.String(length=2048), nullable=False),
        sa.Column("category", sa.String(length=80), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("length(trim(title)) BETWEEN 1 AND 120", name="ck_portfolio_items_title"),
        sa.CheckConstraint(
            "lower(substr(url, 1, 8)) = 'https://' AND length(url) <= 2048",
            name="ck_portfolio_items_https_url",
        ),
        sa.CheckConstraint("description IS NULL OR length(description) <= 1000", name="ck_portfolio_items_description"),
    )
    op.create_index(
        "ix_portfolio_items_profile_created",
        "portfolio_items",
        ["specialist_profile_id", "created_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_portfolio_items_profile_created", table_name="portfolio_items")
    op.drop_table("portfolio_items")
