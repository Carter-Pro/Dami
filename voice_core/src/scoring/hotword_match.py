from __future__ import annotations
"""Compute hotword match score from recognition text."""
import logging

import jieba

from voice_core.src.storage.hotword_repo import search_matches

logger = logging.getLogger(__name__)


def compute_hotword_match(text: str) -> tuple[float, list[str]]:
    """Return weighted match ratio (0-1) and list of matched hotword texts."""
    if not text.strip():
        return 0.0, []
    segments = list(jieba.cut(text))
    # Filter out empty strings after tokenization
    segments = [s for s in segments if s.strip()]
    if not segments:
        return 0.0, []
    matched = search_matches(segments)
    if not matched:
        return 0.0, []
    total_weight = sum(hw["weight"] for hw in matched)
    matched_texts = [hw["text"] for hw in matched]
    score = min(total_weight / len(matched), 1.0)
    return score, matched_texts
