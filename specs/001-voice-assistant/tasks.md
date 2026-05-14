# Tasks: Mac Mini 智慧语音助手

**Input**: Design documents from `specs/001-voice-assistant/`

**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/

**Tests**: Not explicitly requested in specification. Omitted from task list.

**Organization**: Tasks grouped by user story for independent implementation and testing.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (US1-US5)
- Include exact file paths in descriptions

## Path Conventions

Based on plan.md project structure: `voice_core/`, `llm_service/`, `dashboard_api/`, `dashboard-ui/`, `desktop/`, `shared/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization, directory structure, and dependency configuration

- [x] T001 Create project directory structure per plan.md (voice_core/, llm_service/, dashboard_api/, dashboard-ui/, desktop/, shared/)
- [x] T002 [P] Initialize Python project at voice_core/ with pyproject.toml (dependencies: sherpa-onnx, httpx, aiosqlite, pyyaml, cryptography, keyring, jieba)
- [x] T003 [P] Initialize Python project at llm_service/ with pyproject.toml (dependencies: httpx)
- [x] T004 [P] Initialize Python project at dashboard_api/ with pyproject.toml (dependencies: fastapi, uvicorn, websockets, aiosqlite)
- [x] T005 [P] Initialize Node project at dashboard-ui/ with package.json (dependencies: react, react-dom, vite, @tanstack/react-query)
- [x] T006 [P] Initialize Node project at desktop/ with package.json (dependencies: electron, menubar)
- [x] T007 [P] Create shared TypeScript types in shared/types/ (conversation.ts, hotword.ts, plugin.ts, system-status.ts)
- [x] T008 Create models download script at scripts/download_models.py (sherpa-onnx models, llama.cpp GGUF)
- [ ] T009 [P] Create project-wide .env.example with DEEPSEEK_API_KEY placeholder
- [x] T010 [P] Configure logging format across all Python packages in voice_core/src/config/logging.py

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core infrastructure that MUST be complete before ANY user story can be implemented

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [x] T011 Create SQLite database initialization script at voice_core/src/storage/database.py (hotwords, conversations, plugins, system_config tables per data-model.md)
- [x] T012 [P] Implement YAML configuration loader with file watcher in voice_core/src/config/loader.py
- [x] T013 [P] Create SystemConfig key-value accessor in voice_core/src/config/system_config.py (all keys from data-model.md)
- [x] T014 [P] Implement audio device enumeration and selection in voice_core/src/audio/devices.py (list input/output devices, hotplug detection per FR-022)
- [x] T015 [P] Implement raw audio I/O stream (read PCM 16kHz mono, write PCM 22050Hz mono) in voice_core/src/audio/stream.py
- [x] T016 Create conversation storage repository in voice_core/src/storage/conversation_repo.py (CRUD, auto-cleanup per FR-027)
- [x] T017 [P] Create hotword storage repository in voice_core/src/storage/hotword_repo.py (CRUD, weight updates, LRU eviction, preset import)
- [x] T018 [P] Create plugin storage repository in voice_core/src/storage/plugin_repo.py (CRUD, toggle, install)
- [x] T019 Implement health check endpoint for voice_core in voice_core/src/system/health.py (CPU, memory, model status, network)
- [x] T020 [P] Create base exception classes and error handler in voice_core/src/errors.py

**Checkpoint**: Foundation ready - all models stored, config loaded, audio devices enumerated

---

## Phase 3: User Story 1 - 语音唤醒与对话 (Priority: P1) 🎯 MVP

**Goal**: User says wake word → system wakes → user speaks → system streams ASR → system speaks TTS reply. Complete voice conversation loop.

**Independent Test**: Say "你好助手", hear wake feedback, say something, see partial ASR results, receive TTS response within 6-8s.

### Implementation for User Story 1

- [x] T021 [P] [US1] Package sherpa-onnx KWS model loader and config in voice_core/src/kws/spotter.py (wake word from config, confidence threshold, FR-001)
- [x] T022 [P] [US1] Package sherpa-onnx Silero VAD model in voice_core/src/vad/detector.py (speech_start/speech_end events, silence timeout per FR-004)
- [x] T023 [P] [US1] Package sherpa-onnx Zipformer streaming ASR in voice_core/src/asr/recognizer.py (streaming chunks, 100ms intermediates per FR-003, final result + confidence)
- [x] T024 [P] [US1] Package sherpa-onnx Matcha-TTS streaming synthesizer in voice_core/src/tts/synthesizer.py (chunked output, first-packet <300ms per FR-016, voice style selection)
- [x] T025 [US1] Implement wake feedback player in voice_core/src/kws/feedback.py (TTS custom text or system chime per FR-026)
- [x] T026 [US1] Implement conversation state machine in voice_core/src/conversation/state_machine.py (states: IDLE→LISTENING→PROCESSING→REPLYING→IDLE, transitions per US1 acceptance scenarios, FR-020 multi-turn)
- [x] T027 [US1] Implement conversation orchestrator in voice_core/src/conversation/orchestrator.py (wire KWS→VAD→ASR→state machine→TTS pipeline)
- [x] T028 [US1] Implement audio pipeline manager in voice_core/src/audio/pipeline.py (coordinate mic input, KWS→ASR→TTS output, barge-in per FR-024: stop TTS on wake word, keep context)
- [x] T029 [US1] Add max-speech-duration guard (30s) and auto-return-to-idle in voice_core/src/conversation/guards.py
- [x] T030 [US1] Implement language detection for mixed zh-en input in voice_core/src/asr/language_detect.py (FR-017)

**Checkpoint**: Full voice loop works end-to-end — wake, speak, hear reply. MVP achieved.

---

## Phase 4: User Story 2 - 识别纠正与置信度评估 (Priority: P1)

**Goal**: After ASR produces a result, multi-dimension confidence scoring determines if correction is needed, and which strategy to use (direct use / local correct / user confirm / remote correct).

**Independent Test**: Feed mock ASR results at different confidence levels, verify correct strategy selected and applied.

### Implementation for User Story 2

- [x] T031 [US2] Implement multi-dimension confidence scorer in voice_core/src/scoring/scorer.py (four dimensions per FR-005: ASR 30%, hotword 30%, LM 20%, audio 20%)
- [x] T032 [P] [US2] Implement ASR model confidence extractor in voice_core/src/scoring/asr_confidence.py (extract confidence from sherpa-onnx result)
- [x] T033 [P] [US2] Implement hotword match scorer in voice_core/src/scoring/hotword_match.py (query hotword_repo, compute weighted match ratio)
- [x] T034 [P] [US2] Implement audio quality estimator in voice_core/src/scoring/audio_quality.py (SNR estimation, noise level classification, clipping detection)
- [x] T035 [US2] Implement strategy dispatcher in voice_core/src/correction/dispatcher.py (FR-006: ≥0.82 direct, 0.75-0.82 local, 0.65-0.75 confirm, <0.65 remote)
- [x] T036 [US2] Implement local LLM correction client in voice_core/src/correction/local_corrector.py (call llm_service per contracts/llm_service.md, temp=0.3, FR-006 middle tiers)
- [x] T037 [US2] Implement language model reasonability scorer in voice_core/src/scoring/lm_reasonability.py (call llm_service, temp=0.1, extract float score)
- [x] T038 [US2] Implement remote Deepseek correction client in voice_core/src/correction/remote_corrector.py (OpenAI-compatible API, 2-5s timeout, error→fallback per FR-007)
- [x] T039 [US2] Implement user confirmation flow in voice_core/src/correction/confirmation.py (TTS "我听到你说的是X对吗", wait yes/no, 5s timeout defaults to corrected per US2-S4)
- [x] T040 [US2] Wire correction pipeline into conversation orchestrator (T027): after ASR → scoring → dispatch → confirm → feed result to state machine

**Checkpoint**: ASR results intelligently corrected. Pipeline handles all 4 confidence tiers.

---

## Phase 5: User Story 3 - 热词库自学习与维护 (Priority: P2)

**Goal**: Hotword database auto-populates from RSS trending sources, learns from user corrections, and manages LRU eviction. Cold-start preset ensures immediate usefulness.

**Independent Test**: Check hotword DB after 2h runtime — should contain fresh RSS keywords. Simulate user correction → verify weight increment.

### Implementation for User Story 3

- [x] T041 [P] [US3] Implement preset hotword loader in voice_core/src/hotword/preset_loader.py (load ~200 words including film/TV names per FR-028, run on first startup)
- [x] T042 [P] [US3] Implement RSS feed fetcher in voice_core/src/hotword/rss_fetcher.py (weibo/zhihu/douyin via RSSHub, async httpx, error logging per research.md)
- [x] T043 [US3] Implement jieba keyword extractor with TF-IDF in voice_core/src/hotword/keyword_extractor.py (parse RSS content, extract top 50 keywords per source)
- [x] T044 [US3] Implement RSS collection scheduler in voice_core/src/hotword/scheduler.py (configurable interval per FR-009, dedup before insert)
- [x] T045 [US3] Implement user feedback weight updater in voice_core/src/hotword/feedback.py (+0.1 weight, +30d TTL, permanent flag per FR-008, FR-011)
- [x] T046 [US3] Implement LRU eviction policy in voice_core/src/hotword/eviction.py (max 1000 entries, delete expired+low-weight first, protect permanent per FR-010)
- [x] T047 [US3] Implement weight decay timer (daily -0.01 for non-permanent entries) in voice_core/src/hotword/decay.py
- [x] T048 [US3] Wire hotword update into correction confirmation flow (T039): on user "yes" → call feedback updater

**Checkpoint**: Hotword DB self-maintains. RSS words flow in, user corrections stick, stale words evicted.

---

## Phase 6: User Story 4 - 意图理解与插件调用 (Priority: P2)

**Goal**: System understands user intent via remote LLM, decides whether to call plugins, executes them in sandbox, and produces final reply.

**Independent Test**: Send text "今天北京天气怎么样" → verify weather plugin called → verify reply contains weather data.

### Implementation for User Story 4

- [x] T049 [P] [US4] Implement llama.cpp HTTP server wrapper in llm_service/src/server.py (start/stop/health per contracts/llm_service.md)
- [x] T050 [P] [US4] Implement Deepseek API chat client in voice_core/src/llm/deepseek_client.py (OpenAI-compatible SDK, function calling, 1M context, retry 2x, 30s timeout)
- [x] T051 [US4] Implement plugin manifest loader and validator in voice_core/src/plugin/loader.py (parse plugin.yml, validate permissions, per contracts/plugin-interface.md)
- [x] T052 [US4] Implement plugin sandbox executor in voice_core/src/plugin/sandbox.py (subprocess.run, timeout=10s, memory_limit=256MB, permission check per FR-013)
- [x] T053 [US4] Implement plugin permission checker in voice_core/src/plugin/permissions.py (whitelist check, reject with voice prompt per US4-S2)
- [x] T054 [US4] Implement intent analyzer in voice_core/src/llm/intent_analyzer.py (build system prompt with available plugin function signatures, parse function_call response per FR-012)
- [x] T055 [US4] Implement reply generator in voice_core/src/llm/reply_generator.py (send user text + plugin result to Deepseek, receive natural language reply)
- [x] T056 [US4] Implement offline fallback handler in voice_core/src/llm/offline_handler.py (when API unreachable: TTS "网络不可用，请稍后重试" per FR-025)
- [x] T057 [US4] Create built-in weather plugin at plugins/weather/ (plugin.yml + run.py per contracts/plugin-interface.md)
- [x] T058 [US4] Wire intent+plugin pipeline into conversation orchestrator (T027): after correction → intent → plugin? → reply → TTS

**Checkpoint**: Full intelligent conversation works. Plugins execute safely. Offline degrades gracefully.

---

## Phase 7: User Story 5 - 系统配置与监控 (Priority: P3)

**Goal**: Web Dashboard for viewing status, managing hotwords, adjusting config, browsing plugins. macOS menu bar tray app for quick access.

**Independent Test**: Open Dashboard at localhost:5173 → see status, add/delete hotword, change wake word, toggle plugin.

### Implementation for User Story 5

- [x] T059 [P] [US5] Implement Dashboard REST API routes in dashboard_api/src/routes/ (system status per contracts/dashboard_api.md)
- [x] T060 [P] [US5] Implement Dashboard audio device routes in dashboard_api/src/routes/audio.py (GET /audio/devices, PUT /audio/device)
- [x] T061 [P] [US5] Implement Dashboard hotword routes in dashboard_api/src/routes/hotwords.py (GET/POST/DELETE /hotwords)
- [x] T062 [P] [US5] Implement Dashboard conversation routes in dashboard_api/src/routes/conversations.py (GET/DELETE /conversations)
- [x] T063 [P] [US5] Implement Dashboard config routes in dashboard_api/src/routes/config.py (GET/PUT /config)
- [x] T064 [P] [US5] Implement Dashboard plugin routes in dashboard_api/src/routes/plugins.py (GET /plugins, PUT toggle, POST install per FR-029)
- [x] T065 [US5] Implement WebSocket status push in dashboard_api/src/websocket/status.py (state_change, error, conversation events per contracts/dashboard_api.md)
- [x] T066 [US5] Create React app shell with router in dashboard-ui/src/ (App.tsx, pages: Status, Hotwords, Conversations, Config, Plugins)
- [x] T067 [P] [US5] Build System Status page in dashboard-ui/src/pages/Status.tsx (CPU, memory, models, network, uptime)
- [x] T068 [P] [US5] Build Hotword Management page in dashboard-ui/src/pages/Hotwords.tsx (table with sort, add/delete, weight display)
- [x] T069 [P] [US5] Build Conversation History page in dashboard-ui/src/pages/Conversations.tsx (list with expand, delete, search)
- [x] T070 [P] [US5] Build Config page in dashboard-ui/src/pages/Config.tsx (form fields for all SystemConfig keys, save button)
- [x] T071 [P] [US5] Build Plugin Management page in dashboard-ui/src/pages/Plugins.tsx (list, toggle, install from local)
- [x] T072 [US5] Implement API client layer in dashboard-ui/src/api/client.ts (React Query hooks for all Dashboard API endpoints)
- [x] T073 [US5] Implement WebSocket client hook in dashboard-ui/src/hooks/useStatus.ts (connect to /ws/status, update UI in real-time)
- [x] T074 [US5] Create Electron tray app with status indicator in desktop/src/tray/tray.ts (icon states: idle/listening/processing/speaking/error)
- [x] T075 [US5] Implement tray menu actions in desktop/src/tray/menu.ts (open Dashboard, show status, quit)
- [x] T076 [US5] Implement tray auto-launch on macOS login in desktop/src/tray/autolaunch.ts

**Checkpoint**: Full Dashboard operational. Tray icon shows status. User can manage everything via UI.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Improvements that affect multiple user stories

- [x] T077 [P] Implement structured JSON logging across all Python services in voice_core/src/logging/json_logger.py
- [x] T078 [P] Add process lifecycle management (start/stop/monitor llm_service subprocess) in voice_core/src/system/process_manager.py
- [x] T079 Implement graceful shutdown across all services (signal handlers, active conversation cleanup)
- [x] T080 [P] Add API key encryption via macOS keychain in voice_core/src/security/keychain.py
- [x] T081 [P] Implement conversation data encryption (AES-256) in voice_core/src/storage/encryption.py
- [x] T082 Create end-to-end integration test script in tests/integration/test_full_pipeline.py (mock mic → KWS → ASR → scoring → correction → TTS)
- [x] T083 [P] Create plugin sandbox security test in tests/security/test_sandbox.py (verify filesystem/network isolation per SC-009)
- [ ] T084 Run quickstart.md validation: follow all setup steps from scratch on clean macOS
- [ ] T085 Performance profiling: verify SC-001 (KWS <300ms), SC-002 (e2e <8s), SC-004 (idle CPU <5%), SC-005 (active CPU <50%)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — start immediately
- **Foundational (Phase 2)**: Depends on Setup completion — BLOCKS all user stories
- **US1 (Phase 3)**: Depends on Foundational — delivers MVP voice loop
- **US2 (Phase 4)**: Depends on Foundational — integrates with US1 orchestrator (T040)
- **US3 (Phase 5)**: Depends on Foundational — integrates with US2 confirmation (T048)
- **US4 (Phase 6)**: Depends on Foundational — integrates with US1 orchestrator (T058)
- **US5 (Phase 7)**: Depends on Foundational — reads data produced by all prior phases
- **Polish (Phase 8)**: Depends on all desired user stories complete

### User Story Dependencies

- **US1 (P1)**: Can start after Foundational. No dependencies on other stories. Pure voice pipeline.
- **US2 (P1)**: Can start after Foundational. T040 wires into US1 orchestrator — needs orchestrator path to exist.
- **US3 (P2)**: Can start after Foundational. T048 wires into US2 confirmation — needs confirmation path to exist.
- **US4 (P2)**: Can start after Foundational. T058 wires into US1 orchestrator — needs orchestrator path to exist.
- **US5 (P3)**: Can start after Foundational. Reads from all prior phases but does not block them.

### Within Each User Story

- Model/loader wrappers before orchestrator integration
- Scoring dimensions (P) before combined scorer
- Plugin manifests before sandbox executor
- API routes (P) before WebSocket and UI pages
- Core implementation before wire-in tasks

### Parallel Opportunities

- **Phase 1**: T002-T007 all [P] — 6 parallel tasks
- **Phase 2**: T012-T015, T017-T018, T020 — 6 parallel tasks
- **US1**: T021-T024 all [P] — 4 parallel tasks
- **US2**: T032-T034 all [P] — 3 parallel tasks
- **US3**: T041-T042 all [P]
- **US4**: T049-T050 all [P]
- **US5**: T059-T064 all [P] (6 routes), T067-T071 all [P] (5 pages)
- **Polish**: T077-T078, T080-T081, T083 all [P]

---

## Parallel Example: User Story 1

```bash
# Launch all model wrappers together:
Task: "T021 [P] [US1] Package sherpa-onnx KWS model loader in voice_core/src/kws/spotter.py"
Task: "T022 [P] [US1] Package sherpa-onnx VAD model in voice_core/src/vad/detector.py"
Task: "T023 [P] [US1] Package sherpa-onnx ASR in voice_core/src/asr/recognizer.py"
Task: "T024 [P] [US1] Package sherpa-onnx TTS in voice_core/src/tts/synthesizer.py"

