from __future__ import annotations
"""Plugin permission checker: whitelist enforcement."""
import logging

ALLOWED_PERMISSIONS = {"network", "filesystem", "audio"}

logger = logging.getLogger(__name__)


def check_permissions(requested: list[str], granted: list[str]) -> bool:
    """Check if all requested permissions are in the granted whitelist."""
    for perm in requested:
        if perm not in ALLOWED_PERMISSIONS:
            logger.warning("plugin_permission_unknown", extra={"permission": perm})
            return False
        if perm not in granted:
            logger.warning("plugin_permission_denied", extra={"permission": perm})
            return False
    return True
