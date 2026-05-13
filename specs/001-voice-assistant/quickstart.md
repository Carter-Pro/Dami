# Quickstart: Mac Mini 智慧语音助手

## Prerequisites

- macOS 15+ on Mac mini M4 (16GB RAM)
- Python 3.11+ (3.9+ supported with compatibility patches)
- Node.js 20+ with npm
- Homebrew (for llama.cpp)

## Setup

```bash
# 1. Clone and enter project
git clone <repo-url> && cd Dami
git checkout 001-voice-assistant

# 2. Install llama.cpp (local LLM inference engine)
brew install llama.cpp

# 3. Create virtual environment and install Python dependencies
python3 -m venv .venv && source .venv/bin/activate
pip install sherpa-onnx httpx aiosqlite pyyaml cryptography keyring jieba openai \
  "fastapi[standard]" websockets pytest huggingface_hub tqdm

# 4. Download models (~2.5GB total)
#    - Zipformer bilingual ASR: ~350MB
#    - Zipformer zh-en bilingual KWS: ~33MB
#    - Silero VAD: ~600KB
#    - Matcha-TTS zh-baker: ~120MB
#    - Qwen2.5-3B Q4_K_M GGUF: ~1.93GB
python scripts/download_models.py

# 5. Initialize database and load preset hotwords
PYTHONPATH=. python -c "
from voice_core.src.storage.database import init_db
from voice_core.src.hotword.preset_loader import load_presets
init_db()
load_presets()
"

# 6. Install dashboard dependencies
cd dashboard-ui && npm install && cd ..

# 7. Build Electron tray app
cd desktop && npm install && cd ..
```

## Run (Development)

```bash
# Terminal 1: Start voice core (Python)
source .venv/bin/activate
PYTHONPATH=. python -c "
from voice_core.src.conversation.orchestrator import ConversationOrchestrator
# ... full pipeline startup
"

# Terminal 2: Start local LLM service (optional, requires model)
source .venv/bin/activate
PYTHONPATH=. python -c "
from llm_service.src.server import start_llm_service
start_llm_service()
# llama-server listens on http://localhost:8000
"

# Terminal 3: Start Dashboard API
source .venv/bin/activate
PYTHONPATH=. uvicorn dashboard_api.src.main:app --port 9090

# Terminal 4: Start Dashboard UI (dev server)
cd dashboard-ui && npm run dev

# Terminal 5: Start Electron tray app
cd desktop && npm run dev
```

## Verify

1. Confirm models downloaded: `ls -lh ~/.voice_assistant/models/sherpa-onnx/*/`
2. Confirm llama-server works: `which llama-server && llama-server --help | head -5`
3. Say "你好助手" — should hear wake feedback within 300ms
4. Say "今天天气怎么样" — should see partial ASR results streaming, then hear reply in 6-8s
5. Open `http://localhost:5173` — Dashboard should show system status
6. Look at macOS menu bar — should see tray icon with status indicator

## Test

```bash
source .venv/bin/activate
PYTHONPATH=. pytest tests/ -v

# Frontend tests
cd dashboard-ui && npx vitest run
```

## Offline Mode

Set `DEEPSEEK_API_KEY=""` or unset it. System will complete ASR + local correction then prompt "网络不可用，请稍后重试" when trying to generate a reply.
