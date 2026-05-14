from __future__ import annotations
"""llama.cpp HTTP server wrapper for local LLM inference."""
import logging
import subprocess
import time
from pathlib import Path

logger = logging.getLogger(__name__)

DEFAULT_MODEL = str(Path.home() / ".voice_assistant" / "models" / "llm" / "qwen2.5-3b-q4_k_m.gguf")


def start_llm_service(model_path: str = "", host: str = "localhost", port: int = 8000) -> subprocess.Popen | None:
    """Start llama-server as subprocess. Returns Popen handle or None."""
    path = model_path or DEFAULT_MODEL
    try:
        proc = subprocess.Popen(
            [
                "llama-server",
                "-m", path,
                "--host", host,
                "--port", str(port),
                "-ngl", "99",
                "-c", "4096",
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        time.sleep(2)
        if proc.poll() is None:
            logger.info("llm_service_started", extra={"host": host, "port": port})
            return proc
        logger.error("llm_service_failed")
        return None
    except FileNotFoundError:
        logger.warning("llama_server_not_found")
        return None


def stop_llm_service(proc: subprocess.Popen | None) -> None:
    if proc and proc.poll() is None:
        proc.terminate()
        proc.wait(timeout=5)
        logger.info("llm_service_stopped")


def check_health(host: str = "localhost", port: int = 8000) -> bool:
    try:
        import httpx
        resp = httpx.get(f"http://{host}:{port}/health", timeout=2.0)
        return resp.status_code == 200
    except Exception:
        return False
