from asyncio import timeout
import asyncio
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from src.core.websocket import manager
router = APIRouter(tags=["websocket"])

@router.websocket("/ws/camera-status")
async def camera_status_ws(websocket: WebSocket):
    channel = "camera_status"
    await manager.connect(websocket, channel)

    try:
        while True:
            data = await asyncio.wait_for(
                websocket.receive_text(),
                timeout=60,
            )

            if data == "ping":
                await websocket.send_text("pong")

    except (WebSocketDisconnect, asyncio.TimeoutError):
        manager.disconnect(websocket, channel)

@router.websocket("/ws/events")
async def events_ws(websocket: WebSocket):
    channel = "events"
    await manager.connect(websocket, channel)
    try:
        while True:
            data = await asyncio.wait_for(
                websocket.receive_text(),
                timeout=60,
            )
            if data == "ping":
                await websocket.send_text("pong")
    except (WebSocketDisconnect, asyncio.TimeoutError):
        manager.disconnect(websocket, channel)