"""Create persistent user favorites."""
from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "0008"
down_revision: str | None = "0007"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "favorites",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("target_type", sa.String(length=32), nullable=False),
        sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=True),
        sa.Column(
            "specialist_profile_id",
            sa.Integer(),
            sa.ForeignKey("specialist_profiles.id", ondelete="CASCADE"),
            nullable=True,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint(
            "(target_type = 'project' AND project_id IS NOT NULL AND specialist_profile_id IS NULL) "
            "OR (target_type = 'specialist' AND specialist_profile_id IS NOT NULL AND project_id IS NULL)",
            name="ck_favorites_target",
        ),
        sa.CheckConstraint("target_type IN ('project', 'specialist')", name="ck_favorites_target_type"),
        sa.UniqueConstraint("user_id", "project_id", name="uq_favorites_user_project"),
        sa.UniqueConstraint("user_id", "specialist_profile_id", name="uq_favorites_user_specialist"),
    )
    op.create_index("ix_favorites_user_created", "favorites", ["user_id", "created_at"])


def downgrade() -> None:
    op.drop_index("ix_favorites_user_created", table_name="favorites")
    op.drop_table("favorites")
