"""Max speech duration guard and auto-return-to-idle."""
import time
import logging

logger = logging.getLogger(__name__)


class SpeechGuard:
    def __init__(self, max_speech_sec: float = 30.0, idle_timeout_sec: float = 5.0) -> None:
        self.max_speech_sec = max_speech_sec
        self.idle_timeout_sec = idle_timeout_sec
        self._speech_start: float = 0.0
        self._last_activity: float = time.time()

    def mark_speech_start(self) -> None:
        self._speech_start = time.time()
        self._last_activity = time.time()

    def mark_activity(self) -> None:
        self._last_activity = time.time()

    def is_max_duration_exceeded(self) -> bool:
        if self._speech_start == 0:
            return False
        return (time.time() - self._speech_start) > self.max_speech_sec

    def is_idle_timeout(self) -> bool:
        return (time.time() - self._last_activity) > self.idle_timeout_sec

    def reset(self) -> None:
        self._speech_start = 0.0
        self._last_activity = time.time()
