"""Dashboard API entry point. Start with: uvicorn dashboard_api.src.main:app --port 9090"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from dashboard_api.src.routes.system import router as system_router
from dashboard_api.src.routes.audio import router as audio_router
from dashboard_api.src.routes.hotwords import router as hotword_router
from dashboard_api.src.routes.conversations import router as conversation_router
from dashboard_api.src.routes.config import router as config_router
from dashboard_api.src.routes.plugins import router as plugin_router
from dashboard_api.src.websocket.status import register, unregister, broadcast

app = FastAPI(title="Voice Assistant Dashboard")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(system_router)
app.include_router(audio_router)
app.include_router(hotword_router)
app.include_router(conversation_router)
app.include_router(config_router)
app.include_router(plugin_router)


@app.websocket("/ws/status")
async def ws_status(websocket: WebSocket):
    await websocket.accept()
    await register(websocket)
    try:
        while True:
            data = await websocket.receive_text()
    except WebSocketDisconnect:
        await unregister(websocket)


@app.get("/health")
async def health():
    from voice_core.src.system.health import get_health
    return get_health()
