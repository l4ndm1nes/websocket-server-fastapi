import asyncio
import logging
from typing import TYPE_CHECKING

import redis.asyncio as redis

if TYPE_CHECKING:
    from app.core.connection_manager import ConnectionManager


logger = logging.getLogger(__name__)

CHANNEL = "ws:broadcast"


class RedisBroadcaster:
    def __init__(self, redis_url: str, connection_manager: "ConnectionManager"):
        self._redis_url = redis_url
        self._manager = connection_manager
        self._redis: redis.Redis | None = None
        self._pubsub: redis.client.PubSub | None = None
        self._listener_task: asyncio.Task | None = None
    
    async def connect(self) -> None:
        self._redis = redis.from_url(self._redis_url)
        self._pubsub = self._redis.pubsub()
        await self._pubsub.subscribe(CHANNEL)
        self._listener_task = asyncio.create_task(self._listen())
        logger.info(f"Redis broadcaster connected to {self._redis_url}")
    
    async def disconnect(self) -> None:
        if self._listener_task:
            self._listener_task.cancel()
            try:
                await self._listener_task
            except asyncio.CancelledError:
                pass
        
        if self._pubsub:
            await self._pubsub.unsubscribe(CHANNEL)
            await self._pubsub.close()
        
        if self._redis:
            await self._redis.close()
        
        logger.info("Redis broadcaster disconnected")
    
    async def publish(self, message: str) -> None:
        if self._redis:
            await self._redis.publish(CHANNEL, message)
    
    async def _listen(self) -> None:
        try:
            async for message in self._pubsub.listen():
                if message["type"] == "message":
                    data = message["data"]
                    if isinstance(data, bytes):
                        data = data.decode("utf-8")
                    await self._manager.broadcast(data)
        except asyncio.CancelledError:
            raise
        except Exception as e:
            logger.error(f"Redis listener error: {e}")

