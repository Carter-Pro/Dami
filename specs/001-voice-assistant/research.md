# Research: Mac Mini 智慧语音助手

**Created**: 2026-05-13 | **Plan**: [plan.md](plan.md)

## 1. sherpa-onnx Integration

**Decision**: Use sherpa-onnx Python bindings (`sherpa-onnx>=1.10`) with streaming API for ASR and TTS. KWS uses built-in keyword spotter; VAD uses Silero VAD model bundled with sherpa-onnx.

**Rationale**:
- Python package available via pip, no C++ compilation needed
- Streaming ASR supports `OnlineRecognizer` with `create_stream()` for per-chunk decoding
- Streaming TTS supports `OfflineTts` with chunked audio output
- All four components (KWS, VAD, ASR, TTS) under one library → single dependency
- Zipformer bilingual model (zh-en) matches spec language requirements
- Matcha-TTS supports Chinese voice synthesis with multi-speaker

**Alternatives considered**:
- Whisper.cpp (openai-whisper): Good accuracy but no streaming ASR, no KWS, no TTS. Would need 3+ separate libraries.
- Coqui TTS: Excellent TTS quality but no ASR/KWS, heavier dependency footprint.
- Vosk: Solid streaming ASR but model quality below Zipformer for Chinese.

**Key integration points**:
- ASR: `sherpa_onnx.OnlineRecognizer` with Zipformer encoder/decoder ONNX files
- TTS: `sherpa_onnx.OfflineTts` with Matcha-TTS model, chunked output via callback
- KWS: `sherpa_onnx.KeywordSpotter` with configurable wake word
- VAD: `sherpa_onnx.VoiceActivityDetector` with Silero model

## 2. Local LLM (llama.cpp) Setup

**Decision**: Run llama.cpp as a subprocess HTTP server (`llama-server`), bind to `localhost:8000`. Use Qwen2.5-3B Q4_K_M quantized GGUF. Temperature 0.3 for correction, 0.7 for offline fallback.

**Rationale**:
- llama-server provides OpenAI-compatible `/v1/chat/completions` endpoint
- Subprocess isolation: crash doesn't take down voice-core
- Qwen2.5-3B is the best Chinese-optimized model under 3B params
- Q4_K_M quantization balances quality (~4.5 perplexity) with 2-2.5GB memory
- M4 Neural Engine acceleration via Metal (llama.cpp supports MPS backend)

**Alternatives considered**:
- Ollama: Easier setup but less control over model path and quantization. Extra daemon.
- vLLM: Production-grade but designed for GPU servers, overkill for single-user local.
- Direct llama-cpp-python: In-process loading simpler but blocks on inference, worse for responsiveness.

**Memory budget**: 2.5GB for Qwen2.5-3B Q4_K_M, leaving ~9.5GB for ASR/TTS/VAD models (~450MB combined) and system.

## 3. Remote LLM (Deepseek API) Integration

**Decision**: Use Deepseek Chat API (`deepseek-chat`) via OpenAI-compatible SDK. Function calling for plugin dispatch. 1M context window for full conversation history. Temperature 0.7, max_tokens 500.

**Rationale**:
- Deepseek API is OpenAI-compatible → standard `openai` Python package works
- 1M context eliminates need for aggressive context window management
- Function calling natively supports plugin dispatch pattern
- Chinese-optimized model, better Chinese intent understanding than GPT-4o
- Affordable pricing for single-user usage

**Fallback**: When API unreachable, voice prompt "网络不可用，请稍后重试" per FR-025.

**Key patterns**:
- System prompt includes available plugin function signatures
- Conversation history passed as full message array
- Function call response parsed to determine plugin + args

## 4. Plugin System (MCP-Compatible)

**Decision**: Custom lightweight plugin protocol compatible with MCP concepts. Each plugin is a directory with `plugin.yml` (manifest) and `run.py` (entry point). Execute in subprocess with `chroot`-style filesystem restriction and network permission flag.

**Rationale**:
- Full MCP (Model Context Protocol) server is designed for remote tool use, overkill for local plugins
- MCP-compatible manifest format ensures ecosystem compatibility
- Subprocess sandboxing with timeout + memory limit is sufficient for single-user trust model
- Docker/VM isolation excessive for macOS desktop app

**Plugin manifest format**:
```yaml
name: weather
version: "1.0"
description: "查询天气信息"
permissions:
  - network
entrypoint: run.py
config:
  api_key: "${WEATHER_API_KEY}"
```

**Sandboxing**: `subprocess.run()` with `timeout=10`, `memory_limit=256MB` (via `resource.setrlimit`). Permission whitelist checked before execution.

## 5. RSS Hotword Collection

**Decision**: Use RSSHub public instances for trending sources (weibo/zhihu/douyin). Fetch via `httpx` async client. Extract keywords with `jieba` + TF-IDF. Run on a schedule via `asyncio` tasks.

**Rationale**:
- RSSHub already has routes for all required Chinese trending sources
- Self-host RSSHub if public instances rate-limit
- jieba is the standard Chinese tokenization library, lightweight and accurate
- Deepseek summary pass every 2 hours filters noise

**Sources**:
- Weibo: `https://rsshub.app/weibo/search/hot`
- Zhihu: `https://rsshub.app/zhihu/hot`
- Douyin: `https://rsshub.app/douyin/rank/hot`

**Fallback**: RSSHub failure logged, collection skipped, next cycle retries. No impact on core voice features.

## 6. Electron macOS Menu Bar App

**Decision**: Electron app with a tray icon only (no main window). Tray icon shows status (idle/listening/speaking/error). Click opens Dashboard in default browser. Right-click shows quick actions menu.

**Rationale**:
- Electron's `Tray` API is well-supported on macOS
- No BrowserWindow needed → minimal memory footprint (~50MB idle)
- Dashboard as separate React web app decouples UI from desktop shell
- Native macOS look via `nativeTheme` and system font

**Key dependencies**:
- `electron` (with `--tray` mode)
- `menubar` package (simplifies tray-only Electron apps)
- IPC to voice-core via HTTP (localhost) for status updates

## 7. Database & Storage

**Decision**: SQLite via `aiosqlite` for hotwords and conversations. YAML via `PyYAML` for configuration files. AES-256 encryption for conversation storage via `cryptography` library.

**Rationale**:
- SQLite is zero-config, single-file, perfect for single-user local storage
- aiosqlite enables async access without blocking the event loop
- YAML is human-readable, editable outside Dashboard
- AES encryption key derived from macOS keychain (via `keyring` library)

**Tables**: hotwords, conversations, plugin_registry, system_config (details in data-model.md)
