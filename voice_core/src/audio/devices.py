from __future__ import annotations
"""Audio device enumeration, selection, and hotplug detection."""
import logging
from dataclasses import dataclass
from typing import Any

logger = logging.getLogger(__name__)


@dataclass
class AudioDevice:
    index: int
    name: str
    sample_rate: int
    channels: int

    @classmethod
    def from_index(cls, idx: int, is_input: bool = True) -> "AudioDevice":
        import sounddevice as sd

        try:
            info = sd.query_devices(idx)
        except Exception as e:
            logger.warning("query_device_failed", extra={"index": idx, "error": str(e)})
            return cls(index=idx, name=f"Device {idx}", sample_rate=16000, channels=1)
        return cls(
            index=idx,
            name=info.get("name", f"Device {idx}"),
            sample_rate=int(info.get("default_samplerate", 16000)),
            channels=min(int(info.get("max_input_channels" if is_input else "max_output_channels", 1)), 2),
        )


def enumerate_inputs() -> list[AudioDevice]:
    try:
        import sounddevice as sd
        devices = []
        for idx, dev in enumerate(sd.query_devices()):
            if dev.get("max_input_channels", 0) > 0:
                devices.append(AudioDevice.from_index(idx, is_input=True))
        return devices
    except Exception as e:
        logger.warning("enumerate_inputs_failed", extra={"error": str(e)})
        return [AudioDevice(index=0, name="Default Input", sample_rate=16000, channels=1)]


def enumerate_outputs() -> list[AudioDevice]:
    try:
        import sounddevice as sd
        devices = []
        for idx, dev in enumerate(sd.query_devices()):
            if dev.get("max_output_channels", 0) > 0:
                devices.append(AudioDevice.from_index(idx, is_input=False))
        return devices
    except Exception as e:
        logger.warning("enumerate_outputs_failed", extra={"error": str(e)})
        return [AudioDevice(index=0, name="Default Output", sample_rate=22050, channels=1)]


def get_default_input_index() -> int:
    try:
        import sounddevice as sd
        return sd.default.device[0] or 0
    except Exception as e:
        logger.warning("default_input_failed", extra={"error": str(e)})
        return 0


def get_default_output_index() -> int:
    try:
        import sounddevice as sd
        return sd.default.device[1] or 0
    except Exception as e:
        logger.warning("default_output_failed", extra={"error": str(e)})
        return 0


def detect_hotplug() -> dict[str, bool]:
    """Check if current device list differs from last known. Returns changed flag.

    Caches the last known device list on first call and compares on subsequent calls.
    Note: this is a polling-based approach. For production, consider using IOKit
    notifications via pyobjc-framework-CoreAudio for real-time hotplug detection.
    """
    current_inputs = [(d.index, d.name) for d in enumerate_inputs()]
    current_outputs = [(d.index, d.name) for d in enumerate_outputs()]

    cache_attr = "__hotplug_cache"
    if not hasattr(detect_hotplug, cache_attr):
        setattr(detect_hotplug, cache_attr, (current_inputs, current_outputs))
        return {"input_changed": False, "output_changed": False}

    cached_inputs, cached_outputs = getattr(detect_hotplug, cache_attr)
    setattr(detect_hotplug, cache_attr, (current_inputs, current_outputs))

    return {
        "input_changed": current_inputs != cached_inputs,
        "output_changed": current_outputs != cached_outputs,
    }
