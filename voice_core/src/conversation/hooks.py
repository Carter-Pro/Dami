"""Hook factory functions for the conversation orchestrator.

Extracted from run.py for testability. Each factory returns a callable
that can be wired into ConversationOrchestrator.set_correction_hook()
and set_intent_hook() respectively.
"""
from __future__ import annotations

import json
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
            plugin_name = _resolve_plugin_name(func_call["name"])
            if plugin_name is None:
                logger.warning("plugin_name_not_found", extra={
                    "requested": func_call["name"],
                })
                reply = _sanitize_tts_reply(
                    result.get("reply", "") or generate_reply(text, None, compressed)
                )
            else:
                logger.info("plugin_call", extra={"plugin": plugin_name})
                args = _parse_function_args(func_call.get("arguments"))
                plugin_result = execute_plugin(
                    plugin_name, args, {},
                    granted_permissions=["network"],
                )
                reply = generate_reply(text, plugin_result, compressed)
        else:
            reply = _sanitize_tts_reply(result.get("reply", ""))

        conversation_history.append({"role": "user", "content": text})
        conversation_history.append({"role": "assistant", "content": reply})

        return reply

    return intent_hook


def _parse_function_args(arguments: Any) -> dict[str, Any]:
    """Parse function_call arguments from string or dict into a dict."""
    if isinstance(arguments, dict):
        return arguments
    if isinstance(arguments, str):
        try:
            parsed = json.loads(arguments)
            if isinstance(parsed, dict):
                return parsed
        except (json.JSONDecodeError, TypeError):
            pass
    return {}


def _resolve_plugin_name(func_name: str) -> str | None:
    """Match a function_call name to a known plugin directory.

    Tries exact match first, then a normalised substring match.
    """
    from voice_core.src.plugin.loader import list_available
    available = list_available()
    if not available:
        return None
    if func_name in available:
        return func_name

    # Normalise: lowercase, strip underscores and hyphens
    func_norm = func_name.lower().replace("_", "").replace("-", "")
    for name in available:
        name_norm = name.lower().replace("_", "").replace("-", "")
        if func_norm == name_norm:
            return name
        if name_norm in func_norm or func_norm in name_norm:
            logger.info("plugin_name_fuzzy_matched", extra={
                "requested": func_name,
                "matched": name,
            })
            return name
    return None


def _sanitize_tts_reply(reply: str) -> str:
    """Guard against JSON/code leaking into TTS and causing OOV failures.

    Chinese TTS models (Matcha-TTS zh) cannot tokenise English words,
    JSON keys, or code symbols.  If the reply looks like structured data
    instead of natural Chinese text, return a safe fallback.
    """
    stripped = reply.strip()
    if not stripped:
        return "抱歉，我暂时无法回复。"
    # Detect raw JSON / code blocks
    if stripped.startswith("{") or stripped.startswith("```"):
        logger.warning("tts_reply_detected_as_structured_data", extra={
            "preview": stripped[:120],
        })
        return "抱歉，我暂时无法理解这个问题，请换一种方式描述。"
    return reply
