"""Database constraints for MVP profile and project-card limits."""
import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.models import Project, ProjectRole, SpecialistProfile, User


def _owner_project(session):
    existing_users = session.scalar(select(func.count()).select_from(User)) or 0
    owner = User(telegram_id=7001 + existing_users, name="Founder")
    session.add(owner)
    session.flush()
    project = Project(owner_id=owner.id, title="StartFind")
    session.add(project)
    session.commit()
    return owner, project


def test_specialist_profile_hours_must_not_exceed_forty(session):
    owner, _ = _owner_project(session)
    session.add(SpecialistProfile(user_id=owner.id, hours_per_week=41))

    with pytest.raises(IntegrityError):
        session.commit()
    session.rollback()


def test_project_role_hours_must_be_between_one_and_forty(session):
    _, project = _owner_project(session)
    session.add(ProjectRole(project_id=project.id, title="Backend", hours_per_week=0))

    with pytest.raises(IntegrityError):
        session.commit()
    session.rollback()

    session.add(ProjectRole(project_id=project.id, title="Backend", hours_per_week=41))
    with pytest.raises(IntegrityError):
        session.commit()
    session.rollback()


def test_project_role_places_must_be_between_one_and_one_hundred(session):
    _, project = _owner_project(session)
    session.add(ProjectRole(project_id=project.id, title="Backend", places=0))

    with pytest.raises(IntegrityError):
        session.commit()
    session.rollback()

    session.add(ProjectRole(project_id=project.id, title="Backend", places=101))
    with pytest.raises(IntegrityError):
        session.commit()
    session.rollback()


def test_project_card_text_lengths_are_enforced_by_database(session):
    _, project = _owner_project(session)
    project.description = "x" * 4001

    with pytest.raises(IntegrityError):
        session.commit()
    session.rollback()

    _, project = _owner_project(session)
    session.add(
        ProjectRole(
            project_id=project.id,
            title="Backend",
            tasks="x" * 2001,
            hours_per_week=10,
        )
    )
    with pytest.raises(IntegrityError):
        session.commit()
    session.rollback()



def test_specialist_portfolio_must_be_optional_https_url_up_to_2048_chars(session):
    owner, _ = _owner_project(session)
    session.add(SpecialistProfile(user_id=owner.id, portfolio="http://example.com"))
    with pytest.raises(IntegrityError):
        session.commit()
    session.rollback()

    owner, _ = _owner_project(session)
    session.add(SpecialistProfile(user_id=owner.id, portfolio="https://example.com/" + "x" * 2048))
    with pytest.raises(IntegrityError):
        session.commit()
    session.rollback()

    owner, _ = _owner_project(session)
    session.add(
        SpecialistProfile(
            user_id=owner.id,
            portfolio="https://example.com/" + "x" * (2048 - len("https://example.com/")),
        )
    )
    session.commit()

    owner, _ = _owner_project(session)
    session.add(SpecialistProfile(user_id=owner.id, portfolio=None))
    session.commit()
