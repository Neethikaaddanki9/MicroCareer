"""In-app notification service for students, employers, and admins."""

from __future__ import annotations

from typing import Dict, List

from sqlalchemy import func, select, update

from database.connection import db_session
from database.models import Notification


def create_notification(
    user_id: int,
    title: str,
    message: str,
    notification_type: str = "info",
    link_page: str = "",
) -> int:
    """Create and persist a new notification for a user."""
    with db_session() as session:
        notif = Notification(
            user_id=user_id,
            title=title.strip(),
            message=message.strip(),
            notification_type=notification_type,
            link_page=link_page,
            is_read=False,
        )
        session.add(notif)
        session.flush()
        return notif.id


def get_unread_count(user_id: int) -> int:
    """Return the count of unread notifications for a user."""
    if not user_id:
        return 0
    with db_session() as session:
        count = session.scalar(
            select(func.count(Notification.id)).where(
                Notification.user_id == user_id,
                Notification.is_read.is_(False),
            )
        )
        return int(count or 0)


def get_user_notifications(user_id: int, limit: int = 25) -> List[Dict]:
    """Fetch recent notifications for a user ordered newest-first."""
    with db_session() as session:
        rows = session.scalars(
            select(Notification)
            .where(Notification.user_id == user_id)
            .order_by(Notification.created_at.desc())
            .limit(limit)
        ).all()
        return [
            {
                "id": n.id,
                "title": n.title,
                "message": n.message,
                "type": n.notification_type,
                "link_page": n.link_page,
                "is_read": n.is_read,
                "created_at": n.created_at,
            }
            for n in rows
        ]


def mark_notification_read(notification_id: int, user_id: int) -> None:
    """Mark a single notification as read if owned by user_id."""
    with db_session() as session:
        session.execute(
            update(Notification)
            .where(Notification.id == notification_id, Notification.user_id == user_id)
            .values(is_read=True)
        )


def mark_all_read(user_id: int) -> None:
    """Mark all notifications for a user as read."""
    with db_session() as session:
        session.execute(
            update(Notification)
            .where(Notification.user_id == user_id, Notification.is_read.is_(False))
            .values(is_read=True)
        )
