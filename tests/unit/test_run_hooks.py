"""Unit tests for conversation hook factories (extracted from run.py).

Tests correction_hook_factory and intent_hook_factory with mocked
dependencies to verify correct wiring behavior.

IMPORTANT: Factory functions use lazy imports (from X import Y inside
function body). They must be called INSIDE patch() blocks so the mock
is in effect BEFORE the import statement executes.
"""
from unittest.mock import patch

import pytest

from voice_core.src.correction.dispatcher import CorrectionMethod
from voice_core.src.conversation.hooks import correction_hook_factory, intent_hook_factory


class TestCorrectionHookFactory:

    def test_returns_callable(self):
        hook = correction_hook_factory()
        assert callable(hook)

    def test_calls_compute_confidence_and_dispatch(self):
        with patch(
            "voice_core.src.scoring.scorer.compute_confidence",
            return_value={"total": 0.90},
        ) as mock_score, patch(
            "voice_core.src.correction.dispatcher.dispatch",
            return_value=("corrected text", CorrectionMethod.LOCAL),
        ) as mock_correct:
            hook = correction_hook_factory()
            result = hook("test text", 0.85)

        mock_score.assert_called_once_with("test text", 0.85)
        mock_correct.assert_called_once()
        assert result == "corrected text"

    def test_dispatch_high_confidence_no_correction(self):
        with patch(
            "voice_core.src.scoring.scorer.compute_confidence",
            return_value={"total": 0.95},
        ), patch(
            "voice_core.src.correction.dispatcher.dispatch",
            return_value=("original text", CorrectionMethod.NONE),
        ):
            hook = correction_hook_factory()
            result = hook("original text", 0.92)
        assert result == "original text"

    def test_dispatch_low_confidence_returns_corrected(self):
        with patch(
            "voice_core.src.scoring.scorer.compute_confidence",
            return_value={"total": 0.60},
        ), patch(
            "voice_core.src.correction.dispatcher.dispatch",
            return_value=("fixed text", CorrectionMethod.LOCAL),
        ):
            hook = correction_hook_factory()
            result = hook("broken text", 0.55)
        assert result == "fixed text"

    def test_passes_tts_and_audio_out_to_dispatch(self):
        mock_tts = object()
        mock_audio_out = object()

        with patch(
            "voice_core.src.scoring.scorer.compute_confidence",
            return_value={"total": 0.70},
        ), patch(
            "voice_core.src.correction.dispatcher.dispatch",
            return_value=("text", CorrectionMethod.USER_CONFIRM),
        ) as mock_correct:
            hook = correction_hook_factory(tts=mock_tts, audio_out=mock_audio_out)
            hook("text", 0.65)

        call_kwargs = mock_correct.call_args.kwargs
        assert call_kwargs.get("tts") == mock_tts
        assert call_kwargs.get("audio_out") == mock_audio_out

    def test_factory_without_args_works(self):
        with patch(
            "voice_core.src.scoring.scorer.compute_confidence",
            return_value={"total": 0.90},
        ), patch(
            "voice_core.src.correction.dispatcher.dispatch",
            return_value=("text", CorrectionMethod.NONE),
        ):
            hook = correction_hook_factory()
            result = hook("text", 0.88)
        assert result == "text"


class TestIntentHookFactory:

    def test_returns_callable(self):
        hook = intent_hook_factory()
        assert callable(hook)

    def test_calls_analyze_intent_with_text_and_history(self):
        existing_history = [{"role": "user", "content": "你好"}]

        with patch(
            "voice_core.src.conversation.summarizer.compress_history",
            return_value=[{"role": "user", "content": "你好"}],
        ) as mock_compress, patch(
            "voice_core.src.llm.intent_analyzer.analyze_intent",
            return_value={"reply": "你好！"},
        ) as mock_analyze:
            hook = intent_hook_factory(conversation_history=existing_history)
            reply = hook("你好呀")

        mock_compress.assert_called_once()
        mock_analyze.assert_called_once()
        assert reply == "你好！"

    def test_offline_handler_when_no_result(self):
        with patch(
            "voice_core.src.llm.intent_analyzer.analyze_intent",
            return_value=None,
        ), patch(
            "voice_core.src.llm.offline_handler.handle_offline",
            return_value="离线回复",
        ) as mock_offline:
            hook = intent_hook_factory()
            reply = hook("test")
        mock_offline.assert_called_once()
        assert reply == "离线回复"

    def test_plugin_dispatch_when_function_call(self):
        with patch(
            "voice_core.src.llm.intent_analyzer.analyze_intent",
            return_value={"function_call": {"name": "weather"}},
        ), patch(
            "voice_core.src.plugin.sandbox.execute_plugin",
            return_value={"temperature": 25},
        ) as mock_plugin, patch(
            "voice_core.src.llm.reply_generator.generate_reply",
            return_value="今天25度",
        ) as mock_reply:
            hook = intent_hook_factory()
            reply = hook("今天天气")
        mock_plugin.assert_called_once()
        mock_reply.assert_called_once()
        assert reply == "今天25度"

    def test_appends_to_conversation_history(self):
        history = []
        replies = ["回答1", "回答2"]
        call_idx = [0]

        def mock_analyze(text, history_arg):
            idx = call_idx[0]
            call_idx[0] += 1
            return {"reply": replies[idx]}

        with patch(
            "voice_core.src.llm.intent_analyzer.analyze_intent",
            mock_analyze,
        ):
            hook = intent_hook_factory(conversation_history=history)
            hook("问题1")
            hook("问题2")

        assert len(history) == 4
        assert history[0] == {"role": "user", "content": "问题1"}
        assert history[1] == {"role": "assistant", "content": "回答1"}
        assert history[2] == {"role": "user", "content": "问题2"}
        assert history[3] == {"role": "assistant", "content": "回答2"}

    def test_default_history_created_when_none_provided(self):
        with patch(
            "voice_core.src.llm.intent_analyzer.analyze_intent",
            return_value={"reply": "回答"},
        ):
            hook = intent_hook_factory()
            reply = hook("问题")
        assert reply == "回答"

    def test_compress_history_is_called_before_analyze(self):
        call_order = []
        existing_history = [
            {"role": "user", "content": "消息1"},
            {"role": "assistant", "content": "回复1"},
        ]

        def record_compress(h):
            call_order.append("compress")
            return h

        def record_analyze(text, history):
            call_order.append("analyze")
            return {"reply": "回复"}

        with patch(
            "voice_core.src.conversation.summarizer.compress_history",
            record_compress,
        ), patch(
            "voice_core.src.llm.intent_analyzer.analyze_intent",
            record_analyze,
        ):
            hook = intent_hook_factory(conversation_history=existing_history)
            hook("消息2")

        assert call_order == ["compress", "analyze"], \
            f"Expected compress before analyze, got {call_order}"
