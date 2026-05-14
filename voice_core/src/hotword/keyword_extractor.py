from __future__ import annotations
"""jieba keyword extraction with TF-IDF for RSS feed items."""
import logging
from collections import Counter

logger = logging.getLogger(__name__)


def extract_keywords(items: list[dict], max_keywords: int = 50) -> list[str]:
    """Extract top keywords from RSS feed items using jieba + TF-IDF."""
    if not items:
        return []
    titles = [item["title"] for item in items]
    all_text = " ".join(titles)

    try:
        import jieba
        import jieba.analyse

        keywords = jieba.analyse.extract_tags(all_text, topK=max_keywords, withWeight=False)
        return [kw for kw in keywords if len(kw) >= 2]
    except ImportError:
        logger.warning("jieba_not_available")
        # Fallback: simple frequency
        words = all_text.split()
        counter = Counter(w for w in words if len(w) >= 2)
        return [w for w, _ in counter.most_common(max_keywords)]
