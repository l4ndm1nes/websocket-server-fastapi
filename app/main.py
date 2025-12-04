import os
import logging
import sys
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.config import get_settings
from app.api import api_router, ws_router
from app.api.dependencies import get_connection_manager, get_shutdown_manager, set_broadcast_func
from app.services import NotificationService, RedisBroadcaster
from app.core.signals import setup_signal_handlers


def setup_logging() -> None:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(
        logging.Formatter("%(asctime)s - %(levelname)s - [PID:%(process)d] - %(message)s")
    )
    
    for logger_name in ("app", "uvicorn.error"):
        log = logging.getLogger(logger_name)
        log.setLevel(logging.INFO)
        log.addHandler(handler)


setup_logging()
logger = logging.getLogger(__name__)

_notification_service: NotificationService | None = None
_redis_broadcaster: RedisBroadcaster | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global _notification_service, _redis_broadcaster
    
    settings = get_settings()
    worker_pid = os.getpid()
    
    logger.info(f"Starting server (PID: {worker_pid})")
    
    connection_manager = get_connection_manager()
    shutdown_manager = get_shutdown_manager(settings, connection_manager)
    
    setup_signal_handlers(shutdown_manager.request_shutdown)
    
    if settings.redis_url:
        _redis_broadcaster = RedisBroadcaster(settings.redis_url, connection_manager)
        await _redis_broadcaster.connect()
        set_broadcast_func(_redis_broadcaster.publish)
        logger.info("Redis broadcaster enabled for multi-worker broadcast")
    
    _notification_service = NotificationService(
        connection_manager=connection_manager,
        interval=settings.notification_interval_seconds,
    )
    _notification_service.start()
    
    logger.info(f"Server ready (PID: {worker_pid})")
    
    yield
    
    logger.info(f"Shutdown initiated (PID: {worker_pid})")
    
    if not shutdown_manager.is_shutting_down:
        shutdown_manager.request_shutdown()
    
    await _notification_service.stop()
    
    if _redis_broadcaster:
        await _redis_broadcaster.disconnect()
    
    await shutdown_manager.wait_for_shutdown()
    
    logger.info(f"Server stopped (PID: {worker_pid})")


def create_app() -> FastAPI:
    settings = get_settings()
    
    app = FastAPI(
        title=settings.app_name,
        version="1.0.0",
        lifespan=lifespan,
    )
    
    app.include_router(api_router)
    app.include_router(ws_router)
    
    return app


app = create_app()