# Then sequential:
Task: "T025 [US1] Implement wake feedback player"
Task: "T026 [US1] Implement conversation state machine"
Task: "T027 [US1] Implement conversation orchestrator (wires T021-T026)"
```

## Parallel Example: User Story 5

```bash
# Launch all API routes together:
Task: "T059 [P] [US5] Dashboard system status routes"
Task: "T060 [P] [US5] Dashboard audio device routes"
Task: "T061 [P] [US5] Dashboard hotword routes"
Task: "T062 [P] [US5] Dashboard conversation routes"
Task: "T063 [P] [US5] Dashboard config routes"
Task: "T064 [P] [US5] Dashboard plugin routes"

# Launch all UI pages together:
Task: "T067 [P] [US5] System Status page"
Task: "T068 [P] [US5] Hotword Management page"
Task: "T069 [P] [US5] Conversation History page"
Task: "T070 [P] [US5] Config page"
Task: "T071 [P] [US5] Plugin Management page"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL — blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: Test full voice loop end-to-end
5. Deploy/demo MVP

### Incremental Delivery

1. Setup + Foundational → Foundation ready
2. Add US1 → Test voice loop → MVP!
3. Add US2 → Test correction pipeline → Better accuracy
4. Add US3 → Test hotword auto-update → Self-improving
5. Add US4 → Test plugin calling → Smart assistant
6. Add US5 → Test Dashboard → User-manageable
7. Each story adds value without breaking previous stories

### Parallel Team Strategy

With 2-3 developers:

1. Team completes Setup + Foundational together
2. Once Foundational is done:
   - Developer A: US1 (voice pipeline)
   - Developer B: US2 (correction) — can start in parallel if orchestration interface agreed
   - After US1+US2 done: Dev A takes US4, Dev B takes US3
   - Developer C: starts US5 once Foundational ready (can work independently)
3. Polish: All developers handle cross-cutting concerns

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Each user story should be independently completable and testable
- Commit after each task or logical group
- Stop at any checkpoint to validate story independently
- Avoid: vague tasks, same file conflicts, cross-story dependencies that break independence
