import asyncio
import logging
from datetime import datetime
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.core.connection_manager import ConnectionManager


logger = logging.getLogger(__name__)


class NotificationService:
    def __init__(self, connection_manager: "ConnectionManager", interval: int):
        self._manager = connection_manager
        self._interval = interval
        self._task: asyncio.Task | None = None
    
    async def _notification_loop(self) -> None:
        logger.info(f"Notification service started (interval: {self._interval}s)")
        
        try:
            while True:
                await asyncio.sleep(self._interval)
                
                if self._manager.has_connections:
                    timestamp = datetime.now().isoformat()
                    await self._manager.broadcast(f"[Server] {timestamp}")
        
        except asyncio.CancelledError:
            logger.info("Notification service stopped")
            raise
    
    def start(self) -> None:
        if self._task is None:
            self._task = asyncio.create_task(self._notification_loop())
    
    async def stop(self) -> None:
        if self._task and not self._task.done():
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            self._task = None

