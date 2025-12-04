from typing import Annotated, Callable, Awaitable
from fastapi import Depends

from app.config import Settings, get_settings
from app.core import ConnectionManager, ShutdownManager


_connection_manager: ConnectionManager | None = None
_shutdown_manager: ShutdownManager | None = None
_broadcast_func: Callable[[str], Awaitable[None]] | None = None


def get_connection_manager() -> ConnectionManager:
    global _connection_manager
    if _connection_manager is None:
        _connection_manager = ConnectionManager()
    return _connection_manager


def get_shutdown_manager(
    settings: Annotated[Settings, Depends(get_settings)],
    manager: Annotated[ConnectionManager, Depends(get_connection_manager)],
) -> ShutdownManager:
    global _shutdown_manager
    if _shutdown_manager is None:
        _shutdown_manager = ShutdownManager(
            connection_manager=manager,
            timeout_minutes=settings.shutdown_timeout_minutes,
            check_interval=settings.shutdown_check_interval_seconds,
        )
    return _shutdown_manager


def set_broadcast_func(func: Callable[[str], Awaitable[None]]) -> None:
    global _broadcast_func
    _broadcast_func = func


def get_broadcast_func() -> Callable[[str], Awaitable[None]]:
    global _broadcast_func
    if _broadcast_func is None:
        manager = get_connection_manager()
        return manager.broadcast
    return _broadcast_func


def reset_managers() -> None:
    global _connection_manager, _shutdown_manager, _broadcast_func
    _connection_manager = None
    _shutdown_manager = None
    _broadcast_func = None


ConnectionManagerDep = Annotated[ConnectionManager, Depends(get_connection_manager)]
ShutdownManagerDep = Annotated[ShutdownManager, Depends(get_shutdown_manager)]
SettingsDep = Annotated[Settings, Depends(get_settings)]
BroadcastFuncDep = Annotated[Callable[[str], Awaitable[None]], Depends(get_broadcast_func)]

