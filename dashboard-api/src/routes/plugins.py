"""Dashboard plugin routes."""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from voice_core.src.plugin.loader import load_manifest
from voice_core.src.storage.plugin_repo import get_all, register_plugin, toggle_plugin, uninstall_plugin

router = APIRouter()


class InstallRequest(BaseModel):
    source: str = "local"
    path: str = ""


class ToggleRequest(BaseModel):
    enabled: bool


@router.get("/api/plugins")
async def list_plugins():
    return {"plugins": get_all()}


@router.put("/api/plugins/{name}/toggle")
async def toggle(name: str, body: ToggleRequest):
    ok = toggle_plugin(name, body.enabled)
    if not ok:
        raise HTTPException(status_code=404, detail="Plugin not found")
    return {"name": name, "enabled": body.enabled}


@router.post("/api/plugins/install")
async def install_plugin(body: InstallRequest):
    manifest = load_manifest(body.path)
    if not manifest:
        raise HTTPException(status_code=400, detail="Invalid plugin manifest")
    ok = register_plugin(manifest["name"], manifest["version"], manifest["description"], manifest.get("permissions", []))
    if not ok:
        raise HTTPException(status_code=409, detail="Plugin already installed")
    return {"name": manifest["name"], "version": manifest["version"]}


@router.delete("/api/plugins/{name}")
async def remove_plugin(name: str):
    ok = uninstall_plugin(name)
    if not ok:
        raise HTTPException(status_code=404, detail="Plugin not found")
    return {"deleted": True}
