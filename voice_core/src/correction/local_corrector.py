from __future__ import annotations
"""Local LLM correction via llm-service HTTP API."""
import logging

logger = logging.getLogger(__name__)


def correct_local(
    asr_text: str,
    hotwords: list[str],
    context: str = "",
    llm_url: str = "http://localhost:8000",
) -> tuple[str, float]:
    if not asr_text.strip():
        return asr_text, 0.0
    try:
        import httpx

        hw_str = ", ".join(hotwords[:20]) if hotwords else "无"
        resp = httpx.post(
            f"{llm_url}/v1/chat/completions",
            json={
                "model": "qwen2.5-3b",
                "messages": [
                    {"role": "system", "content": "你是一个语音识别纠正助手。根据热词库和对话上下文纠正用户的中文语音识别结果。只输出纠正后的文本，不要解释。"},
                    {"role": "user", "content": f"识别结果：{asr_text}\n热词参考：{hw_str}\n上下文：{context or '无'}"},
                ],
                "temperature": 0.3,
                "max_tokens": 100,
            },
            timeout=1.5,
        )
        if resp.status_code == 200:
            corrected = resp.json()["choices"][0]["message"]["content"].strip()
            return corrected, 0.85
    except Exception as e:
        logger.warning("local_correction_failed", extra={"error": str(e)})
    return asr_text, 0.0
