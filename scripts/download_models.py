#!/usr/bin/env python3
"""Download all required models for the voice assistant."""
import os
import shutil
import sys
import tarfile
import tempfile
import urllib.request
from pathlib import Path

MODELS_DIR = Path.home() / ".voice_assistant" / "models"

# ── sherpa-onnx models from HuggingFace / GitHub Releases ──────────────

SHERPA_BASE = MODELS_DIR / "sherpa-onnx"

ASR_REPO = "csukuangfj/sherpa-onnx-streaming-zipformer-bilingual-zh-en-2023-02-20"
ASR_FILES = {
    "encoder-epoch-99-avg-1.onnx": "encoder.onnx",
    "decoder-epoch-99-avg-1.onnx": "decoder.onnx",
    "joiner-epoch-99-avg-1.onnx": "joiner.onnx",
    "tokens.txt": "tokens.txt",
}

KWS_URL = "https://github.com/k2-fsa/sherpa-onnx/releases/download/kws-models/sherpa-onnx-kws-zipformer-zh-en-3M-2025-12-20.tar.bz2"
KWS_FILES = {
    # Using chunk-16 variant (320ms latency)
    "encoder-epoch-13-avg-2-chunk-16-left-64.onnx": "encoder.onnx",
    "decoder-epoch-13-avg-2-chunk-16-left-64.onnx": "decoder.onnx",
    "joiner-epoch-13-avg-2-chunk-16-left-64.onnx": "joiner.onnx",
    "tokens.txt": "tokens.txt",
    "en.phone": "en.phone",
}

VAD_URL = "https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/silero_vad.onnx"

TTS_URL = "https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/matcha-icefall-zh-baker.tar.bz2"
VOCODER_URL = "https://github.com/k2-fsa/sherpa-onnx/releases/download/vocoder-models/vocos-22khz-univ.onnx"

# ── Qwen2.5-3B GGUF from HuggingFace ───────────────────────────────────

QWEN_REPO = "bartowski/Qwen2.5-3B-Instruct-GGUF"
QWEN_FILE = "Qwen2.5-3B-Instruct-Q4_K_M.gguf"


def hf_download(repo_id: str, filename: str, dest_dir: Path) -> Path:
    from huggingface_hub import hf_hub_download

    return Path(hf_hub_download(repo_id=repo_id, filename=filename, local_dir=str(dest_dir)))


def http_download(url: str, dest: Path) -> None:
    from tqdm import tqdm

    dest.parent.mkdir(parents=True, exist_ok=True)
    print(f"  downloading {url}...")
    req = urllib.request.urlopen(url)
    total = int(req.headers.get("Content-Length", 0))
    with tqdm(total=total, unit="B", unit_scale=True, desc=dest.name) as bar:
        with open(dest, "wb") as f:
            while True:
                chunk = req.read(65536)
                if not chunk:
                    break
                f.write(chunk)
                bar.update(len(chunk))


def extract_tar(url: str, file_map: dict[str, str], dest_dir: Path, keywords_content: str = "") -> None:
    """Download and extract tar.bz2, renaming files per file_map."""
    from tqdm import tqdm

    print(f"  downloading {url}...")
    req = urllib.request.urlopen(url)
    total = int(req.headers.get("Content-Length", 0))
    tmp = tempfile.NamedTemporaryFile(suffix=".tar.bz2", delete=False)
    try:
        with tqdm(total=total, unit="B", unit_scale=True, desc="downloading") as bar:
            while True:
                chunk = req.read(65536)
                if not chunk:
                    break
                tmp.write(chunk)
                bar.update(len(chunk))
        tmp.close()

        dest_dir.mkdir(parents=True, exist_ok=True)
        with tarfile.open(tmp.name, "r:bz2") as tf:
            for member in tf.getmembers():
                src_name = os.path.basename(member.name)
                if src_name in file_map:
                    dst_name = file_map[src_name]
                    member.name = dst_name
                    tf.extract(member, str(dest_dir))
                    print(f"    extracted: {dst_name}")

        if keywords_content:
            (dest_dir / "keywords.txt").write_text(keywords_content)
            print("    wrote: keywords.txt")
    finally:
        os.unlink(tmp.name)


