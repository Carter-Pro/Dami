from __future__ import annotations
"""Process lifecycle management: start/stop/monitor llm-service subprocess."""
import logging
import subprocess
from pathlib import Path

logger = logging.getLogger(__name__)

_llm_process: subprocess.Popen | None = None

DEFAULT_MODEL = str(Path.home() / ".voice_assistant" / "models" / "llm" / "qwen2.5-3b-q4_k_m.gguf")


def start_llm(model_path: str = "", host: str = "localhost", port: int = 8000) -> bool:
    global _llm_process
    try:
        _llm_process = subprocess.Popen(
            ["llama-server", "-m", model_path or DEFAULT_MODEL,
             "--host", host, "--port", str(port), "-ngl", "99", "-c", "4096"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        logger.info("llm_process_started", extra={"pid": _llm_process.pid})
        return _llm_process.poll() is None
    except FileNotFoundError:
        logger.warning("llama_server_not_found")
        return False


def stop_llm() -> None:
    global _llm_process
    if _llm_process and _llm_process.poll() is None:
        _llm_process.terminate()
        try:
            _llm_process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            _llm_process.kill()
        logger.info("llm_process_stopped")
    _llm_process = None


def is_llm_running() -> bool:
    return _llm_process is not None and _llm_process.poll() is None


def check_health(host: str = "localhost", port: int = 8000) -> bool:
    """Check if the local LLM service is responsive."""
    try:
        import httpx
        resp = httpx.get(f"http://{host}:{port}/health", timeout=2.0)
        return resp.status_code == 200
    except Exception as e:
        logger.debug("llm_health_check_failed", extra={"error": str(e)})
        return False
