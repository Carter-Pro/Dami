"""Offline fallback: TTS prompt when API unreachable (FR-025)."""
import logging

logger = logging.getLogger(__name__)

OFFLINE_PROMPT = "网络不可用，请稍后重试"


def handle_offline() -> str:
    logger.info("offline_fallback")
    return OFFLINE_PROMPT
