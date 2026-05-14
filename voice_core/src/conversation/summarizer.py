from __future__ import annotations
"""Conversation history summarizer for multi-turn context compression.

When conversation history exceeds max_turns, the oldest turns are
summarized into a single system message, keeping recent turns intact.
This prevents the context from exceeding the LLM token limit.
"""
import logging
from typing import Any

logger = logging.getLogger(__name__)

# Keep at most 10 turns (20 messages) before summarizing
DEFAULT_MAX_TURNS = 10
# Minimum recent messages to keep uncompressed  
MIN_RECENT_MESSAGES = 6


def compress_history(history: list[dict[str, Any]], max_turns: int = DEFAULT_MAX_TURNS) -> list[dict[str, Any]]:
    """Compress conversation history when it exceeds max_turns.

    When history has more than max_turns message pairs, the oldest messages
    are summarized into a system message and prepended to the most recent
    messages which are kept in full detail.

    Args:
        history: List of message dicts with 'role' and 'content' keys.
        max_turns: Maximum number of turns (user+assistant pairs) to keep.

    Returns:
        Compressed history list, or original if no compression needed.
    """
    max_messages = max_turns * 2
    if len(history) <= max_messages:
        return list(history)

    keep_count = max(MIN_RECENT_MESSAGES, max_messages // 2)
    split_point = len(history) - keep_count

    older = history[:split_point]
    recent = history[split_point:]

    summary = _generate_summary(older)
    if not summary:
        # Fallback: drop oldest, keep everything else
        logger.debug("summary_generation_failed_fallback")
        return list(recent)

    compressed: list[dict[str, Any]] = [
        {"role": "system", "content": f"[之前的对话摘要] {summary}"}
    ]
    compressed.extend(recent)
    logger.debug("history_compressed",
                 extra={"original_turns": len(history) // 2, "compressed_turns": len(compressed) // 2})
    return compressed


def _generate_summary(messages: list[dict[str, Any]]) -> str:
    """Generate a concise summary of conversation history using Deepseek.

    Args:
        messages: List of message dicts to summarize.

    Returns:
        One-sentence summary string in Chinese, or empty string on failure.
    """
    if not messages:
        return ""

    # Build a readable transcript
    lines: list[str] = []
    for m in messages:
        role = "用户" if m.get("role") == "user" else "助手"
        content = str(m.get("content", "")).strip()
        if content:
            lines.append(f"{role}: {content}")

    if not lines:
        return ""

    transcript = "\n".join(lines[-30:])  # Limit to last 30 lines for API call

    try:
        from voice_core.src.llm.deepseek_client import chat as deepseek_chat

        result = deepseek_chat([
            {"role": "system", "content": "你是一个对话摘要助手。请用一句话（50字以内）总结以下对话的要点和主题："},
            {"role": "user", "content": transcript},
        ])

        if result and result.get("content"):
            return str(result["content"]).strip()
    except Exception as e:
        logger.warning("summary_generation_error", extra={"error": str(e)})

    # Fallback: use last user message as crude context
    for m in reversed(messages):
        if m.get("role") == "user" and m.get("content"):
            return f"用户询问：{str(m['content'])[:50]}"
    return ""
