"""Base exception classes for voice-core."""


class VoiceCoreError(Exception):
    """Base exception for all voice-core errors."""


class AudioDeviceError(VoiceCoreError):
    """Microphone or speaker not available."""


class ModelNotLoadedError(VoiceCoreError):
    """Required model not loaded."""


class NetworkUnavailableError(VoiceCoreError):
    """Network required but not available."""


class PluginExecutionError(VoiceCoreError):
    """Plugin execution failed or timed out."""


class PluginPermissionError(VoiceCoreError):
    """Plugin requested unauthorized permission."""


class ASRRecognitionError(VoiceCoreError):
    """ASR model failed to produce result."""


class TTSGenerationError(VoiceCoreError):
    """TTS synthesis failed."""
