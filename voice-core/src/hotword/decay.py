"""Daily weight decay for non-permanent hotword entries."""
import logging

from voice_core.src.storage.database import get_db

logger = logging.getLogger(__name__)


def apply_daily_decay(decay_amount: float = 0.01) -> int:
    db = get_db()
    db.execute(
        "UPDATE hotwords SET weight = MAX(0.01, weight - ?) WHERE permanent = 0 AND weight > 0.05",
        (decay_amount,),
    )
    db.commit()
    affected = db.total_changes
    if affected > 0:
        logger.info("hotword_decay", extra={"affected": affected, "decay": decay_amount})
    return affected
