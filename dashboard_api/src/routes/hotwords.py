from __future__ import annotations
"""Dashboard hotword routes."""
from typing import Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from voice_core.src.storage.hotword_repo import add_hotword, delete_hotword, get_all, get_total_count

router = APIRouter()


class AddHotwordRequest(BaseModel):
    text: str
    pinyin: Optional[str] = None
    weight: float = 0.5


@router.get("/api/hotwords")
async def list_hotwords(sort: str = "weight", order: str = "desc", limit: int = 100, offset: int = 0):
    items = get_all(limit=limit, offset=offset, sort_by=sort)
    return {"total": get_total_count(), "items": items}


@router.post("/api/hotwords")
async def create_hotword(body: AddHotwordRequest):
    hotword_id = add_hotword(text=body.text, weight=body.weight, pinyin=body.pinyin)
    if hotword_id is None:
        raise HTTPException(status_code=409, detail="Hotword already exists")
    return {"id": hotword_id, "text": body.text, "weight": body.weight}


@router.delete("/api/hotwords/{hotword_id}")
async def remove_hotword(hotword_id: int):
    ok = delete_hotword(hotword_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Hotword not found")
    return {"deleted": True}
