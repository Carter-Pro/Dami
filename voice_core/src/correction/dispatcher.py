"""Strategy dispatcher: route to correct correction method based on confidence."""
import logging
from enum import Enum

from voice_core.src.config.loader import get_config
from voice_core.src.correction.confirmation import request_confirmation
from voice_core.src.correction.local_corrector import correct_local
from voice_core.src.correction.remote_corrector import correct_remote
from voice_core.src.storage.hotword_repo import search_matches, update_weight, mark_permanent

logger = logging.getLogger(__name__)


class CorrectionMethod(Enum):
    NONE = "none"
    LOCAL = "local"
    USER_CONFIRM = "user_confirm"
    REMOTE = "remote"


def dispatch(
    asr_text: str,
    confidence: dict[str, float],
    context: str = "",
    tts=None,
    audio_out=None,
) -> tuple[str, CorrectionMethod]:
    cfg = get_config("scoring")
    t_direct = cfg.get("threshold_direct", 0.82)
    t_local = cfg.get("threshold_local", 0.75)
    t_confirm = cfg.get("threshold_confirm", 0.65)

    total = confidence.get("total", 0.0)
    matched_hotwords = confidence.get("matched_hotwords", [])

    if total >= t_direct:
        return asr_text, CorrectionMethod.NONE

    if total >= t_local:
        corrected, lconf = correct_local(asr_text, matched_hotwords, context)
        if lconf >= 0.75:
            _update_hotword_weights(asr_text, corrected)
            return corrected, CorrectionMethod.LOCAL
        return asr_text, CorrectionMethod.LOCAL

    if total >= t_confirm:
        corrected, lconf = correct_local(asr_text, matched_hotwords, context)
        if tts and audio_out:
            confirmed = request_confirmation(corrected, tts, audio_out)
            if confirmed:
                _update_hotword_weights(asr_text, corrected)
                return corrected, CorrectionMethod.USER_CONFIRM
        return asr_text, CorrectionMethod.USER_CONFIRM

    corrected, rconf = correct_remote(asr_text, context)
    if rconf > 0:
        _update_hotword_weights(asr_text, corrected)
        return corrected, CorrectionMethod.REMOTE

    return asr_text, CorrectionMethod.NONE


def _update_hotword_weights(original: str, corrected: str) -> None:
    """Update hotword weights when correction changes the text."""
    if original == corrected:
        return
    orig_words = set(original.split())
    corr_words = set(corrected.split())
    new_words = corr_words - orig_words
    for word in new_words:
        if len(word) >= 2:
            matched = search_matches([word])
            if matched:
                for hw in matched:
                    update_weight(hw["text"], 0.1)
                    mark_permanent(hw["text"], 30)
