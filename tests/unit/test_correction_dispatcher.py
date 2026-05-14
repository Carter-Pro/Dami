"""Unit tests for correction dispatcher."""
from unittest.mock import patch

import pytest

from voice_core.src.correction.dispatcher import CorrectionMethod, dispatch


class TestCorrectionDispatcher:
    """Test dispatch() routing logic with mocked correction functions.

    The real correct_local / correct_remote / request_confirmation make HTTP calls
    or require a TTS engine, so we mock them to test the routing thresholds.
    """

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    @staticmethod
    def _make_confidence(total, matched_hotwords=None):
        if matched_hotwords is None:
            matched_hotwords = []
        return {"total": total, "matched_hotwords": matched_hotwords}

    @staticmethod
    def _patch_correction(return_text="corrected_text", return_conf=0.9):
        """Patch both local and remote correction helpers."""
        return [
            patch(
                "voice_core.src.correction.dispatcher.correct_local",
                return_value=(return_text, return_conf),
            ),
            patch(
                "voice_core.src.correction.dispatcher.correct_remote",
                return_value=(return_text, return_conf),
            ),
            # Also patch _update_hotword_weights to avoid DB access
            patch(
                "voice_core.src.correction.dispatcher._update_hotword_weights",
            ),
        ]

    # ------------------------------------------------------------------
    # Tests
    # ------------------------------------------------------------------
    def test_direct_route_high_confidence(self):
        """Confidence >= 0.82 should use NONE method."""
        text, method = dispatch(
            "\u4eca\u5929\u5929\u6c14\u600e\u4e48\u6837",
            self._make_confidence(0.85),
        )
        assert text == "\u4eca\u5929\u5929\u6c14\u600e\u4e48\u6837"
        assert method == CorrectionMethod.NONE

    def test_direct_route_exact_threshold(self):
        """Confidence exactly at 0.82 should route to NONE."""
        text, method = dispatch(
            "test text", self._make_confidence(0.82)
        )
        assert method == CorrectionMethod.NONE

    def test_local_route_medium_high_confidence(self):
        """Confidence 0.75-0.82 should use LOCAL method."""
        patches = self._patch_correction()
        for p in patches:
            p.start()
        try:
            text, method = dispatch(
                "\u4eca\u5929\u5929\u6c14\u600e\u6837",
                self._make_confidence(0.78),
            )
        finally:
            for p in patches:
                p.stop()
        assert method == CorrectionMethod.LOCAL

    def test_confirm_route_low_confidence(self):
        """Confidence 0.65-0.75 should use USER_CONFIRM method."""
        patches = self._patch_correction()
        for p in patches:
            p.start()
        try:
            text, method = dispatch(
                "\u67d0\u4e2a\u6a21\u7cca\u7684\u53e5\u5b50",
                self._make_confidence(0.70),
            )
        finally:
            for p in patches:
                p.stop()
        assert method == CorrectionMethod.USER_CONFIRM

    def test_remote_route_very_low_confidence(self):
        """Confidence < 0.65 should use REMOTE method."""
        patches = self._patch_correction()
        for p in patches:
            p.start()
        try:
            text, method = dispatch(
                "\u542c\u4e0d\u61c2\u7684\u8bdd",
                self._make_confidence(0.50),
            )
        finally:
            for p in patches:
                p.stop()
        assert method == CorrectionMethod.REMOTE

    def test_zero_confidence(self):
        """Zero confidence falls below all thresholds -> REMOTE."""
        patches = self._patch_correction()
        for p in patches:
            p.start()
        try:
            text, method = dispatch(
                "",
                self._make_confidence(0.0),
            )
        finally:
            for p in patches:
                p.stop()
        assert method in (CorrectionMethod.REMOTE, CorrectionMethod.NONE)

    def test_return_type_is_tuple(self):
        """dispatch returns a tuple of (str, CorrectionMethod)."""
        result = dispatch(
            "test", self._make_confidence(0.90)
        )
        assert isinstance(result, tuple)
        assert len(result) == 2
        assert isinstance(result[0], str)
        assert isinstance(result[1], CorrectionMethod)

    def test_local_correction_applied_when_high_local_confidence(self):
        """When local correction succeeds with lconf >= 0.75, corrected text is used."""
        patches = [
            patch(
                "voice_core.src.correction.dispatcher.correct_local",
                return_value=("fixed_text", 0.85),
            ),
            patch(
                "voice_core.src.correction.dispatcher._update_hotword_weights",
            ),
        ]
        for p in patches:
            p.start()
        try:
            text, method = dispatch(
                "original", self._make_confidence(0.78)
            )
        finally:
            for p in patches:
                p.stop()
        assert text == "fixed_text"
        assert method == CorrectionMethod.LOCAL

    def test_local_correction_fallback_when_low_local_confidence(self):
        """When local correction fails (lconf < 0.75), original text is returned with LOCAL method."""
        patches = [
            patch(
                "voice_core.src.correction.dispatcher.correct_local",
                return_value=("bad_fix", 0.5),
            ),
            patch(
                "voice_core.src.correction.dispatcher._update_hotword_weights",
            ),
        ]
        for p in patches:
            p.start()
        try:
            text, method = dispatch(
                "original", self._make_confidence(0.78)
            )
        finally:
            for p in patches:
                p.stop()
        assert text == "original"
        assert method == CorrectionMethod.LOCAL

    def test_remote_correction_falls_back_to_none_on_zero_confidence(self):
        """When remote correction returns rconf=0, dispatcher returns NONE."""
        patches = [
            patch(
                "voice_core.src.correction.dispatcher.correct_remote",
                return_value=("bad", 0.0),
            ),
            patch(
                "voice_core.src.correction.dispatcher._update_hotword_weights",
            ),
        ]
        for p in patches:
            p.start()
        try:
            text, method = dispatch(
                "noisy input", self._make_confidence(0.40)
            )
        finally:
            for p in patches:
                p.stop()
        assert method == CorrectionMethod.NONE
