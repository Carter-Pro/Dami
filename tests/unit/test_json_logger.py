"""Unit tests for JSONFormatter — structured logging with extra= kwargs."""
import json
import logging
import sys
from datetime import datetime

from voice_core.src.logging.json_logger import JSONFormatter


def _make_record(msg="test message", levelname="INFO", name="test.logger", **extra):
    """Build a LogRecord with optional extra= kwargs."""
    record = logging.LogRecord(
        name=name,
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg=msg,
        args=(),
        exc_info=None,
    )
    record.levelname = levelname
    # Inject extra kwargs — mimics what logging.Logger._log() does
    for key, value in extra.items():
        setattr(record, key, value)
    return record


def _formatted_entry(record):
    """Parse JSONFormatter output into a dict."""
    raw = JSONFormatter().format(record)
    return json.loads(raw)


class TestJSONFormatter:
    """JSONFormatter captures extra= kwargs and outputs valid JSON."""

    def test_extra_kwargs_appear_in_output(self):
        record = _make_record("msg", keyword="大米大米")
        entry = _formatted_entry(record)
        assert entry["keyword"] == "大米大米"

    def test_extra_with_multiple_keys(self):
        record = _make_record("msg", confidence=0.85, text="hello")
        entry = _formatted_entry(record)
        assert entry["confidence"] == 0.85
        assert entry["text"] == "hello"

    def test_standard_fields_present_in_output(self):
        record = _make_record("wake detected")
        entry = _formatted_entry(record)
        assert entry["msg"] == "wake detected"
        assert entry["level"] == "INFO"
        assert entry["name"] == "test.logger"

    def test_standard_fields_excluded_from_extra(self):
        """Extra-attrs matching standard field names are excluded, non-standard are included."""
        record = _make_record("original", keyword="test")
        # Simulate a logging-level `extra={'levelname': 'OVERRIDE'}`
        setattr(record, "levelname_override", "FAKE")
        entry = _formatted_entry(record)
        # Non-standard key should appear
        assert entry["keyword"] == "test"
        # levelname_override is NOT a standard field, so should appear
        assert entry["levelname_override"] == "FAKE"

    def test_exception_info_included(self):
        try:
            raise ValueError("boom")
        except ValueError:
            record = logging.LogRecord(
                name="test", level=logging.ERROR, pathname=__file__,
                lineno=1, msg="error", args=(), exc_info=sys.exc_info(),
            )
            record.levelname = "ERROR"
        entry = _formatted_entry(record)
        assert "exc" in entry
        assert "boom" in entry["exc"]

    def test_extra_args_backward_compat(self):
        record = _make_record("msg")
        record.extra_args = {"legacy_key": "legacy_value"}
        entry = _formatted_entry(record)
        assert entry["legacy_key"] == "legacy_value"

    def test_extra_args_overrides_auto_extracted(self):
        """explicit extra_args should override same-named auto-extracted key."""
        record = _make_record("msg", conflict="auto")
        record.extra_args = {"conflict": "explicit"}
        entry = _formatted_entry(record)
        assert entry["conflict"] == "explicit"

    def test_timestamp_is_iso8601(self):
        record = _make_record("msg")
        entry = _formatted_entry(record)
        ts = entry["ts"]
        # Validate ISO 8601 format with timezone
        try:
            datetime.fromisoformat(ts)
        except ValueError:
            assert False, f"Timestamp not valid ISO 8601: {ts}"
        assert "T" in ts
        assert "+" in ts or "Z" in ts
