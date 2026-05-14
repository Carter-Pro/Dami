"""Language model reasonability scorer via llm-service."""
import logging

logger = logging.getLogger(__name__)


def compute_lm_reasonability(text: str, llm_service_url: str = "http://localhost:8000") -> float:
    """Call local LLM to score text reasonability (0-1)."""
    if not text.strip():
        return 0.0
    try:
        import httpx

        resp = httpx.post(
            f"{llm_service_url}/v1/chat/completions",
            json={
                "model": "qwen2.5-3b",
                "messages": [
                    {"role": "system", "content": "评估以下中文文本的语言合理性和语义通顺度，只输出0到1之间的一个浮点数。"},
                    {"role": "user", "content": text},
                ],
                "temperature": 0.1,
                "max_tokens": 5,
            },
            timeout=2.0,
        )
        if resp.status_code == 200:
            content = resp.json()["choices"][0]["message"]["content"].strip()
            return max(0.0, min(float(content), 1.0))
    except Exception as e:
        logger.warning("lm_reasonability_failed", extra={"error": str(e)})
    return 0.75
