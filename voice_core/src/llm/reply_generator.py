from __future__ import annotations
"""Reply generator: send user text + plugin result to Deepseek for natural reply."""
import json
import logging
from typing import Any

from voice_core.src.llm.deepseek_client import chat as deepseek_chat

logger = logging.getLogger(__name__)


def generate_reply(user_text: str, plugin_result: dict | None = None, history: list[dict] | None = None) -> str:
    messages: list[dict] = [
        {"role": "system", "content": "你是一个智能语音助手。根据用户输入和插件返回的数据，生成自然简洁的中文口语回复。回复控制在100字以内。"},
    ]
    if history:
        messages.extend(history)
    messages.append({"role": "user", "content": user_text})
    if plugin_result and plugin_result.get("status") == "done":
        result_data = json.dumps(plugin_result.get("result", {}), ensure_ascii=False)
        messages.append({"role": "system", "content": f"插件返回数据：{result_data}"})

    result = deepseek_chat(messages)
    if result is None:
        return "抱歉，我暂时无法回复。"
    return result.get("content", "抱歉，我不太明白。")
