# Quickstart: Mac Mini 智慧语音助手

## Prerequisites

- macOS 15+ on Mac mini M4 (16GB RAM)
- Python 3.11+ with pip
- Node.js 20+ with npm
- Git

## Setup

```bash
# 1. Clone and enter project
git clone <repo-url> && cd Dami
git checkout 001-voice-assistant

# 2. Install Python dependencies
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 3. Download models (~3GB total)
python scripts/download_models.py
# This downloads:
#   - sherpa-onnx Zipformer bilingual (ASR): ~200MB
#   - sherpa-onnx Keyword Spotter (KWS): ~50MB
#   - silero-vad ONNX (VAD): ~20MB
#   - Matcha-TTS Chinese (TTS): ~150MB
#   - Qwen2.5-3B Q4_K_M GGUF (local LLM): ~2GB

# 4. Set environment variables
export DEEPSEEK_API_KEY="sk-your-key-here"  # Optional: for remote LLM

# 5. Initialize database
python scripts/init_db.py

# 6. Install dashboard dependencies
cd dashboard-ui && npm install && cd ..

# 7. Build Electron app
cd desktop && npm install && cd ..
```

## Run (Development)

```bash
# Terminal 1: Start voice core (Python)
source .venv/bin/activate
python -m voice_core

# Terminal 2: Start local LLM service
source .venv/bin/activate
python -m llm_service

# Terminal 3: Start Dashboard API
source .venv/bin/activate
python -m dashboard_api

# Terminal 4: Start Dashboard UI (dev server)
cd dashboard-ui && npm run dev

# Terminal 5: Start Electron tray app
cd desktop && npm run dev
```

## Verify

1. Say "你好助手" — should hear wake feedback within 300ms
2. Say "今天天气怎么样" — should see partial ASR results streaming, then hear reply in 6-8s
3. Open `http://localhost:5173` — Dashboard should show system status
4. Look at macOS menu bar — should see tray icon with status indicator

## Test

```bash
# Python tests
pytest voice_core/tests/ -v
pytest dashboard_api/tests/ -v

# Frontend tests
cd dashboard-ui && npx vitest run

# Integration test (full pipeline with mock microphone)
python tests/integration/test_pipeline.py
```

## Offline Mode

Set `DEEPSEEK_API_KEY=""` or unset it. System will complete ASR + local correction then prompt "网络不可用，请稍后重试" when trying to generate a reply.
