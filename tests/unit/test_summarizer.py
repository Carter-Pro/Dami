"""Unit tests for conversation history summarizer."""
import pytest
from voice_core.src.conversation.summarizer import compress_history, DEFAULT_MAX_TURNS


class TestCompressHistory:
    def test_short_history_not_compressed(self):
        """History under max_turns should be returned as-is."""
        history = [
            {"role": "user", "content": "你好"},
            {"role": "assistant", "content": "你好，有什么可以帮助你的？"},
            {"role": "user", "content": "天气怎么样"},
            {"role": "assistant", "content": "今天晴天，22度"},
        ]
        result = compress_history(history, max_turns=5)
        assert result == history

    def test_exact_limit_not_compressed(self):
        """History exactly at max_turns * 2 should not be compressed."""
        history = [{"role": "user", "content": f"msg{i}"} for i in range(DEFAULT_MAX_TURNS * 2)]
        result = compress_history(history)
        assert len(result) == len(history)

    def test_over_limit_generates_compression(self):
        """History exceeding limit should be compressed with summary."""
        # Create 30 messages (15 turns), max is 3 turns = 6 messages
        history = []
        for i in range(15):
            history.append({"role": "user", "content": f"user message {i}"})
            history.append({"role": "assistant", "content": f"assistant reply {i}"})

        result = compress_history(history, max_turns=3)

        # Should have summary + some recent messages
        assert len(result) < len(history)
        # First message should be the summary system prompt
        assert result[0]["role"] == "system"
        assert "之前的对话摘要" in result[0]["content"]

    def test_empty_history(self):
        result = compress_history([], max_turns=5)
        assert result == []

    def test_single_turn(self):
        history = [
            {"role": "user", "content": "测试"},
            {"role": "assistant", "content": "收到"},
        ]
        result = compress_history(history, max_turns=2)
        assert result == history

    def test_preserves_role_structure(self):
        history = [
            {"role": "user", "content": f"msg{i}"} for i in range(30)
        ]
        result = compress_history(history, max_turns=5)
        # All messages should have valid roles
        for msg in result:
            assert msg["role"] in ("user", "assistant", "system")
            assert "content" in msg

    def test_compression_reduces_size(self):
        """Compressed history should be smaller than original."""
        history = [{"role": "user", "content": f"msg{i}"} for i in range(100)]
        result = compress_history(history, max_turns=5)
        assert len(result) < len(history)
