"""Create project team chat messages."""
from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "0006"
down_revision: str | None = "0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "project_messages",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "project_id",
            sa.Integer(),
            sa.ForeignKey("projects.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "sender_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint(
            "length(trim(body)) >= 1 AND length(body) <= 2000",
            name="ck_project_messages_body_length",
        ),
    )
    op.create_index(
        "ix_project_messages_project_id_id",
        "project_messages",
        ["project_id", "id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_project_messages_project_id_id", table_name="project_messages")
    op.drop_table("project_messages")
