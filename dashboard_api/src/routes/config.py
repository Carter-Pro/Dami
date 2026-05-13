"""Dashboard config routes."""
from fastapi import APIRouter, HTTPException

from voice_core.src.config.system_config import get_all, set_many

router = APIRouter()


@router.get("/api/config")
async def get_config():
    return {"config": get_all()}


@router.put("/api/config")
async def update_config(updates: dict):
    try:
        updated = set_many(updates)
        return {"updated": updated}
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid config: {e}")
