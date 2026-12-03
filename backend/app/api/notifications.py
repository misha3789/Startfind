"""In-app activity notifications with per-user read state."""
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import func, select, update
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from ..access import current_user, get_session
from ..errors import NotFoundError, SystemAppError
from ..models import Notification, Project, User
from .projects import utc_now

router = APIRouter(prefix="/me/notifications", tags=["notifications"])


class NotificationOut(BaseModel):
    id: int
    type: str
    message: str
    project_id: int | None
    application_id: int | None
    project_title: str | None
    created_at: datetime
    read_at: datetime | None


class NotificationPageOut(BaseModel):
    items: list[NotificationOut]
    unread_count: int
    has_more: bool


def _notification_out(
    notification: Notification,
    project_title: str | None,
) -> NotificationOut:
    return NotificationOut(
        id=notification.id,
        type=notification.type,
        message=notification.message,
        project_id=notification.project_id,
        application_id=notification.application_id,
        project_title=project_title,
        created_at=notification.created_at,
        read_at=notification.read_at,
    )


@router.get("", response_model=NotificationPageOut)
def get_notifications(
    before_id: Annotated[int | None, Query(ge=1)] = None,
    limit: Annotated[int, Query(ge=1, le=50)] = 20,
    user: User = Depends(current_user),
    session: Session = Depends(get_session),
) -> NotificationPageOut:
    unread_count = session.scalar(
        select(func.count(Notification.id)).where(
            Notification.user_id == user.id,
            Notification.read_at.is_(None),
        )
    ) or 0
    statement = (
        select(Notification, Project.title)
        .outerjoin(Project, Project.id == Notification.project_id)
        .where(Notification.user_id == user.id)
    )
    if before_id is not None:
        statement = statement.where(Notification.id < before_id)
    rows = session.execute(
        statement.order_by(Notification.id.desc()).limit(limit)
    ).all()
    return NotificationPageOut(
        items=[_notification_out(item, title) for item, title in rows],
        unread_count=int(unread_count),
        has_more=len(rows) == limit,
    )


@router.patch("/{notification_id}/read", response_model=NotificationOut)
def mark_notification_read(
    notification_id: int,
    user: User = Depends(current_user),
    session: Session = Depends(get_session),
    now: datetime = Depends(utc_now),
) -> NotificationOut:
    notification = session.scalar(
        select(Notification).where(
            Notification.id == notification_id,
            Notification.user_id == user.id,
        )
    )
    if notification is None:
        raise NotFoundError()
    if notification.read_at is None:
        notification.read_at = now
        try:
            session.commit()
        except SQLAlchemyError:
            session.rollback()
            raise SystemAppError("SYS_TRANSACTION_FAILED") from None
    project = session.get(Project, notification.project_id) if notification.project_id else None
    return _notification_out(notification, project.title if project else None)


@router.post("/read-all")
def mark_all_notifications_read(
    user: User = Depends(current_user),
    session: Session = Depends(get_session),
    now: datetime = Depends(utc_now),
) -> dict[str, int]:
    try:
        result = session.execute(
            update(Notification)
            .where(
                Notification.user_id == user.id,
                Notification.read_at.is_(None),
            )
            .values(read_at=now)
        )
        updated = result.rowcount or 0
        session.commit()
    except SQLAlchemyError:
        session.rollback()
        raise SystemAppError("SYS_TRANSACTION_FAILED") from None
    return {"updated": int(updated)}
