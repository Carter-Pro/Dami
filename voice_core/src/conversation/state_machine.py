from __future__ import annotations
"""Conversation state machine with FR-020 multi-turn support."""
import logging
from enum import Enum, auto
from typing import Any

logger = logging.getLogger(__name__)


class State(Enum):
    IDLE = auto()
    LISTENING = auto()
    PROCESSING = auto()
    REPLYING = auto()
    CONFIRMING = auto()
    ERROR = auto()


VALID_TRANSITIONS: dict[State, set[State]] = {
    State.IDLE: {State.LISTENING, State.ERROR},
    State.LISTENING: {State.PROCESSING, State.IDLE, State.ERROR},
    State.PROCESSING: {State.REPLYING, State.CONFIRMING, State.IDLE, State.ERROR},
    State.CONFIRMING: {State.PROCESSING, State.LISTENING, State.IDLE, State.ERROR},
    State.REPLYING: {State.LISTENING, State.IDLE, State.ERROR},
    State.ERROR: {State.IDLE, State.LISTENING},
}


class ConversationStateMachine:
    def __init__(self) -> None:
        self._state: State = State.IDLE
        self._listeners: list[Any] = []

    @property
    def current(self) -> State:
        return self._state

    def transition(self, to: State) -> bool:
        if to in VALID_TRANSITIONS.get(self._state, set()):
            old = self._state
            self._state = to
            self._notify(old, to)
            return True
        return False

    def on_transition(self, callback: Any) -> None:
        self._listeners.append(callback)

    def _notify(self, old: State, new: State) -> None:
        for cb in self._listeners:
            try:
                cb(old, new)
            except Exception as e:
                logger.debug("transition_callback_error", extra={"error": str(e)})
