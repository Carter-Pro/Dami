"""System health check: CPU, memory, model status, network."""
import os
import time
from typing import Any

_start_time = time.time()


def get_cpu_percent() -> float:
    try:
        return float(os.cpu_percent() if hasattr(os, "cpu_percent") else 0.0)
    except Exception:
        return 0.0


def get_memory_mb() -> float:
    try:
        import resource

        return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (1024 * 1024)
    except Exception:
        return 0.0


def get_model_status() -> dict[str, str]:
    return {"kws": "unloaded", "asr": "unloaded", "tts": "unloaded", "llm": "unloaded"}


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
