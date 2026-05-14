"""Unit tests for conversation state machine."""
import pytest
from voice_core.src.conversation.state_machine import ConversationStateMachine, State


class TestConversationStateMachine:
    def test_initial_state_is_idle(self):
        sm = ConversationStateMachine()
        assert sm.current == State.IDLE

    def test_transition_to_listening(self):
        sm = ConversationStateMachine()
        sm.transition(State.LISTENING)
        assert sm.current == State.LISTENING

    def test_transition_through_full_cycle(self):
        sm = ConversationStateMachine()
        states = [State.LISTENING, State.PROCESSING, State.REPLYING, State.IDLE]
        for state in states:
            sm.transition(state)
            assert sm.current == state

    def test_transition_callback(self):
        sm = ConversationStateMachine()
        transitions = []

        def callback(old, new):
            transitions.append((old, new))

        sm.on_transition(callback)
        sm.transition(State.LISTENING)
        assert len(transitions) == 1
        assert transitions[0] == (State.IDLE, State.LISTENING)

    def test_transition_callback_error_does_not_crash(self):
        sm = ConversationStateMachine()

        def bad_callback(old, new):
            raise RuntimeError("test error")

        sm.on_transition(bad_callback)
        sm.transition(State.LISTENING)
        assert sm.current == State.LISTENING
