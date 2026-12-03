"""Create shared project task board."""
from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "0010"
down_revision: str | None = "0009"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "project_tasks",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
        sa.Column(
            "assigned_member_id",
            sa.Integer(),
            sa.ForeignKey("team_members.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("created_by", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.String(length=160), nullable=False),
        sa.Column("description", sa.String(length=1500), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="todo"),
        sa.Column("due_date", sa.Date(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("status IN ('todo', 'in_progress', 'done')", name="ck_project_tasks_status"),
        sa.CheckConstraint("length(trim(title)) BETWEEN 1 AND 160", name="ck_project_tasks_title"),
        sa.CheckConstraint("description IS NULL OR length(description) <= 1500", name="ck_project_tasks_description"),
    )
    op.create_index(
        "ix_project_tasks_project_status_due",
        "project_tasks",
        ["project_id", "status", "due_date"],
    )


def downgrade() -> None:
    op.drop_index("ix_project_tasks_project_status_due", table_name="project_tasks")
    op.drop_table("project_tasks")
