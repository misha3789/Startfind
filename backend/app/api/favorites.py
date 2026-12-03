"""Saved projects and specialist profiles for the current user."""
from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from ..access import current_user, get_roles, get_session
from ..errors import AccessError, NotFoundError, SystemAppError
from ..models import Favorite, Project, SpecialistProfile, User
from .projects import _is_visible, utc_now

router = APIRouter(prefix="/me/favorites", tags=["favorites"])


class FavoriteIn(BaseModel):
    target_type: Literal["project", "specialist"]
    target_id: int = Field(gt=0)


class FavoriteOut(BaseModel):
    id: int
    target_type: Literal["project", "specialist"]
    target_id: int
    title: str
    subtitle: str
    created_at: datetime


def _out(favorite: Favorite, project: Project | None = None,
         profile: SpecialistProfile | None = None, candidate: User | None = None) -> FavoriteOut:
    if favorite.target_type == "project" and project is not None:
        return FavoriteOut(
            id=favorite.id,
            target_type="project",
            target_id=project.id,
            title=project.title,
            subtitle=" · ".join(part for part in (project.topic, project.stage) if part) or "Стартап",
            created_at=favorite.created_at,
        )
    if profile is not None and candidate is not None:
        return FavoriteOut(
            id=favorite.id,
            target_type="specialist",
            target_id=profile.id,
            title=candidate.name,
            subtitle=profile.direction or "Специалист",
            created_at=favorite.created_at,
        )
    raise NotFoundError()


@router.get("", response_model=list[FavoriteOut])
def list_favorites(
    user: User = Depends(current_user),
    session: Session = Depends(get_session),
) -> list[FavoriteOut]:
    rows = session.execute(
        select(Favorite, Project, SpecialistProfile, User)
        .outerjoin(Project, Project.id == Favorite.project_id)
        .outerjoin(SpecialistProfile, SpecialistProfile.id == Favorite.specialist_profile_id)
        .outerjoin(User, User.id == SpecialistProfile.user_id)
        .where(Favorite.user_id == user.id)
        .order_by(Favorite.created_at.desc(), Favorite.id.desc())
    ).all()
    result = []
    for favorite, project, profile, candidate in rows:
        try:
            result.append(_out(favorite, project, profile, candidate))
        except NotFoundError:
            continue
    return result


@router.post("", response_model=FavoriteOut, status_code=201)
def add_favorite(
    body: FavoriteIn,
    user: User = Depends(current_user),
    session: Session = Depends(get_session),
    now: datetime = Depends(utc_now),
) -> FavoriteOut:
    roles = set(get_roles(session, user.id))
    project = None
    profile = None
    candidate = None
    values = {"user_id": user.id, "target_type": body.target_type}

    if body.target_type == "project":
        if "specialist" not in roles:
            raise AccessError("ACCESS_ROLE_REQUIRED")
        project = session.get(Project, body.target_id)
        if project is None or not _is_visible(project, now):
            raise NotFoundError()
        values["project_id"] = project.id
    else:
        if "founder" not in roles:
            raise AccessError("ACCESS_ROLE_REQUIRED")
        profile = session.get(SpecialistProfile, body.target_id)
        if profile is None or profile.user_id == user.id:
            raise NotFoundError()
        candidate = session.get(User, profile.user_id)
        if candidate is None:
            raise NotFoundError()
        values["specialist_profile_id"] = profile.id

    existing = session.scalar(
        select(Favorite).where(
            Favorite.user_id == user.id,
            Favorite.target_type == body.target_type,
            Favorite.project_id == values.get("project_id") if body.target_type == "project" else
            Favorite.specialist_profile_id == values.get("specialist_profile_id"),
        )
    )
    if existing is not None:
        return _out(existing, project, profile, candidate)

    favorite = Favorite(**values)
    session.add(favorite)
    try:
        session.commit()
        session.refresh(favorite)
    except IntegrityError:
        session.rollback()
        existing = session.scalar(
            select(Favorite).where(
                Favorite.user_id == user.id,
                Favorite.target_type == body.target_type,
                Favorite.project_id == values.get("project_id") if body.target_type == "project" else
                Favorite.specialist_profile_id == values.get("specialist_profile_id"),
            )
        )
        if existing is None:
            raise SystemAppError("SYS_TRANSACTION_FAILED") from None
        favorite = existing
    except SQLAlchemyError:
        session.rollback()
        raise SystemAppError("SYS_TRANSACTION_FAILED") from None
    return _out(favorite, project, profile, candidate)


@router.delete("/{target_type}/{target_id}", status_code=204)
def remove_favorite(
    target_type: Literal["project", "specialist"],
    target_id: int,
    user: User = Depends(current_user),
    session: Session = Depends(get_session),
):
    column = Favorite.project_id if target_type == "project" else Favorite.specialist_profile_id
    favorite = session.scalar(
        select(Favorite).where(
            Favorite.user_id == user.id,
            Favorite.target_type == target_type,
            column == target_id,
        )
    )
    if favorite is None:
        raise NotFoundError()
    try:
        session.delete(favorite)
        session.commit()
    except SQLAlchemyError:
        session.rollback()
        raise SystemAppError("SYS_TRANSACTION_FAILED") from None
    return None
