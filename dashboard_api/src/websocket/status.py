"""WebSocket status push for real-time Dashboard updates."""
import asyncio
import json
import logging

logger = logging.getLogger(__name__)

_connected: list = []


async def register(websocket) -> None:
    _connected.append(websocket)
    logger.info("ws_connected", extra={"count": len(_connected)})


async def unregister(websocket) -> None:
    if websocket in _connected:
        _connected.remove(websocket)
    logger.info("ws_disconnected", extra={"count": len(_connected)})


async def broadcast(event: str, data: dict) -> None:
    msg = json.dumps({"type": event, "data": data}, ensure_ascii=False)
    dead = []
    for ws in _connected:
        try:
            await ws.send_text(msg)
        except Exception as e:
            logger.warning("ws_send_failed", extra={"error": str(e)})
            dead.append(ws)
    for ws in dead:
        await unregister(ws)
