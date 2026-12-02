"""Add MVP project topic and number of places per role."""
from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("projects", sa.Column("topic", sa.String(length=255), nullable=True))
    op.add_column(
        "project_roles",
        sa.Column("places", sa.Integer(), server_default="1", nullable=False),
    )
    op.create_check_constraint("ck_project_roles_places", "project_roles", "places >= 1")


def downgrade() -> None:
    op.drop_constraint("ck_project_roles_places", "project_roles", type_="check")
    op.drop_column("project_roles", "places")
    op.drop_column("projects", "topic")
