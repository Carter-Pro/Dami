"""TDD tests for Chinese hotword segmentation (Phase 2.1)."""
from unittest.mock import patch

import pytest


class TestHotwordMatch:
    """Verify jieba is used for proper Chinese word segmentation."""

    def test_jieba_cut_is_called_for_chinese_text(self):
        """Chinese text should be segmented with jieba, not str.split()."""
        from voice_core.src.scoring.hotword_match import compute_hotword_match

        with patch("voice_core.src.scoring.hotword_match.search_matches") as mock_search:
            mock_search.return_value = []
            compute_hotword_match("今天天气怎么样")
            call_args = mock_search.call_args[0][0]
            # After fix: should be multiple Chinese words from jieba,
            # not a single-element list from str.split()
            assert len(call_args) > 1, (
                f"Expected jieba-segmented words (>1), got {len(call_args)}: {call_args}"
            )

    def test_jieba_segments_properly(self):
        """jieba should segment common Chinese phrases into multiple words."""
        import jieba
        segments = list(jieba.cut("今天天气怎么样"))
        assert len(segments) > 1, f"jieba should segment into >1 words, got {len(segments)}: {segments}"

    def test_empty_text_returns_zero(self):
        """Empty or whitespace text returns (0.0, [])."""
        from voice_core.src.scoring.hotword_match import compute_hotword_match

        assert compute_hotword_match("") == (0.0, [])
        assert compute_hotword_match("   ") == (0.0, [])

    def test_english_text_still_works(self):
        """English text should still be matchable (jieba handles mixed text)."""
        from voice_core.src.scoring.hotword_match import compute_hotword_match

        with patch("voice_core.src.scoring.hotword_match.search_matches") as mock_search:
            mock_search.return_value = []
            compute_hotword_match("hello world")
            call_args = mock_search.call_args[0][0]
            # English words should still be segmented
            assert len(call_args) > 0, f"Expected non-zero segments for English"
