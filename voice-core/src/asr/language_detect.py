"""Detect mixed zh-en input for FR-017."""
import re


def detect_languages(text: str) -> dict[str, float]:
    """Return estimated ratio of zh and en in text."""
    if not text.strip():
        return {"zh": 0.0, "en": 0.0}
    zh_chars = len(re.findall(r"[一-鿿]", text))
    en_chars = len(re.findall(r"[a-zA-Z]", text))
    total = len(text) or 1
    return {"zh": zh_chars / total, "en": en_chars / total, "mixed": min(zh_chars, en_chars) / total if zh_chars and en_chars else 0.0}


def is_mixed(text: str) -> bool:
    ld = detect_languages(text)
    return ld["mixed"] > 0.05
