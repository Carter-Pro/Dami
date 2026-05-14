#!/usr/bin/env python3
"""Start the voice assistant pipeline. Entry point for `python voice_core/run.py`."""
import logging
import sys
from pathlib import Path

# Add project root to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from voice_core.src.config.logging import setup_logging
from voice_core.src.config.loader import load_config
from voice_core.src.storage.database import init_db
from voice_core.src.hotword.preset_loader import load_presets
from voice_core.src.kws.spotter import KeywordSpotter
from voice_core.src.vad.detector import VADDetector
from voice_core.src.asr.recognizer import StreamingASR
from voice_core.src.tts.synthesizer import StreamingTTS
from voice_core.src.audio.devices import get_default_input_index, get_default_output_index
from voice_core.src.audio.stream import AudioInputStream, AudioOutputStream
from voice_core.src.audio.pipeline import AudioPipeline
from voice_core.src.conversation.orchestrator import ConversationOrchestrator
from voice_core.src.correction.dispatcher import dispatch as correct
from voice_core.src.llm.intent_analyzer import analyze_intent
from voice_core.src.llm.reply_generator import generate_reply
from voice_core.src.llm.offline_handler import handle_offline
from voice_core.src.plugin.sandbox import execute_plugin
from voice_core.src.scoring.scorer import compute_confidence
from voice_core.src.conversation.summarizer import compress_history

logger = logging.getLogger("voice_assistant")


def main() -> None:
    setup_logging()
    print("Voice Assistant starting...")

    # Initialize config and data
    load_config()
    init_db()
    load_presets()

    # Load models
    print("Loading models...")
    kws = KeywordSpotter()
    kws.load()
    vad = VADDetector()
    vad.load()
    asr = StreamingASR()
    asr.load()
    tts = StreamingTTS()
    tts.load()

    if not all([kws.is_loaded, vad.is_loaded, asr.is_loaded, tts.is_loaded]):
        print("ERROR: Failed to load one or more models. Check logs.")
        sys.exit(1)

    print(f"  KWS: {'loaded' if kws.is_loaded else 'FAILED'} (wake word: {kws.wake_word})")
    print(f"  VAD: {'loaded' if vad.is_loaded else 'FAILED'}")
    print(f"  ASR: {'loaded' if asr.is_loaded else 'FAILED'}")
    print(f"  TTS: {'loaded' if tts.is_loaded else 'FAILED'}")

    # Audio devices (auto-detect defaults)
    in_idx = get_default_input_index()
    out_idx = get_default_output_index()
    print(f"  Audio input: device {in_idx}")
    print(f"  Audio output: device {out_idx}")
    audio_in = AudioInputStream(device_index=in_idx, sample_rate=16000)
    audio_out = AudioOutputStream(device_index=out_idx, sample_rate=22050)
    audio_in.open()
    audio_out.open()

    # Pipeline
    pipeline = AudioPipeline(kws, asr, tts, audio_in, audio_out)
    orchestrator = ConversationOrchestrator(kws, vad, asr, tts, pipeline)

    # Wire correction hook
    def correction_hook(text: str, confidence: float) -> str:
        scores = compute_confidence(text, confidence)
        corrected, method = correct(text, scores, tts=tts, audio_out=audio_out)
        if method.value != "none":
            logger.info("correction", extra={"method": method.value, "original": text, "corrected": corrected})
        return corrected

    orchestrator.set_correction_hook(correction_hook)

    # Wire intent hook (with plugin dispatch and history compression)
    conversation_history: list[dict[str, str]] = []

    def intent_hook(text: str) -> str:
        nonlocal conversation_history

        # Compress history if too large before sending to LLM
        compressed = compress_history(conversation_history)

        result = analyze_intent(text, compressed)
        if result is None:
            return handle_offline()

        func_call = result.get("function_call")
        if func_call:
            plugin_name = func_call["name"]
            logger.info("plugin_call", extra={"plugin": plugin_name})
            plugin_result = execute_plugin(plugin_name, {}, {}, granted_permissions=["network"])
            reply = generate_reply(text, plugin_result, compressed)
        else:
            reply = result.get("reply", "")

        # Append this turn to history
        conversation_history.append({"role": "user", "content": text})
        conversation_history.append({"role": "assistant", "content": reply})

        return reply

    orchestrator.set_intent_hook(intent_hook)

    print(f"Listening for wake word: '{kws.wake_word}'")
    print("Press Ctrl+C to stop.\n")

    try:
        orchestrator.run_loop()
    except KeyboardInterrupt:
        print("\nShutting down...")
    finally:
        audio_in.close()
        audio_out.close()


if __name__ == "__main__":
    main()
