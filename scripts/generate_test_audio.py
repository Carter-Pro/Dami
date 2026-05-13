#!/usr/bin/env python3
"""Generate test audio WAV files using TTS for E2E pipeline tests."""
import struct
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

FIXTURES_DIR = Path("tests/fixtures")
FIXTURES_DIR.mkdir(parents=True, exist_ok=True)

# ── Audio parameters ──
TTS_SR = 22050  # TTS native sample rate
TARGET_SR = 16000  # KWS/ASR input sample rate
SILENCE_MS = 500  # Silence padding before/after speech
NOISE_DB = -20  # Background noise level


def generate_silence(duration_ms: float, sr: int) -> np.ndarray:
    return np.zeros(int(sr * duration_ms / 1000), dtype=np.float32)


def generate_white_noise(duration_ms: float, sr: int, level_db: float = -20) -> np.ndarray:
    samples = int(sr * duration_ms / 1000)
    noise = np.random.randn(samples).astype(np.float32)
    rms = np.sqrt(np.mean(noise**2))
    target_rms = 10 ** (level_db / 20)
    return (noise / rms * target_rms).astype(np.float32)


def resample_16k(audio: np.ndarray, orig_sr: int) -> np.ndarray:
    """Simple linear resample to 16kHz mono int16."""
    if orig_sr == TARGET_SR:
        return audio
    ratio = TARGET_SR / orig_sr
    new_len = int(len(audio) * ratio)
    indices = np.linspace(0, len(audio) - 1, new_len)
    return np.interp(indices, np.arange(len(audio)), audio).astype(np.float32)


def float32_to_int16_bytes(audio: np.ndarray) -> bytes:
    """Convert float32 [-1, 1] audio to int16 PCM bytes."""
    audio = np.clip(audio, -1.0, 1.0)
    int16 = (audio * 32767).astype(np.int16)
    return int16.tobytes()


def save_wav(path: Path, audio: np.ndarray, sr: int) -> None:
    sf.write(str(path), audio, sr)
    size_kb = path.stat().st_size / 1024
    duration = len(audio) / sr
    print(f"  {path.name}: {duration:.1f}s, {size_kb:.0f}KB @ {sr}Hz")


def main() -> None:
    print("Loading TTS model...")
    sys.path.insert(0, str(Path.cwd()))
    from voice_core.src.tts.synthesizer import StreamingTTS

    tts = StreamingTTS()
    tts.load()
    if not tts.is_loaded:
        print("ERROR: TTS model not loaded")
        sys.exit(1)

    # ── Generate speech WAVs ──
    fixtures = [
        ("wake_dami.wav", "大米大米", "Default wake word"),
        ("wake_nihao.wav", "你好助手", "Alt wake word"),
        ("wake_xiaoai.wav", "小助手小助手", "Second alt wake word"),
        ("no_wake_weather.wav", "今天天气怎么样", "Non-wake: weather query"),
        ("no_wake_chat.wav", "帮我查一下明天的日程", "Non-wake: schedule query"),
        ("command_weather.wav", "今天天气怎么样", "Post-wake command"),
        ("command_translate.wav", "帮我把这段翻译成英文", "Post-wake translate cmd"),
    ]

    print("Generating speech fixtures...")
    for filename, text, description in fixtures:
        path = FIXTURES_DIR / filename
        if path.exists():
            print(f"  skip: {filename} (exists)")
            continue
        print(f"  {filename}: \"{text}\" — {description}")
        chunks = tts.synthesize(text)
        if not chunks:
            print(f"    WARNING: TTS returned empty for '{text}'")
            continue
        # Concatenate all float32 chunks
        all_samples = np.concatenate([np.frombuffer(c, dtype=np.float32) for c in chunks])
        # Add silence padding
        silence = generate_silence(SILENCE_MS, TTS_SR)
        padded = np.concatenate([silence, all_samples, silence])
        save_wav(path, padded, TTS_SR)

    # ── Generate noise fixtures ──
    noise_path = FIXTURES_DIR / "background_noise.wav"
    if not noise_path.exists():
        print(f"  background_noise.wav: white noise at {NOISE_DB}dB")
        noise = generate_white_noise(5000, TTS_SR, NOISE_DB)  # 5 seconds
        save_wav(noise_path, noise, TTS_SR)

    mixed_path = FIXTURES_DIR / "mixed_wake_noise.wav"
    if not mixed_path.exists():
        print("  mixed_wake_noise.wav: wake word + background noise")
        wake_chunks = tts.synthesize("大米大米")
        wake_audio = np.concatenate([np.frombuffer(c, dtype=np.float32) for c in wake_chunks])
        noise = generate_white_noise(len(wake_audio) / TTS_SR * 1000 + SILENCE_MS * 2, TTS_SR, NOISE_DB)
        silence = generate_silence(SILENCE_MS, TTS_SR)
        wake_padded = np.concatenate([silence, wake_audio, silence])
        # Ensure same length
        min_len = min(len(wake_padded), len(noise))
        mixed = (wake_padded[:min_len] * 0.7 + noise[:min_len] * 0.3).astype(np.float32)
        save_wav(mixed_path, mixed, TTS_SR)

    print(f"\nAll fixtures in {FIXTURES_DIR}/")
    print(f"Total: {len(list(FIXTURES_DIR.glob('*.wav')))} files")


if __name__ == "__main__":
    main()
