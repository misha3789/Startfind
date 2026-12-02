"""Database constraints added for the MVP project workflow."""
import pytest
from sqlalchemy.exc import IntegrityError

from app.models import Project, ProjectRole, User


def test_project_role_places_must_be_positive(session):
    owner = User(telegram_id=7001, name="Founder")
    session.add(owner)
    session.flush()
    project = Project(owner_id=owner.id, title="StartFind")
    session.add(project)
    session.flush()
    session.add(ProjectRole(project_id=project.id, title="Backend", places=0))

    with pytest.raises(IntegrityError):
        session.commit()
    session.rollback()
