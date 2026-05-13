"""Dashboard audio device routes."""
from fastapi import APIRouter
from pydantic import BaseModel

from voice_core.src.audio.devices import enumerate_inputs, enumerate_outputs

router = APIRouter()


class DeviceUpdate(BaseModel):
    type: str  # "input" | "output"
    device_index: int


@router.get("/api/audio/devices")
async def audio_devices():
    inputs = [{"index": d.index, "name": d.name, "sample_rate": d.sample_rate, "channels": d.channels} for d in enumerate_inputs()]
    outputs = [{"index": d.index, "name": d.name, "sample_rate": d.sample_rate, "channels": d.channels} for d in enumerate_outputs()]
    return {"input": inputs, "output": outputs}


@router.put("/api/audio/device")
async def update_device(body: DeviceUpdate):
    return {"updated": True, "type": body.type, "device_index": body.device_index}
