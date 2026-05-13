# Implementation Plan: Mac Mini 智慧语音助手

**Branch**: `001-voice-assistant` | **Date**: 2026-05-13 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/001-voice-assistant/spec.md`

## Summary

构建一个运行在 Mac mini M4 上的离线优先、低功耗、自学习的中文智慧语音助手。核心管道：唤醒词检测 → 流式ASR → 多维置信度评分 + 热词纠正 → 远程LLM意图理解/回复生成 → 流式TTS播报。系统由 Python 核心服务、本地 LLM (llama.cpp)、Web Dashboard (FastAPI + React) 和 macOS 菜单栏驻留 (Electron) 四部分组成。

## Technical Context

**Language/Version**: Python 3.11+ (core services), TypeScript 5.x (Electron + React Dashboard)

**Primary Dependencies**: sherpa-onnx (voice pipeline), llama.cpp (local LLM inference), FastAPI (Dashboard API), React (Dashboard UI), Electron (desktop shell), SQLite (local data), YAML (configuration)

**Storage**: SQLite (hotwords, conversations, config), YAML files (model/device parameters), local filesystem at `~/.voice_assistant/`

**Testing**: pytest (Python core), Vitest (React), Playwright (Electron E2E, optional)

**Target Platform**: macOS 15+ on Mac mini M4 (16GB RAM), arm64 native

**Project Type**: desktop-app (macOS menu bar + Web Dashboard)

**Performance Goals**: End-to-end latency 6-8s (speech-end to TTS-first-packet), KWS detection <300ms, streaming ASR 100ms intervals, TTS first-packet <300ms, idle CPU <5%, active CPU <50%

**Constraints**: All models combined <12GB RAM, offline ASR/TTS/KWS must work without network, audio input 16kHz mono int16, TTS output 22050Hz mono float32

**Scale/Scope**: Single user, single device (v1), ~200 preset hotwords + up to 1000 dynamic hotwords, 50 conversation history depth

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Status | Evidence |
|-----------|--------|----------|
| I. 离线优先 | ✅ PASS | Spec FR-025 clarifies offline scope: ASR + local correction work offline. FR-022 monitors audio devices locally. KWS (待机) stays local per FR-001. |
| II. 隐私第一 | ✅ PASS | FR-014 deletes raw audio after processing. FR-015 encrypts ASR results and conversation history locally. FR-013 sandboxes plugins. FR-027 adds configurable auto-deletion. |
| III. 低延迟响应 | ✅ PASS | SC-001 (KWS <300ms), SC-002 (e2e 6-8s), SC-005 (TTS first-packet <300ms). FR-003 mandates 100ms streaming ASR intervals. Pipeline phases budgeted per §4.2 of design doc. |
| IV. 自适应学习 | ✅ PASS | FR-008 user feedback weight increment. FR-009 RSS auto-collection. FR-010 LRU eviction. FR-028 cold-start preset. Three-source hotword architecture per design doc §3.3.1. |
| V. 模块化与可扩展 | ✅ PASS | FR-012/FR-013 plugin system with sandboxing. FR-029 plugin installation via Dashboard. Clear module boundaries per design doc §2.1. YAML-driven configuration. |

**Gate Result**: All 5 principles pass. No violations requiring justification.

## Project Structure

### Documentation (this feature)

```text
specs/001-voice-assistant/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/           # Phase 1 output
└── tasks.md             # Phase 2 output (/speckit-tasks)
```

### Source Code (repository root)

```text
# Voice processing core (Python)
voice-core/
├── src/
│   ├── audio/           # Audio I/O, device management
│   ├── kws/             # Keyword spotting wrapper (sherpa-onnx)
│   ├── asr/             # Streaming ASR wrapper (sherpa-onnx)
│   ├── vad/             # Voice activity detection (silero-vad)
│   ├── tts/             # Streaming TTS wrapper (matcha-tts)
│   ├── scoring/         # Multi-dimension confidence scoring
│   ├── correction/      # Local LLM correction pipeline
│   ├── hotword/         # Hotword database & RSS collector
│   ├── conversation/    # Dialogue state machine
│   ├── plugin/          # Plugin sandbox & execution
│   └── config/          # YAML config loader & watcher
└── tests/
    ├── unit/
    └── integration/

# Local LLM service (subprocess)
llm-service/
├── src/
│   └── server.py        # llama.cpp HTTP API wrapper
└── models/              # .gitignored - GGUF model files

# Web Dashboard backend
dashboard-api/
├── src/
│   ├── routes/          # REST endpoints
│   ├── websocket/       # Real-time status push
│   └── services/        # Business logic
└── tests/

# Web Dashboard frontend
dashboard-ui/
├── src/
│   ├── components/      # React components
│   ├── pages/           # Dashboard pages
│   ├── hooks/           # Custom hooks
│   └── api/             # API client
└── tests/

# macOS menu bar app
desktop/
├── src/
│   ├── main/            # Electron main process
│   ├── preload/         # Preload scripts
│   └── tray/            # Menu bar tray logic
└── tests/

# Shared
shared/
├── types/               # TypeScript type definitions
└── constants/           # Shared constants
```

**Structure Decision**: Multi-package monorepo — voice-core and llm-service are Python, dashboard-api is Python (FastAPI), dashboard-ui is React, desktop is Electron. Each package has its own tests. `shared/` holds cross-package types and constants for the TypeScript side.

## Complexity Tracking

> No constitution violations — section intentionally left empty.
