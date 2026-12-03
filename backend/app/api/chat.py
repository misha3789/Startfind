"""Private project team chat for founders and active team members."""
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, StringConstraints
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from ..access import current_user, get_session
from ..errors import NotFoundError, SystemAppError
from ..models import Notification, Project, ProjectMessage, SpecialistProfile, TeamMember, User

router = APIRouter(tags=["project-chat"])
MessageBody = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]


class MessageCreate(BaseModel):
    body: MessageBody


class MessageOut(BaseModel):
    id: int
    sender_name: str
    body: str
    created_at: datetime
    is_mine: bool


def _project_for_member(session: Session, project_id: int, user: User) -> Project:
    project = session.get(Project, project_id)
    if project is None:
        raise NotFoundError()

    if project.owner_id == user.id:
        return project

    membership_id = session.scalar(
        select(TeamMember.id)
        .join(SpecialistProfile, SpecialistProfile.id == TeamMember.specialist_profile_id)
        .where(
            TeamMember.project_id == project_id,
            TeamMember.status == "active",
            SpecialistProfile.user_id == user.id,
        )
        .limit(1)
    )
    if membership_id is None:
        # Keep project existence private from applicants and other users.
        raise NotFoundError()
    return project


def _message_out(message: ProjectMessage, sender_name: str, user_id: int) -> MessageOut:
    return MessageOut(
        id=message.id,
        sender_name=sender_name,
        body=message.body,
        created_at=message.created_at,
        is_mine=message.sender_id == user_id,
    )


@router.get("/projects/{project_id}/messages", response_model=list[MessageOut])
def get_project_messages(
    project_id: int,
    before_id: Annotated[int | None, Query(ge=1)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    user: User = Depends(current_user),
    session: Session = Depends(get_session),
) -> list[MessageOut]:
    """Return the newest messages in chronological order; older pages use before_id."""
    _project_for_member(session, project_id, user)
    statement = (
        select(ProjectMessage, User.name)
        .join(User, User.id == ProjectMessage.sender_id)
        .where(ProjectMessage.project_id == project_id)
    )
    if before_id is not None:
        statement = statement.where(ProjectMessage.id < before_id)

    rows = session.execute(
        statement.order_by(ProjectMessage.id.desc()).limit(limit)
    ).all()
    return [
        _message_out(message, sender_name, user.id)
        for message, sender_name in reversed(rows)
    ]


@router.post("/projects/{project_id}/messages", response_model=MessageOut, status_code=201)
def send_project_message(
    project_id: int,
    body: MessageCreate,
    user: User = Depends(current_user),
    session: Session = Depends(get_session),
) -> MessageOut:
    """Only the project owner and current team members can send messages."""
    project = _project_for_member(session, project_id, user)
    message = ProjectMessage(
        project_id=project_id,
        sender_id=user.id,
        body=body.body,
    )
    session.add(message)
    recipient_ids = set(
        session.scalars(
            select(SpecialistProfile.user_id)
            .join(TeamMember, TeamMember.specialist_profile_id == SpecialistProfile.id)
            .where(
                TeamMember.project_id == project_id,
                TeamMember.status == "active",
            )
        )
    )
    recipient_ids.add(project.owner_id)
    recipient_ids.discard(user.id)
    preview = body.body.strip()
    if len(preview) > 120:
        preview = f"{preview[:117]}…"
    session.add_all(
        Notification(
            user_id=recipient_id,
            project_id=project_id,
            type="project_message",
            message=f"{user.name} написал в чате проекта «{project.title}»: {preview}",
        )
        for recipient_id in recipient_ids
    )
    try:
        session.commit()
        session.refresh(message)
    except SQLAlchemyError:
        session.rollback()
        raise SystemAppError("SYS_TRANSACTION_FAILED") from None
    return _message_out(message, user.name, user.id)
