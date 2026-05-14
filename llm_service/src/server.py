from __future__ import annotations
"""llama.cpp HTTP server wrapper — delegates to voice_core process manager."""
import logging
import subprocess

from voice_core.src.system.process_manager import (
    start_llm as _start,
    stop_llm as _stop,
    is_llm_running,
    check_health,
    DEFAULT_MODEL as DEFAULT_MODEL_PATH,
)

logger = logging.getLogger(__name__)

DEFAULT_MODEL = DEFAULT_MODEL_PATH


def start_llm_service(model_path: str = "", host: str = "localhost", port: int = 8000) -> subprocess.Popen | None:
    """Start llama-server as subprocess. Returns None on failure.

    Delegates to voice_core.src.system.process_manager for process management.
    """
    success = _start(model_path=model_path, host=host, port=port)
    if not success:
        return None
    # Return a Popen handle for backwards compatibility
    from voice_core.src.system.process_manager import _llm_process
    return _llm_process


def stop_llm_service(proc: subprocess.Popen | None) -> None:
    """Stop the LLM service."""
    _stop()
