"""Add in-app notification read state and project/application context."""
from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "0007"
down_revision: str | None = "0006"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "notifications",
        sa.Column("read_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "notifications",
        sa.Column("project_id", sa.Integer(), nullable=True),
    )
    op.add_column(
        "notifications",
        sa.Column("application_id", sa.Integer(), nullable=True),
    )
    op.create_foreign_key(
        "fk_notifications_project_id_projects",
        "notifications",
        "projects",
        ["project_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_foreign_key(
        "fk_notifications_application_id_applications",
        "notifications",
        "applications",
        ["application_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index(
        "ix_notifications_user_read_created",
        "notifications",
        ["user_id", "read_at", "created_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_notifications_user_read_created", table_name="notifications")
    op.drop_constraint(
        "fk_notifications_application_id_applications",
        "notifications",
        type_="foreignkey",
    )
    op.drop_constraint(
        "fk_notifications_project_id_projects",
        "notifications",
        type_="foreignkey",
    )
    op.drop_column("notifications", "application_id")
    op.drop_column("notifications", "project_id")
    op.drop_column("notifications", "read_at")
