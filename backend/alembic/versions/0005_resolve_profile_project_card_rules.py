"""Align hours, portfolio and project-card constraints with the MVP contract."""
from collections.abc import Sequence
from urllib.parse import urlsplit

from alembic import op
import sqlalchemy as sa

revision: str = "0005"
down_revision: str | None = "0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _portfolio_is_valid(value: str) -> bool:
    if len(value) > 2048 or value != value.strip() or any(char.isspace() for char in value):
        return False
    try:
        parsed = urlsplit(value)
        _ = parsed.port
    except ValueError:
        return False
    return (
        parsed.scheme.lower() == "https"
        and bool(parsed.hostname)
        and parsed.username is None
        and parsed.password is None
    )


def _invalid_row_counts(connection) -> dict[str, int]:
    checks = {
        "specialist_profiles.hours_per_week outside 0..40": """
            SELECT count(*) FROM specialist_profiles
            WHERE hours_per_week < 0 OR hours_per_week > 40
        """,
        "project_roles.hours_per_week outside 1..40": """
            SELECT count(*) FROM project_roles
            WHERE hours_per_week < 1 OR hours_per_week > 40
        """,
        "project_roles.places outside 1..100": """
            SELECT count(*) FROM project_roles
            WHERE places < 1 OR places > 100
        """,
        "projects.description longer than 4000": """
            SELECT count(*) FROM projects
            WHERE description IS NOT NULL AND length(description) > 4000
        """,
        "project_roles.tasks longer than 2000": """
            SELECT count(*) FROM project_roles
            WHERE tasks IS NOT NULL AND length(tasks) > 2000
        """,
    }
    counts = {
        label: int(connection.execute(sa.text(query)).scalar_one())
        for label, query in checks.items()
    }
    portfolio_values = connection.execute(
        sa.text("SELECT portfolio FROM specialist_profiles WHERE portfolio IS NOT NULL")
    ).scalars()
    counts["specialist_profiles.portfolio is not an HTTPS URL up to 2048 characters"] = sum(
        1 for value in portfolio_values if not _portfolio_is_valid(value)
    )
    return counts


def upgrade() -> None:
    connection = op.get_bind()
    invalid = {label: count for label, count in _invalid_row_counts(connection).items() if count}
    if invalid:
        details = "; ".join(f"{label}: {count}" for label, count in invalid.items())
        raise RuntimeError(
            "Migration 0005 stopped without changing data because existing rows violate "
            f"the approved MVP limits ({details}). Review and correct these rows explicitly, then retry."
        )

    op.drop_constraint(
        "ck_specialist_profiles_hours_per_week",
        "specialist_profiles",
        type_="check",
    )
    op.create_check_constraint(
        "ck_specialist_profiles_hours_per_week",
        "specialist_profiles",
        "hours_per_week >= 0 AND hours_per_week <= 40",
    )

    op.drop_constraint(
        "ck_project_roles_hours_per_week",
        "project_roles",
        type_="check",
    )
    op.create_check_constraint(
        "ck_project_roles_hours_per_week",
        "project_roles",
        "hours_per_week >= 1 AND hours_per_week <= 40",
    )
    op.alter_column(
        "project_roles",
        "hours_per_week",
        existing_type=sa.Integer(),
        existing_nullable=False,
        server_default="1",
    )

    op.create_check_constraint(
        "ck_specialist_profiles_portfolio_https",
        "specialist_profiles",
        "portfolio IS NULL OR (length(portfolio) <= 2048 "
         "AND length(trim(portfolio)) > 0 "
         "AND lower(substr(portfolio, 1, 8)) = 'https://')",
    )
    op.create_check_constraint(
        "ck_project_roles_places_max",
        "project_roles",
        "places <= 100",
    )
    op.create_check_constraint(
        "ck_projects_description_length",
        "projects",
        "description IS NULL OR length(description) <= 4000",
    )
    op.create_check_constraint(
        "ck_project_roles_tasks_length",
        "project_roles",
        "tasks IS NULL OR length(tasks) <= 2000",
    )


def downgrade() -> None:
    op.drop_constraint(
        "ck_specialist_profiles_portfolio_https",
        "specialist_profiles",
        type_="check",
    )
    op.drop_constraint("ck_project_roles_tasks_length", "project_roles", type_="check")
    op.drop_constraint("ck_projects_description_length", "projects", type_="check")
    op.drop_constraint("ck_project_roles_places_max", "project_roles", type_="check")

    op.alter_column(
        "project_roles",
        "hours_per_week",
        existing_type=sa.Integer(),
        existing_nullable=False,
        server_default="0",
    )
    op.drop_constraint(
        "ck_project_roles_hours_per_week",
        "project_roles",
        type_="check",
    )
    op.create_check_constraint(
        "ck_project_roles_hours_per_week",
        "project_roles",
        "hours_per_week >= 0",
    )

    op.drop_constraint(
        "ck_specialist_profiles_hours_per_week",
        "specialist_profiles",
        type_="check",
    )
    op.create_check_constraint(
        "ck_specialist_profiles_hours_per_week",
        "specialist_profiles",
        "hours_per_week >= 0",
    )
