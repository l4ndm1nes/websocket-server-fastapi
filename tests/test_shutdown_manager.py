import pytest
from unittest.mock import AsyncMock, MagicMock, PropertyMock
from datetime import timedelta

from app.core.shutdown_manager import ShutdownManager


@pytest.fixture
def mock_connection_manager():
    manager = MagicMock()
    manager.connection_count = 0
    manager.close_all = AsyncMock()
    return manager


@pytest.fixture
def shutdown_manager(mock_connection_manager):
    return ShutdownManager(
        connection_manager=mock_connection_manager,
        timeout_minutes=30,
        check_interval=1,
    )


def test_initial_state(shutdown_manager):
    assert shutdown_manager.is_shutting_down is False
    assert shutdown_manager.is_accepting is True


def test_request_shutdown(shutdown_manager, mock_connection_manager):
    mock_connection_manager.connection_count = 5
    
    shutdown_manager.request_shutdown()
    
    assert shutdown_manager.is_shutting_down is True
    assert shutdown_manager.is_accepting is False
    assert shutdown_manager._started_at is not None


def test_request_shutdown_idempotent(shutdown_manager):
    shutdown_manager.request_shutdown()
    first_started_at = shutdown_manager._started_at
    
    shutdown_manager.request_shutdown()
    
    assert shutdown_manager._started_at == first_started_at


def test_get_status_before_shutdown(shutdown_manager):
    status = shutdown_manager.get_status()
    
    assert status["shutdown_requested"] is False
    assert status["started_at"] is None
    assert status["remaining"] is None
    assert status["timeout_minutes"] == 30.0


def test_get_status_after_shutdown(shutdown_manager):
    shutdown_manager.request_shutdown()
    status = shutdown_manager.get_status()
    
    assert status["shutdown_requested"] is True
    assert status["started_at"] is not None
    assert status["remaining"] is not None


@pytest.mark.asyncio
async def test_wait_for_shutdown_no_connections(shutdown_manager, mock_connection_manager):
    mock_connection_manager.connection_count = 0
    shutdown_manager.request_shutdown()
    
    await shutdown_manager.wait_for_shutdown()
    
    mock_connection_manager.close_all.assert_not_called()


@pytest.mark.asyncio
async def test_wait_for_shutdown_not_requested(shutdown_manager):
    await shutdown_manager.wait_for_shutdown()


@pytest.mark.asyncio
async def test_wait_for_shutdown_connections_close(shutdown_manager, mock_connection_manager):
    call_count = 0
    
    def get_count():
        nonlocal call_count
        call_count += 1
        return 2 if call_count == 1 else 0
    
    type(mock_connection_manager).connection_count = PropertyMock(side_effect=get_count)
    shutdown_manager._check_interval = 0.01
    shutdown_manager.request_shutdown()
    
    await shutdown_manager.wait_for_shutdown()
    
    mock_connection_manager.close_all.assert_not_called()


@pytest.mark.asyncio
async def test_wait_for_shutdown_timeout(shutdown_manager, mock_connection_manager):
    mock_connection_manager.connection_count = 5
    shutdown_manager._timeout = timedelta(seconds=0)
    shutdown_manager.request_shutdown()
    
    await shutdown_manager.wait_for_shutdown()
    
    mock_connection_manager.close_all.assert_called_once()

