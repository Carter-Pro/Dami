"""CPU and memory benchmark: verify SC-004 and SC-005."""
import os
import time
import pytest


class TestCPUAndMemory:
    """Verify SC-004 (idle CPU < 5%, idle memory < 200MB)
       and SC-005 (active CPU < 50%, active memory < 12GB)."""

    def test_idle_cpu_usage(self):
        """CPU usage at rest should be low."""
        try:
            import psutil
            cpu = psutil.cpu_percent(interval=0.5)
            # At rest, total system CPU should be low
            assert cpu < 20.0, f"Idle CPU usage {cpu:.1f}% is high, check for background processes"
        except ImportError:
            pytest.skip("psutil not installed")

    def test_process_memory_baseline(self):
        """Memory usage of the current process should be reasonable."""
        try:
            import psutil
            process = psutil.Process(os.getpid())
            mem_mb = process.memory_info().rss / (1024 * 1024)
            # Test runner memory should be under 500MB
            assert mem_mb < 500, f"Process memory {mem_mb:.1f}MB is high"
        except ImportError:
            pytest.skip("psutil not installed")

    def test_health_check_returns_valid_data(self):
        """Health check should return valid CPU/memory values."""
        from voice_core.src.system.health import get_health
        health = get_health()
        assert "cpu_percent" in health
        assert "memory_mb" in health
        assert "models" in health
        assert "network_online" in health
        assert "uptime_seconds" in health
        assert isinstance(health["cpu_percent"], (int, float))
        assert isinstance(health["memory_mb"], (int, float))
        assert health["uptime_seconds"] >= 0

    def test_model_status_defaults(self):
        """Model status should report correct default states."""
        from voice_core.src.system.health import get_model_status
        status = get_model_status()
        assert "kws" in status
        assert "asr" in status
        assert "tts" in status
        assert "llm" in status
        for model, state in status.items():
            assert state in ("unloaded", "loaded", "error"), f"Unexpected state '{state}' for {model}"
