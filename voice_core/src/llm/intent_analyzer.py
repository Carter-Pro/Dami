from __future__ import annotations
"""Intent analyzer: determine user intent and decide plugin calls via Deepseek."""
import logging
from typing import Any

from voice_core.src.llm.deepseek_client import chat as deepseek_chat
from voice_core.src.storage.plugin_repo import get_all as get_all_plugins

logger = logging.getLogger(__name__)


def analyze_intent(user_text: str, conversation_history: list[dict] | None = None) -> dict[str, Any]:
    """Analyze user intent. Returns {reply, function_call?}."""
    messages: list[dict] = [
        {"role": "system", "content": "你是一个智能语音助手。理解用户的意图，如果需要调用外部功能则返回function_call。"},
    ]
    if conversation_history:
        messages.extend(conversation_history)
    messages.append({"role": "user", "content": user_text})

    plugins = get_all_plugins()
    functions = []
    if plugins:
        functions = [
            {
                "name": p["name"],
                "description": p["description"],
                "parameters": {"type": "object", "properties": {}},
            }
            for p in plugins
            if p.get("enabled", True)
        ]

    result = deepseek_chat(messages, functions=functions if functions else None)
    if result is None:
        return {"reply": "网络不可用，请稍后重试", "function_call": None}

    return {
        "reply": result.get("content", ""),
        "function_call": result.get("function_call"),
    }
