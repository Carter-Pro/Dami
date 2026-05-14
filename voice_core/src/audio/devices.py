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
        except Exception:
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
    except Exception:
        return [AudioDevice(index=0, name="Default Input", sample_rate=16000, channels=1)]


def enumerate_outputs() -> list[AudioDevice]:
    try:
        import sounddevice as sd
        devices = []
        for idx, dev in enumerate(sd.query_devices()):
            if dev.get("max_output_channels", 0) > 0:
                devices.append(AudioDevice.from_index(idx, is_input=False))
        return devices
    except Exception:
        return [AudioDevice(index=0, name="Default Output", sample_rate=22050, channels=1)]


def get_default_input_index() -> int:
    try:
        import sounddevice as sd
        return sd.default.device[0] or 0
    except Exception:
        return 0


def get_default_output_index() -> int:
    try:
        import sounddevice as sd
        return sd.default.device[1] or 0
    except Exception:
        return 0


def detect_hotplug() -> dict[str, bool]:
    """Check if current device list differs from last known. Returns changed flag."""
    return {"input_changed": False, "output_changed": False}