def download_asr() -> None:
    dest = SHERPA_BASE / "asr"
    if all((dest / d).exists() for d in ASR_FILES.values()):
        print("[asr] All files exist, skipping")
        return
    print("[asr] Downloading Zipformer bilingual zh-en (~350MB)...")
    dest.mkdir(parents=True, exist_ok=True)
    for src_name, dst_name in ASR_FILES.items():
        path = hf_download(ASR_REPO, src_name, dest)
        if path.name != dst_name:
            target = dest / dst_name
            if not target.exists():
                shutil.move(str(path), str(target))
    print("[asr] Done")


def download_kws() -> None:
    dest = SHERPA_BASE / "kws_zh"
    if all((dest / d).exists() for d in KWS_FILES.values()) and (dest / "keywords.txt").exists():
        print("[kws] All files exist, skipping")
        return
    print("[kws] Downloading Zipformer zh-en bilingual KWS 3M (~15MB)...")
    extract_tar(KWS_URL, KWS_FILES, dest, keywords_content="")
    # Generate keywords.txt using text2token (phone+ppinyin requires sentencepiece+pypinyin)
    try:
        from sherpa_onnx import text2token
        wake_words = ["大米大米", "你好助手", "小助手小助手"]
        lines = []
        for word in wake_words:
            r = text2token(
                texts=[word],
                tokens=str(dest / "tokens.txt"),
                tokens_type="phone+ppinyin",
                lexicon=str(dest / "en.phone"),
            )
            if r and r[0]:
                lines.append(" ".join(r[0]) + f" @{word}")
        if lines:
            (dest / "keywords.txt").write_text("\n".join(lines) + "\n")
            print(f"    generated: keywords.txt ({len(lines)} keywords)")
    except ImportError:
        (dest / "keywords.txt").write_text("d à m ǐ d à m ǐ @大米大米\nn ǐ h ǎo zh ù sh ǒu @你好助手\n")
        print("    wrote fallback: keywords.txt")
    print("[kws] Done")


def download_vad() -> None:
    dest = SHERPA_BASE / "vad"
    path = dest / "silero_vad.onnx"
    if path.exists():
        print("[vad] Already exists, skipping")
        return
    print("[vad] Downloading Silero VAD (~600KB)...")
    http_download(VAD_URL, path)
    print("[vad] Done")


def download_tts() -> None:
    dest = SHERPA_BASE / "tts"
    files = {"model-steps-3.onnx": "model.onnx", "tokens.txt": "tokens.txt", "lexicon.txt": "lexicon.txt"}
    vocoder_path = dest / "vocoder.onnx"
    if all((dest / d).exists() for d in files.values()) and vocoder_path.exists():
        print("[tts] All files exist, skipping")
        return
    print("[tts] Downloading Matcha-TTS zh-baker (~72MB + vocoder ~51MB)...")
    extract_tar(TTS_URL, files, dest)
    if not vocoder_path.exists():
        http_download(VOCODER_URL, vocoder_path)
    print("[tts] Done")


def download_qwen() -> None:
    dest = MODELS_DIR / "llm"
    path = dest / QWEN_FILE
    if path.exists():
        print(f"[llm] {QWEN_FILE} already exists, skipping")
        return
    print(f"[llm] Downloading Qwen2.5-3B Q4_K_M GGUF (~1.93GB)...")
    dest.mkdir(parents=True, exist_ok=True)
    hf_download(QWEN_REPO, QWEN_FILE, dest)
    print("[llm] Done")


def main() -> None:
    print("Voice Assistant Model Download")
    print(f"Target directory: {MODELS_DIR}")
    print()

    try:
        download_asr()
        download_kws()
        download_vad()
        download_tts()
        download_qwen()
    except KeyboardInterrupt:
        print("\nInterrupted. Partial downloads saved. Re-run to resume.")
        sys.exit(1)
    except Exception as e:
        print(f"\nError: {e}")
        print("Re-run the script to retry. Already-downloaded files will be skipped.")
        sys.exit(1)

    print(f"\nAll models downloaded to {MODELS_DIR}")


if __name__ == "__main__":
    main()
