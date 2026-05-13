"""User feedback weight updater: +0.1 weight, +30d TTL, permanent flag."""
import logging

from voice_core.src.storage.hotword_repo import mark_permanent, update_weight

logger = logging.getLogger(__name__)


def apply_user_feedback(hotword_text: str) -> None:
    """Apply FR-008: weight +0.1, TTL +30 days, mark permanent."""
    update_weight(hotword_text, 0.1)
    mark_permanent(hotword_text, 30)
    logger.info("hotword_feedback_applied", extra={"text": hotword_text})
