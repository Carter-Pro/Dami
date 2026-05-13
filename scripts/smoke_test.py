#!/usr/bin/env python3
"""Manual smoke test — verify all models load and pipeline initializes.

Run: source .venv/bin/activate && python scripts/smoke_test.py

For real microphone test, use voice_core/run.py instead.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))


def main() -> None:
    from voice_core.src.kws.spotter import KeywordSpotter
    from voice_core.src.vad.detector import VADDetector
    from voice_core.src.asr.recognizer import StreamingASR
    from voice_core.src.tts.synthesizer import StreamingTTS
    from voice_core.src.storage.database import init_db
    from voice_core.src.hotword.preset_loader import load_presets
    from voice_core.src.system.health import get_health

    print("=== Voice Assistant Smoke Test ===\n")

    # Health
    h = get_health()
    print(f"System: CPU={h['cpu_percent']}%, Mem={h['memory_mb']:.0f}MB, Net={'on' if h['network_online'] else 'off'}")

    # DB
    init_db()
    print("DB: initialized")

    # Hotwords
    added = load_presets()
    print(f"Hotwords: {added} presets loaded")

    # Models
    checks = []
    for name, cls in [("KWS", KeywordSpotter), ("VAD", VADDetector), ("ASR", StreamingASR), ("TTS", StreamingTTS)]:
        obj = cls()
        obj.load()
        status = "PASS" if obj.is_loaded else "FAIL"
        checks.append(status)
        print(f"  {name}: {status} (wake_word={getattr(obj, 'wake_word', 'N/A')})")

    all_pass = all(c == "PASS" for c in checks)
    print(f"\nResult: {'ALL PASS' if all_pass else 'SOME FAILED'}")

    if all_pass:
        print("\nReady for microphone test:")
        print("  source .venv/bin/activate && python voice_core/run.py")
        print("  Speak '大米大米' → wait for feedback → speak command")


if __name__ == "__main__":
    main()
