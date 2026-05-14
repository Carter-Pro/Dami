from __future__ import annotations
"""Deepseek API chat client with function calling support."""
import logging
import os
from typing import Any

logger = logging.getLogger(__name__)


def chat(
    messages: list[dict[str, str]],
    functions: list[dict[str, Any]] | None = None,
    temperature: float = 0.7,
    max_tokens: int = 500,
    timeout: float = 30.0,
) -> dict[str, Any] | None:
    api_key = os.environ.get("DEEPSEEK_API_KEY", "")
    if not api_key:
        from voice_core.src.security.keychain import get_secret

        api_key = get_secret("DEEPSEEK_API_KEY") or ""
    base_url = os.environ.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
    if not api_key:
        logger.warning("deepseek_no_api_key")
        return None

    try:
        from openai import OpenAI

        client = OpenAI(api_key=api_key, base_url=base_url)
        kwargs: dict[str, Any] = {
            "model": "deepseek-chat",
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "timeout": timeout,
        }
        if functions:
            kwargs["functions"] = functions
            kwargs["function_call"] = "auto"

        resp = client.chat.completions.create(**kwargs)
        choice = resp.choices[0]
        result: dict[str, Any] = {
            "content": choice.message.content or "",
            "finish_reason": choice.finish_reason,
        }
        if hasattr(choice.message, "function_call") and choice.message.function_call:
            result["function_call"] = {
                "name": choice.message.function_call.name,
                "arguments": choice.message.function_call.arguments,
            }
        return result
    except Exception as e:
        logger.warning("deepseek_api_error", extra={"error": str(e)})
        return None
