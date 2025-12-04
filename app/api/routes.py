import os
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import HTMLResponse, FileResponse

from app.api.dependencies import ConnectionManagerDep, ShutdownManagerDep, BroadcastFuncDep


router = APIRouter()


@router.get("/", response_class=HTMLResponse)
async def index():
    static_path = Path(__file__).parent.parent.parent / "static" / "index.html"
    if static_path.exists():
        return FileResponse(static_path)
    return HTMLResponse("<h1>WebSocket Server</h1><p>Static files not found</p>")


@router.get("/status")
async def get_status(manager: ConnectionManagerDep, shutdown: ShutdownManagerDep):
    return {
        "worker_pid": os.getpid(),
        "active_connections": manager.connection_count,
        "accepting_connections": shutdown.is_accepting,
        "shutdown": shutdown.get_status(),
    }


@router.post("/broadcast")
async def broadcast_message(
    broadcast: BroadcastFuncDep,
    message: str = Query(..., description="Message to broadcast"),
):
    await broadcast(f"[Broadcast] {message}")
    return {"status": "sent", "message": message}


@router.post("/notify")
async def send_notification(broadcast: BroadcastFuncDep):
    timestamp = datetime.now().isoformat()
    await broadcast(f"[Notification] {timestamp}")
    return {"status": "sent", "timestamp": timestamp}


@router.get("/health")
async def health_check(shutdown: ShutdownManagerDep):
    return {
        "status": "healthy" if shutdown.is_accepting else "shutting_down",
        "pid": os.getpid(),
    }

