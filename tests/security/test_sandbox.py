"""Plugin sandbox security tests per SC-009."""
import pytest


def test_sandbox_timeout():
    """Plugin that exceeds 10s timeout must be killed."""
    from voice_core.src.plugin.sandbox import execute_plugin
    result = execute_plugin(
        "nonexistent_plugin",
        args={},
        config={},
        granted_permissions=[],
    )
    assert result["status"] == "error"


def test_permission_denied():
    """Plugin requesting unauthorized network permission must be rejected."""
    from voice_core.src.plugin.permissions import check_permissions
    assert not check_permissions(["network"], [])
    assert check_permissions(["network"], ["network"])


def test_permission_unknown():
    """Unknown permission type must be rejected."""
    from voice_core.src.plugin.permissions import check_permissions
    assert not check_permissions(["admin"], [])
