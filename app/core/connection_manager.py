import asyncio
import logging
from typing import Set

from fastapi import WebSocket


logger = logging.getLogger(__name__)


class ConnectionManager:
    def __init__(self):
        self._connections: Set[WebSocket] = set()
        self._lock = asyncio.Lock()
    
    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        async with self._lock:
            self._connections.add(websocket)
        logger.info(f"Client connected. Active: {self.connection_count}")
    
    async def disconnect(self, websocket: WebSocket) -> None:
        async with self._lock:
            self._connections.discard(websocket)
        logger.info(f"Client disconnected. Active: {self.connection_count}")
    
    async def broadcast(self, message: str) -> int:
        async with self._lock:
            connections = list(self._connections)
        
        if not connections:
            return 0
        
        successful = 0
        failed = []
        
        for conn in connections:
            try:
                await conn.send_text(message)
                successful += 1
            except Exception:
                failed.append(conn)
        
        for conn in failed:
            await self.disconnect(conn)
        
        return successful
    
    async def send_personal(self, websocket: WebSocket, message: str) -> bool:
        try:
            await websocket.send_text(message)
            return True
        except Exception:
            return False
    
    async def close_all(self, code: int = 1001, reason: str = "Server shutting down") -> None:
        async with self._lock:
            connections = list(self._connections)
        
        for conn in connections:
            try:
                await conn.close(code=code, reason=reason)
            except Exception:
                pass
        
        async with self._lock:
            self._connections.clear()
    
    @property
    def connection_count(self) -> int:
        return len(self._connections)
    
    @property
    def has_connections(self) -> bool:
        return len(self._connections) > 0

