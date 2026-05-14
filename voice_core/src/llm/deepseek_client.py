from __future__ import annotations
"""Deepseek API chat client with function calling support."""
import json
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
        model = os.environ.get("DEEPSEEK_MODEL", "deepseek-v4-flash")
        kwargs: dict[str, Any] = {
            "model": model,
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

        # Handle function_call (legacy OpenAI format)
        if hasattr(choice.message, "function_call") and choice.message.function_call:
            result["function_call"] = {
                "name": choice.message.function_call.name,
                "arguments": choice.message.function_call.arguments,
            }

        # Handle tool_calls (newer OpenAI format)
        if not result.get("function_call") and hasattr(choice.message, "tool_calls") and choice.message.tool_calls:
            tc = choice.message.tool_calls[0]
            if hasattr(tc, "function"):
                result["function_call"] = {
                    "name": tc.function.name,
                    "arguments": tc.function.arguments,
                }

        # Handle models that return function_call JSON in content instead of
        # structured fields (deepseek-v4-flash may do this with function_call: "auto")
        if not result.get("function_call") and result["content"]:
            parsed = _try_parse_content_as_function_call(result["content"])
            if parsed:
                result["function_call"] = parsed
                result["content"] = ""

        return result
    except Exception as e:
        logger.warning("deepseek_api_error", extra={"error": str(e)})
        return None


def _try_parse_content_as_function_call(content: str) -> dict[str, Any] | None:
    """Detect when LLM returns function_call JSON in the content field.

    Some models (e.g. deepseek-v4-flash with function_call: "auto") return
    the function call as JSON text in content instead of the structured
    function_call/tool_calls field.  This prevents that JSON from being
    routed to TTS and causing OOV failures.
    """
    stripped = content.strip()
    if not stripped.startswith("{"):
        return None
    try:
        parsed = json.loads(stripped)
    except (json.JSONDecodeError, TypeError):
        return None
    if not isinstance(parsed, dict):
        return None
    if "name" not in parsed or "arguments" not in parsed:
        return None
    logger.info("deepseek_content_detected_as_function_call", extra={"name": parsed["name"]})
    return parsed
