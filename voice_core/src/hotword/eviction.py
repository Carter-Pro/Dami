"""LRU eviction policy: max 1000, delete expired+low-weight, protect permanent."""
import logging

from voice_core.src.storage.hotword_repo import evict_if_needed

logger = logging.getLogger(__name__)


def check_eviction() -> int:
    removed = evict_if_needed()
    if removed > 0:
        logger.info("hotword_eviction", extra={"removed": removed})
    return removed
