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
from voice_core.src.conversation.hooks import (
    correction_hook_factory,
    intent_hook_factory,
    _parse_function_args,
    _sanitize_tts_reply,
)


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
            "voice_core.src.plugin.loader.list_available",
            return_value=["weather"],
        ), patch(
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

    def test_plugin_dispatch_passes_parsed_arguments(self):
        """Verify function_call arguments are parsed and passed to execute_plugin."""
        with patch(
            "voice_core.src.llm.intent_analyzer.analyze_intent",
            return_value={"function_call": {"name": "weather", "arguments": '{"city": "杭州"}'}},
        ), patch(
            "voice_core.src.plugin.sandbox.execute_plugin",
            return_value={"status": "done", "result": {"city": "杭州"}},
        ) as mock_plugin, patch(
            "voice_core.src.llm.reply_generator.generate_reply",
            return_value="杭州今天晴朗",
        ):
            hook = intent_hook_factory()
            reply = hook("杭州天气")
        # Verify args were parsed and passed
        call_args = mock_plugin.call_args
        assert call_args is not None
        passed_args = call_args[0][1]  # second positional arg = args dict
        assert passed_args == {"city": "杭州"}
        assert reply == "杭州今天晴朗"

    def test_plugin_name_not_found_falls_back(self):
        """When function_call name has no matching plugin, use llm reply fallback."""
        with patch(
            "voice_core.src.plugin.loader.list_available",
            return_value=["weather"],
        ), patch(
            "voice_core.src.llm.intent_analyzer.analyze_intent",
            return_value={"reply": "", "function_call": {"name": "nonexistent_plugin"}},
        ), patch(
            "voice_core.src.llm.reply_generator.generate_reply",
            return_value="抱歉，该功能不可用",
        ) as mock_reply:
            hook = intent_hook_factory()
            reply = hook("测试")
        mock_reply.assert_called_once()
        assert reply == "抱歉，该功能不可用"

    def test_reply_sanitization_rejects_json_content(self):
        """When analyze_intent returns JSON-looking content without function_call,
        the content is sanitised before reaching TTS."""
        json_content = '{"name": "get_current_weather", "arguments": {"location": "杭州"}}'
        with patch(
            "voice_core.src.llm.intent_analyzer.analyze_intent",
            return_value={"reply": json_content},
        ):
            hook = intent_hook_factory()
            reply = hook("今天天气怎么样")
        # JSON content should be replaced with a Chinese fallback
        assert "抱歉" in reply
        assert "{" not in reply

    def test_plugin_dispatch_passes_dict_args(self):
        """Verify dict arguments are passed through without parsing."""
        with patch(
            "voice_core.src.llm.intent_analyzer.analyze_intent",
            return_value={"function_call": {"name": "weather", "arguments": {"city": "北京"}}},
        ), patch(
            "voice_core.src.plugin.sandbox.execute_plugin",
            return_value={"status": "done", "result": {}},
        ) as mock_plugin, patch(
            "voice_core.src.llm.reply_generator.generate_reply",
            return_value="北京天气",
        ):
            hook = intent_hook_factory()
            reply = hook("北京天气")
        call_args = mock_plugin.call_args
        assert call_args[0][1] == {"city": "北京"}
        assert reply == "北京天气"


class TestParseFunctionArgs:
    """Tests for _parse_function_args helper."""

    def test_parses_json_string(self):
        result = _parse_function_args('{"city": "杭州", "period": "today"}')
        assert result == {"city": "杭州", "period": "today"}

    def test_passes_dict_through(self):
        result = _parse_function_args({"city": "北京"})
        assert result == {"city": "北京"}

    def test_returns_empty_for_invalid_json(self):
        result = _parse_function_args("not json")
        assert result == {}

    def test_returns_empty_for_list(self):
        result = _parse_function_args([1, 2, 3])
        assert result == {}

    def test_returns_empty_for_none(self):
        result = _parse_function_args(None)
        assert result == {}

    def test_returns_empty_for_empty_string(self):
        result = _parse_function_args("")
        assert result == {}


class TestSanitizeTtsReply:
    """Tests for _sanitize_tts_reply helper."""

    def test_passes_chinese_text(self):
        result = _sanitize_tts_reply("今天天气很好，适合出门散步。")
        assert result == "今天天气很好，适合出门散步。"

    def test_rejects_json_object(self):
        result = _sanitize_tts_reply('{"name": "weather", "arguments": {}}')
        assert "抱歉" in result
        assert "{" not in result

    def test_rejects_code_block(self):
        result = _sanitize_tts_reply("```json\n{}\n```")
        assert "抱歉" in result
        assert "```" not in result

    def test_returns_fallback_for_empty_string(self):
        result = _sanitize_tts_reply("")
        assert "抱歉" in result

    def test_returns_fallback_for_whitespace_only(self):
        result = _sanitize_tts_reply("   ")
        assert "抱歉" in result

    def test_passes_chinese_with_punctuation(self):
        result = _sanitize_tts_reply("杭州今天晴朗，温度22°C，湿度45%。")
        assert "杭州" in result
        assert "°C" in result
