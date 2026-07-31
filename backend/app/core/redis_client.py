import json
import logging
from typing import Dict, List, Set, Any
from fastapi import WebSocket
import redis.asyncio as aioredis
from app.config import settings

logger = logging.getLogger("task_app.redis")

class ConnectionManager:
    def __init__(self):
        # Map user_id (str) to set of active WebSocket connections
        self.active_connections: Dict[str, Set[WebSocket]] = {}

    async def connect(self, user_id: str, websocket: WebSocket):
        await websocket.accept()
        if user_id not in self.active_connections:
            self.active_connections[user_id] = set()
        self.active_connections[user_id].add(websocket)
        logger.info(f"WebSocket connected for user {user_id}")

    def disconnect(self, user_id: str, websocket: WebSocket):
        if user_id in self.active_connections:
            self.active_connections[user_id].discard(websocket)
            if not self.active_connections[user_id]:
                del self.active_connections[user_id]
        logger.info(f"WebSocket disconnected for user {user_id}")

    async def send_personal_message(self, message: dict, websocket: WebSocket):
        await websocket.send_json(message)

    async def broadcast_to_user(self, user_id: str, message: dict):
        if user_id in self.active_connections:
            for connection in list(self.active_connections[user_id]):
                try:
                    await connection.send_json(message)
                except Exception as e:
                    logger.warning(f"Error sending message to websocket: {e}")

connection_manager = ConnectionManager()

class RedisPubSubManager:
    def __init__(self):
        self.redis_client = None
        self.is_connected = False

    async def init_redis(self):
        try:
            self.redis_client = aioredis.from_url(
                settings.REDIS_URL,
                encoding="utf-8",
                decode_responses=True,
                socket_timeout=2.0
            )
            await self.redis_client.ping()
            self.is_connected = True
            logger.info("Connected to Redis successfully.")
        except Exception as e:
            self.is_connected = False
            self.redis_client = None
            logger.warning(f"Redis connection unavailable ({e}). Falling back to in-memory WebSocket delivery.")

    async def publish_notification(self, user_id: str, notification_data: dict):
        channel = f"notifications:{user_id}"
        message_str = json.dumps(notification_data, default=str)
        if self.is_connected and self.redis_client:
            try:
                await self.redis_client.publish(channel, message_str)
            except Exception as e:
                logger.error(f"Failed to publish to Redis: {e}")
                await connection_manager.broadcast_to_user(user_id, notification_data)
        else:
            # Fallback to direct WebSocket broadcast
            await connection_manager.broadcast_to_user(user_id, notification_data)

redis_pubsub = RedisPubSubManager()
