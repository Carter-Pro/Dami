"""Structured JSON logging across all Python services."""
import json
import logging
import sys
import time as time_module
from datetime import datetime, timezone

# Standard LogRecord attributes — anything injected via extra= will NOT be in this set.
_STANDARD_RECORD_KEYS = frozenset({
    "args", "asctime", "created", "exc_info", "exc_text",
    "filename", "funcName", "levelname", "levelno", "lineno",
    "module", "msecs", "msg", "message", "name", "pathname",
    "process", "processName", "relativeCreated", "stack_info",
    "thread", "threadName",
})


class JSONFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        entry: dict = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "name": record.name,
            "msg": record.getMessage(),
        }
        # Capture extra= kwargs injected by standard logging.Logger methods
        for key, value in record.__dict__.items():
            if key not in _STANDARD_RECORD_KEYS:
                entry[key] = value
        # Backward-compat: explicit record.extra_args overrides auto-extracted keys
        if hasattr(record, "extra_args"):
            entry.update(getattr(record, "extra_args"))
        if record.exc_info and record.exc_info[1]:
            entry["exc"] = str(record.exc_info[1])
        return json.dumps(entry, ensure_ascii=False, default=str)


def setup_root_logger(level: int = logging.INFO) -> None:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JSONFormatter())
    root = logging.getLogger()
    root.setLevel(level)
    root.handlers = [handler]
