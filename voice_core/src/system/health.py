"""System health check: CPU, memory, model status, network."""
import logging
import os
import time
from typing import Any

logger = logging.getLogger(__name__)

_start_time = time.time()

# Module-level model status registry — external modules update this
_model_status: dict[str, str] = {"kws": "unloaded", "asr": "unloaded", "tts": "unloaded", "llm": "unloaded"}


def set_model_status(model_name: str, status: str) -> None:
    """Update model status. Called by model loaders when models load/unload."""
    if model_name in _model_status:
        _model_status[model_name] = status
        logger.debug("model_status_updated", extra={"model": model_name, "status": status})


def get_cpu_percent() -> float:
    try:
        result = os.cpu_percent() if hasattr(os, "cpu_percent") else 0.0
        return float(result)
    except Exception as e:
        logger.warning("cpu_percent_failed", extra={"error": str(e)})
        return 0.0


def get_memory_mb() -> float:
    try:
        import resource
        return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (1024 * 1024)
    except Exception as e:
        logger.warning("memory_mb_failed", extra={"error": str(e)})
        return 0.0


def get_model_status() -> dict[str, str]:
    return dict(_model_status)


def is_network_online() -> bool:
    try:
        import socket
        socket.create_connection(("8.8.8.8", 53), timeout=2)
        return True
    except OSError:
        return False


def get_uptime_seconds() -> float:
    return time.time() - _start_time


def get_health() -> dict[str, Any]:
    return {
        "cpu_percent": get_cpu_percent(),
        "memory_mb": get_memory_mb(),
        "models": get_model_status(),
        "network_online": is_network_online(),
        "uptime_seconds": get_uptime_seconds(),
    }
