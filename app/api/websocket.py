import logging
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.api.dependencies import ConnectionManagerDep, ShutdownManagerDep, SettingsDep


logger = logging.getLogger(__name__)
router = APIRouter()


@router.websocket("/ws")
async def websocket_endpoint(
    websocket: WebSocket,
    manager: ConnectionManagerDep,
    shutdown: ShutdownManagerDep,
    settings: SettingsDep,
):
    if not shutdown.is_accepting:
        await websocket.close(code=1001, reason="Server is shutting down")
        return
    
    await manager.connect(websocket)
    
    try:
        await manager.send_personal(
            websocket,
            f"Connected. Notifications every {settings.notification_interval_seconds}s"
        )
        
        while True:
            data = await websocket.receive_text()
            logger.info(f"Received: {data}")
            await manager.send_personal(websocket, f"Echo: {data}")
    
    except WebSocketDisconnect:
        pass
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
    finally:
        await manager.disconnect(websocket)

