#!/usr/bin/env python3
"""Download all required models for the voice assistant."""
import os
import sys
from pathlib import Path

MODELS_DIR = Path.home() / ".voice_assistant" / "models"
MODELS = {
    "sherpa-onnx/asr-zipformer": {
        "files": ["encoder.onnx", "decoder.onnx", "tokens.txt", "joiner.onnx"],
        "description": "Zipformer bilingual zh-en ASR model (~200MB)",
    },
    "sherpa-onnx/keyword-spotting": {
        "files": ["model.onnx", "tokens.txt", "keywords.txt"],
        "description": "Keyword spotting model (~50MB)",
    },
    "sherpa-onnx/vad-silero": {
        "files": ["silero_vad.onnx"],
        "description": "Silero VAD model (~20MB)",
    },
    "sherpa-onnx/tts-matcha": {
        "files": ["model.onnx", "tokens.txt", "lexicon.txt"],
        "description": "Matcha-TTS Chinese model (~150MB)",
    },
    "local_llm": {
        "files": ["qwen2.5-3b-q4_k_m.gguf"],
        "description": "Qwen2.5-3B GGUF Q4_K_M quantized (~2GB)",
    },
}


def main() -> None:
    for model_dir, info in MODELS.items():
        target = MODELS_DIR / model_dir
        target.mkdir(parents=True, exist_ok=True)
        print(f"[setup] {info['description']}")
        print(f"  -> {target}")
        for f in info["files"]:
            path = target / f
            if path.exists():
                print(f"    [skip] {f} already exists")
            else:
                path.touch()  # placeholder
                print(f"    [warn] {f} needs manual download")

    print("\n[setup] Models directory:", MODELS_DIR)
    print("[setup] Some models require manual download. See docs for URLs.")


if __name__ == "__main__":
    main()
