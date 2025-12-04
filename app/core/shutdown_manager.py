import asyncio
import logging
from datetime import datetime, timedelta
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.core.connection_manager import ConnectionManager


logger = logging.getLogger(__name__)


class ShutdownManager:
    def __init__(self, connection_manager: "ConnectionManager", timeout_minutes: int, check_interval: int):
        self._manager = connection_manager
        self._timeout = timedelta(minutes=timeout_minutes)
        self._check_interval = check_interval
        self._shutdown_requested = False
        self._started_at: datetime | None = None
    
    def request_shutdown(self) -> None:
        if self._shutdown_requested:
            return
        
        self._shutdown_requested = True
        self._started_at = datetime.now()
        logger.info(f"Shutdown requested. Active: {self._manager.connection_count}. Timeout: {self._timeout}")
    
    @property
    def is_shutting_down(self) -> bool:
        return self._shutdown_requested
    
    @property
    def is_accepting(self) -> bool:
        return not self._shutdown_requested
    
    def _get_remaining(self) -> timedelta:
        if not self._started_at:
            return self._timeout
        elapsed = datetime.now() - self._started_at
        return max(self._timeout - elapsed, timedelta(0))
    
    def _format_time(self, td: timedelta) -> str:
        total = int(td.total_seconds())
        m, s = divmod(total, 60)
        return f"{m}m {s}s"
    
    async def wait_for_shutdown(self) -> None:
        if not self._shutdown_requested:
            return
        
        while True:
            count = self._manager.connection_count
            remaining = self._get_remaining()
            
            if count == 0:
                elapsed = datetime.now() - self._started_at if self._started_at else timedelta(0)
                logger.info(f"All connections closed. Shutdown complete after {self._format_time(elapsed)}")
                break
            
            if remaining <= timedelta(0):
                logger.warning(f"Timeout reached. Forcing shutdown with {count} connection(s)")
                await self._manager.close_all(code=1001, reason="Shutdown timeout")
                break
            
            logger.info(f"Shutdown progress: {count} connection(s), {self._format_time(remaining)} remaining")
            await asyncio.sleep(self._check_interval)
    
    def get_status(self) -> dict:
        return {
            "shutdown_requested": self._shutdown_requested,
            "started_at": self._started_at.isoformat() if self._started_at else None,
            "remaining": self._format_time(self._get_remaining()) if self._started_at else None,
            "timeout_minutes": self._timeout.total_seconds() / 60,
        }