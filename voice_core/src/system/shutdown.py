from __future__ import annotations
"""Graceful shutdown: signal handlers, cleanup."""
import logging
import signal
import sys

logger = logging.getLogger(__name__)

_shutdown_hooks: list[callable] = []


def register_shutdown(hook: callable) -> None:
    _shutdown_hooks.append(hook)


def _handle_signal(signum: int, frame) -> None:
    logger.info("shutdown_signal", extra={"signal": signum})
    for hook in _shutdown_hooks:
        try:
            hook()
        except Exception as e:
            logger.error("shutdown_hook_error", extra={"error": str(e)})
    sys.exit(0)


def install_handlers() -> None:
    signal.signal(signal.SIGINT, _handle_signal)
    signal.signal(signal.SIGTERM, _handle_signal)
    logger.info("signal_handlers_installed")
