"""Unit tests for confidence scoring system."""
from unittest.mock import patch

import pytest

from voice_core.src.scoring.scorer import compute_confidence


class TestConfidenceScoring:

    # ------------------------------------------------------------------
    # Helpers to patch all sub-modules that compute_confidence depends on
    # ------------------------------------------------------------------
    @staticmethod
    def _patch_deps(hw_score=0.5, lm_score=0.5, audio_quality_score=1.0, matched_hotwords=None):
        """Return a list of patches for the four internal dependencies."""
        if matched_hotwords is None:
            matched_hotwords = []
        return [
            patch(
                "voice_core.src.scoring.scorer.extract_asr_confidence",
                side_effect=lambda val: min(max(val, 0.0), 1.0),
            ),
            patch(
                "voice_core.src.scoring.scorer.compute_hotword_match",
                return_value=(hw_score, matched_hotwords),
            ),
            patch(
                "voice_core.src.scoring.scorer.compute_lm_reasonability",
                return_value=lm_score,
            ),
            patch(
                "voice_core.src.scoring.scorer.estimate_audio_quality",
                return_value={"quality_score": audio_quality_score},
            ),
        ]

    # ------------------------------------------------------------------
    # Tests
    # ------------------------------------------------------------------
    def test_returns_expected_keys(self):
        with patch.multiple(
            "voice_core.src.scoring.scorer",
            extract_asr_confidence=lambda val: min(max(val, 0.0), 1.0),
            compute_hotword_match=lambda text: (0.5, []),
            compute_lm_reasonability=lambda text, url: 0.5,
            estimate_audio_quality=lambda samples: {"quality_score": 1.0},
        ):
            result = compute_confidence("hello", 0.8)
        assert "total" in result
        assert "asr_confidence" in result
        assert "hotword_match" in result
        assert "lm_reasonability" in result
        assert "audio_quality" in result
        assert "matched_hotwords" in result

    def test_perfect_inputs_yield_high_confidence(self):
        patches = self._patch_deps(hw_score=1.0, lm_score=1.0)
        for p in patches:
            p.start()
        try:
            result = compute_confidence("some text", 1.0)
        finally:
            for p in patches:
                p.stop()
        # weights: asr=0.30, hotword=0.30, lm=0.20, audio=0.20
        # all=1.0 → total = 1.0, clamped to 1.0
        assert result["total"] == 1.0

    def test_zero_inputs_yield_low_confidence(self):
        patches = self._patch_deps(hw_score=0.0, lm_score=0.0, audio_quality_score=0.0)
        for p in patches:
            p.start()
        try:
            # Must pass audio_samples so estimate_audio_quality is actually
            # called and the mocked quality_score (0.0) takes effect.
            result = compute_confidence("some text", 0.0, audio_samples=[0.0])
        finally:
            for p in patches:
                p.stop()
        assert result["total"] == 0.0

    def test_total_cannot_exceed_one(self):
        """Even when sub-scores exceed 1, total is clamped to 1.0."""
        patches = self._patch_deps(hw_score=2.0, lm_score=2.0, audio_quality_score=2.0)
        for p in patches:
            p.start()
        try:
            result = compute_confidence("text", 2.0)
        finally:
            for p in patches:
                p.stop()
        assert result["total"] <= 1.0

    def test_equal_inputs_give_equal_weighted_average(self):
        """When all four sub-dimensions produce the same value v,
        the weighted average should equal v."""
        for val in [0.0, 0.3, 0.7, 1.0]:
            patches = self._patch_deps(
                hw_score=val, lm_score=val, audio_quality_score=val
            )
            for p in patches:
                p.start()
            try:
                # Must pass audio_samples so estimate_audio_quality is called
                # and the mocked quality_score (val) takes effect.
                result = compute_confidence("text", val, audio_samples=[0.0])
            finally:
                for p in patches:
                    p.stop()
            assert abs(result["total"] - val) < 0.001, (
                f"Expected ~{val}, got {result['total']}"
            )

    def test_hotword_match_is_propagated(self):
        matched = ["\u5929\u6c14", "\u70ed\u8bcd"]
        patches = self._patch_deps(hw_score=0.8, matched_hotwords=matched)
        for p in patches:
            p.start()
        try:
            result = compute_confidence("\u5929\u6c14\u600e\u4e48\u6837", 0.7)
        finally:
            for p in patches:
                p.stop()
        assert result["matched_hotwords"] == matched
        assert result["hotword_match"] == 0.8

    def test_audio_samples_provided_uses_quality_estimate(self):
        """When audio_samples is provided, estimate_audio_quality is called."""
        patches = self._patch_deps(audio_quality_score=0.6)
        for p in patches:
            p.start()
        try:
            result = compute_confidence(
                "hello", 0.7, audio_samples=[0.1, -0.2, 0.3]
            )
        finally:
            for p in patches:
                p.stop()
        assert result["audio_quality"] == 0.6

    def test_total_is_rounded_to_4_decimal_places(self):
        patches = self._patch_deps(hw_score=0.3333, lm_score=0.3333)
        for p in patches:
            p.start()
        try:
            result = compute_confidence("text", 0.3333)
        finally:
            for p in patches:
                p.stop()
        # Verify rounding: check that total matches round(total, 4)
        assert result["total"] == round(result["total"], 4)
