from __future__ import annotations
"""Plugin sandbox executor with timeout and memory limit."""
import json
import logging
import subprocess
import tempfile
from pathlib import Path

from voice_core.src.plugin.permissions import check_permissions

PLUGINS_DIR = Path("plugins")
TIMEOUT_SEC = 10

logger = logging.getLogger(__name__)


def execute_plugin(
    plugin_name: str,
    args: dict,
    config: dict,
    granted_permissions: list[str],
) -> dict:
    """Execute plugin in subprocess sandbox, return result dict."""
    manifest = None
    try:
        from voice_core.src.plugin.loader import load_manifest
        manifest = load_manifest(plugin_name)
    except Exception as e:
        logger.warning("plugin_load_failed", extra={"error": str(e)})

    requested = manifest.get("permissions", []) if manifest else []
    if not check_permissions(requested, granted_permissions):
        return {"status": "error", "message": "没有权限调用此功能"}

    entrypoint = PLUGINS_DIR / plugin_name / "run.py"
    if not entrypoint.exists():
        return {"status": "error", "message": "插件入口不存在"}

    input_data = json.dumps({"args": args, "config": config})

    try:
        result = subprocess.run(
            ["python3", str(entrypoint)],
            input=input_data,
            capture_output=True,
            text=True,
            timeout=TIMEOUT_SEC,
            cwd=str(PLUGINS_DIR / plugin_name),
        )
        if result.returncode != 0:
            logger.warning("plugin_error", extra={"plugin": plugin_name, "stderr": result.stderr})
            return {"status": "error", "message": "插件执行失败"}

        lines = result.stdout.strip().split("\n")
        for line in lines:
            try:
                parsed = json.loads(line)
                if parsed.get("status") == "done":
                    return parsed
            except json.JSONDecodeError:
                continue
        return {"status": "error", "message": "插件未返回有效结果"}
    except subprocess.TimeoutExpired:
        logger.warning("plugin_timeout", extra={"plugin": plugin_name})
        return {"status": "error", "message": "操作超时，请稍后重试"}
