from __future__ import annotations
"""Plugin manifest loader and validator per contracts/plugin-interface.md."""
import logging
from pathlib import Path
from typing import Any

import yaml

PLUGINS_DIR = Path("plugins")

logger = logging.getLogger(__name__)


def load_manifest(plugin_name: str) -> dict[str, Any] | None:
    manifest_path = PLUGINS_DIR / plugin_name / "plugin.yml"
    if not manifest_path.exists():
        logger.warning("plugin_manifest_missing", extra={"path": str(manifest_path)})
        return None
    try:
        with open(manifest_path) as f:
            data = yaml.safe_load(f)
        return _validate_manifest(data)
    except Exception as e:
        logger.error("plugin_manifest_invalid", extra={"error": str(e)})
        return None


def _validate_manifest(data: dict[str, Any]) -> dict[str, Any] | None:
    required = ["name", "version", "description"]
    for field in required:
        if field not in data:
            logger.error("plugin_manifest_missing_field", extra={"field": field})
            return None
    return data


def list_available() -> list[str]:
    if not PLUGINS_DIR.exists():
        return []
    return [d.name for d in PLUGINS_DIR.iterdir() if d.is_dir() and (d / "plugin.yml").exists()]
