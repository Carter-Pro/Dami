"""Remote Deepseek API correction client."""
import logging
import os

logger = logging.getLogger(__name__)


def correct_remote(
    asr_text: str,
    context: str = "",
    api_key: str = "",
    base_url: str = "",
) -> tuple[str, float]:
    if not asr_text.strip():
        return asr_text, 0.0
    key = api_key or os.environ.get("DEEPSEEK_API_KEY", "")
    if not key:
        from voice_core.src.security.keychain import get_secret

        key = get_secret("DEEPSEEK_API_KEY") or ""
    url = base_url or os.environ.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
    if not key:
        logger.warning("remote_correction_no_key")
        return asr_text, 0.0

    try:
        from openai import OpenAI

        client = OpenAI(api_key=key, base_url=url)
        resp = client.chat.completions.create(
            model="deepseek-chat",
            messages=[
                {"role": "system", "content": "用户想说什么？请纠正这句话，只输出纠正后的文本。"},
                {"role": "user", "content": f"原始识别：{asr_text}\n上下文：{context or '无'}"},
            ],
            temperature=0.3,
            max_tokens=100,
            timeout=5.0,
        )
        text = resp.choices[0].message.content.strip()
        return text, 0.9
    except Exception as e:
        logger.warning("remote_correction_failed", extra={"error": str(e)})
        return asr_text, 0.0
