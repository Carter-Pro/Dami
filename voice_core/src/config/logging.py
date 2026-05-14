"""Structured JSON logging configuration — delegates to voice_core.src.logging.json_logger."""
import logging

from voice_core.src.logging.json_logger import JSONFormatter, setup_root_logger


def setup_logging(level: int = logging.INFO) -> None:
    setup_root_logger(level=level)
