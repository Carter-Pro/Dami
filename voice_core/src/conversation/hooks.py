"""Hook factory functions for the conversation orchestrator.

Extracted from run.py for testability. Each factory returns a callable
that can be wired into ConversationOrchestrator.set_correction_hook()
and set_intent_hook() respectively.
"""
from __future__ import annotations

import logging
from typing import Any, Callable

logger = logging.getLogger(__name__)


def correction_hook_factory(
    tts: Any = None,
    audio_out: Any = None,
) -> Callable[[str, float], str]:
    """Create a correction hook that scores ASR confidence and dispatches.

    Args:
        tts: Optional TTS synthesizer for confirmation prompts.
        audio_out: Optional audio output for confirmation prompts.

    Returns:
        A callable (text: str, confidence: float) -> corrected_text: str
    """
    from voice_core.src.scoring.scorer import compute_confidence
    from voice_core.src.correction.dispatcher import dispatch as correct

    def correction_hook(text: str, confidence: float) -> str:
        scores = compute_confidence(text, confidence)
        corrected, method = correct(text, scores, tts=tts, audio_out=audio_out)
        if method.value != "none":
            logger.info("correction", extra={
                "method": method.value,
                "original": text,
                "corrected": corrected,
            })
        return corrected

    return correction_hook


def intent_hook_factory(
    conversation_history: list[dict[str, str]] | None = None,
) -> Callable[[str], str]:
    """Create an intent hook with conversation history and plugin support.

    Args:
        conversation_history: Optional mutable list for multi-turn history.
            If None, a new empty list is created.

    Returns:
        A callable (text: str) -> reply: str
    """
    from voice_core.src.conversation.summarizer import compress_history
    from voice_core.src.llm.intent_analyzer import analyze_intent
    from voice_core.src.llm.reply_generator import generate_reply
    from voice_core.src.llm.offline_handler import handle_offline
    from voice_core.src.plugin.sandbox import execute_plugin

    if conversation_history is None:
        conversation_history = []

    def intent_hook(text: str) -> str:
        compressed = compress_history(conversation_history)

        result = analyze_intent(text, compressed)
        if result is None:
            return handle_offline()

        func_call = result.get("function_call")
        if func_call:
            plugin_name = func_call["name"]
            logger.info("plugin_call", extra={"plugin": plugin_name})
            plugin_result = execute_plugin(
                plugin_name, {}, {},
                granted_permissions=["network"],
            )
            reply = generate_reply(text, plugin_result, compressed)
        else:
            reply = result.get("reply", "")

        conversation_history.append({"role": "user", "content": text})
        conversation_history.append({"role": "assistant", "content": reply})

        return reply

    return intent_hook
