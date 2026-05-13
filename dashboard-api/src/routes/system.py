"""Dashboard system status routes."""
from fastapi import APIRouter

from voice_core.src.system.health import get_health

router = APIRouter()


@router.get("/api/system/status")
async def system_status():
    return get_health()
