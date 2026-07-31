import uuid
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.notification import Notification
from app.core.redis_client import redis_pubsub

async def create_notification(
    db: AsyncSession,
    user_id: uuid.UUID,
    type: str,
    content: str,
    link: Optional[str] = None
) -> Notification:
    notification = Notification(
        user_id=user_id,
        type=type,
        content=content,
        link=link,
        is_read=False
    )
    db.add(notification)
    await db.flush()

    # Trigger Realtime Broadcast via Redis PubSub / WebSocket
    data = {
        "id": str(notification.id),
        "user_id": str(user_id),
        "type": type,
        "content": content,
        "is_read": False,
        "link": link,
        "created_at": notification.created_at.isoformat() if notification.created_at else None
    }
    await redis_pubsub.publish_notification(str(user_id), data)

    return notification
