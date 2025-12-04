import pytest
from unittest.mock import AsyncMock, MagicMock

from app.core.connection_manager import ConnectionManager


@pytest.fixture
def manager():
    return ConnectionManager()


@pytest.fixture
def mock_websocket():
    ws = AsyncMock()
    ws.accept = AsyncMock()
    ws.send_text = AsyncMock()
    ws.close = AsyncMock()
    return ws


@pytest.mark.asyncio
async def test_connect(manager, mock_websocket):
    await manager.connect(mock_websocket)
    
    assert manager.connection_count == 1
    assert manager.has_connections is True
    mock_websocket.accept.assert_called_once()


@pytest.mark.asyncio
async def test_disconnect(manager, mock_websocket):
    await manager.connect(mock_websocket)
    await manager.disconnect(mock_websocket)
    
    assert manager.connection_count == 0
    assert manager.has_connections is False


@pytest.mark.asyncio
async def test_broadcast(manager, mock_websocket):
    await manager.connect(mock_websocket)
    
    count = await manager.broadcast("test message")
    
    assert count == 1
    mock_websocket.send_text.assert_called_with("test message")


@pytest.mark.asyncio
async def test_broadcast_no_connections(manager):
    count = await manager.broadcast("test")
    assert count == 0


@pytest.mark.asyncio
async def test_close_all(manager, mock_websocket):
    await manager.connect(mock_websocket)
    await manager.close_all(code=1001, reason="test")
    
    assert manager.connection_count == 0
    mock_websocket.close.assert_called_with(code=1001, reason="test")


@pytest.mark.asyncio
async def test_send_personal(manager, mock_websocket):
    result = await manager.send_personal(mock_websocket, "personal message")
    
    assert result is True
    mock_websocket.send_text.assert_called_with("personal message")


@pytest.mark.asyncio
async def test_send_personal_failure(manager):
    ws = AsyncMock()
    ws.send_text = AsyncMock(side_effect=Exception("connection lost"))
    
    result = await manager.send_personal(ws, "test")
    
    assert result is False

