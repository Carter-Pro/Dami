"""Dashboard conversation routes."""
from fastapi import APIRouter, HTTPException

from voice_core.src.storage.conversation_repo import delete_conversation, get_conversations, get_total_count

router = APIRouter()


@router.get("/api/conversations")
async def list_conversations(limit: int = 50, offset: int = 0):
    items = get_conversations(limit=limit, offset=offset)
    return {"total": get_total_count(), "items": items}


@router.delete("/api/conversations/{conv_id}")
async def remove_conversation(conv_id: str):
    ok = delete_conversation(conv_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return {"deleted": True}
