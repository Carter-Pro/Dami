# 003 — 日志系统修复与测试链路加固

## 背景

手动测试核心管线时发现两个问题：
1. **程序启动后终端完全静默** — 麦克风录音中但无任何输出，无法判断系统是否正常运行
2. **测试全通过但核心流程跑不通** — 测试链路与生产信号链路存在差异，测试覆盖有盲区

002 plan 修复了 7 个管线 bug 并补齐了测试基础设施，但日志系统和音频信号链路测试不在其覆盖范围内。

---

## 根因分析

### 根因 1: 日志静默

三层缺陷叠加导致零输出：

| 层级 | 位置 | 问题 |
|------|------|------|
| `JSONFormatter` | `voice_core/src/logging/json_logger.py:17` | 查找 `record.extra_args`，但 Python `logging.Logger` 的 `extra=` 将键值注入 `record.__dict__`，`extra_args` 从未被设置。**所有 40+ 处 `logger.info("msg", extra={"key": val})` 的结构化数据全部丢失。** |
| orchestrator 日志级别 | `voice_core/src/conversation/orchestrator.py` | 主循环内 18 处日志事件全部使用 `logger.debug()`。默认日志级别为 `INFO`（`config/logging.py:7`）。**用户在 "Press Ctrl+C to stop." 之后看不到任何内容。** |
| AudioInputStream 静默失败 | `voice_core/src/audio/stream.py:40-45` | `open()` 失败后 `_stream=None`，`read()` 返回全零字节。首次调用记录 `DEBUG` 级别。**程序无限循环处理静音但用户完全不知。** |

### 根因 2: 测试信号链路差异

`tests/e2e/test_pipeline.py:216-225` 中的 `_feed_wav_streaming()` 将 WAV 音频归一化到 `peak=0.95` 后直接调用 `kws.detect()`。

**生产链路**: `麦克风 int16 → AudioPipeline.read_chunk() [÷32768.0] → kws.detect(samples)`
**测试链路**: `soundfile read → peak 归一化到 0.95 → kws.detect(chunk)`

生产中 float 值约为测试的 1/5~1/20。测试通过的 KWS 在生产中可能无法检测唤醒词。

---

## 目标

1. 修复日志系统，确保核心管线事件对用户可见
2. 补齐音频信号链路的测试覆盖，消除测试与生产之间的差异
3. AudioInputStream silent failure 不再无声无息

---

## Phase 1: 日志系统修复 (P0)

### Task 1.1: 修复 JSONFormatter 捕获 `extra=` 数据

**文件**: `voice_core/src/logging/json_logger.py`

**修改方案**: 用标准 `LogRecord` 属性排除集识别 `extra=` 注入的键。

**具体步骤**:

1. 在 `format()` 方法开头定义标准 LogRecord 属性集（frozenset）：
   ```
   _STD_ATTRS = frozenset({
       "args", "asctime", "created", "exc_info", "exc_text",
       "filename", "funcName", "levelname", "levelno", "lineno",
       "module", "msecs", "msg", "message", "name", "pathname",
       "process", "processName", "relativeCreated", "stack_info",
       "thread", "threadName",
   })
   ```

2. 在 `entry` 构建后、JSON 序列化前，遍历 `record.__dict__` 中不在 `_STD_ATTRS` 的键，将它们合并到 `entry` 中：
   ```python
   for key, value in record.__dict__.items():
       if key not in _STD_ATTRS:
           entry[key] = value
   ```

3. **保留** 原有 `hasattr(record, "extra_args")` 检查作为后向兼容（在非标准键迭代之后或之前执行均可）。

**影响**: 整个代码库中 40+ 处 `logger.debug/info/warning("msg", extra={"key": val})` 的结构化数据将重新出现在 JSON 输出中。无需修改任何调用点。

**后向兼容**: `ts`、`level`、`name`、`msg`、`exc` 等现有顶层键不变。变更仅新增之前被丢弃的 extra 键。

### Task 1.2: 提升 orchestrator 关键事件日志级别

**文件**: `voice_core/src/conversation/orchestrator.py`

**修改方案**: 将以下 7 处事件从 `logger.debug` 改为 `logger.info`：

| 事件 | 说明 | 频率 |
|------|------|------|
| `run_loop_started` | 主循环启动 | 一次性 |
| `kws_wake_detected` | 检测到唤醒词 | 每次唤醒 |
| `listening_silence_timeout` | 倾听静音超时 | 每次对话结束 |
| `finalize_asr_result` | ASR 最终识别结果 | 每次语音输入 |
| `finalize_asr_empty_text` | ASR 识别为空 | 静音超时且无识别 |
| `processing_text` | 进入 PROCESSING 状态 | 每次收到有效文本 |
| `replying_done` | 回复播放完毕 | 每次对话结束 |

**保持 DEBUG 级别**: `loop_heartbeat`（每 50 次，太频繁）、`asr_partial_result`（每 10 次）、`replying_barge_in_detected`、`correction_applied`、`intent_reply`、`synthesizing_tts`、`tts_chunks_generated`、`listening_max_duration_exceeded`

**新增 INFO 级别心跳**: 在 orchestrator `run_loop()` 中添加一个粗粒度的心跳（如 `_INFO_HEARTBEAT_INTERVAL = 500`，约每 16 秒），日志事件为 `logger.info("loop_alive", extra={"state": ..., "peak": ..., "rms": ...})`。DEBUG 级别的 `loop_heartbeat` 保持不变。这样用户在不说话时也能看到系统正在运行。

### Task 1.3: 添加 JSONFormatter 单元测试

**新建文件**: `tests/unit/test_json_logger.py`

测试用例（手动构造 `logging.LogRecord`，直接调 `JSONFormatter().format()`）：

1. `test_extra_kwargs_appear_in_output` — `extra={"keyword": "大米大米"}` 的键值出现在 JSON 中
2. `test_extra_with_multiple_keys` — `extra={"confidence": 0.85, "text": "hello"}` 两对都出现
3. `test_standard_fields_not_duplicated` — `name`、`levelname`、`msg` 不在 JSON 中作为普通字段出现
4. `test_exception_info_included` — 带 `exc_info` 的记录包含 `"exc"` 键
5. `test_extra_args_backward_compat` — 手动设置 `record.extra_args = {"legacy": "val"}` 仍有效
6. `test_timestamp_is_iso8601` — `"ts"` 字段是有效 ISO 8601 格式

---

## Phase 2: 测试链路加固 (P1)

### Task 2.1: 移除 `_feed_wav_streaming()` 的 peak 归一化

**文件**: `tests/e2e/test_pipeline.py`

**修改**: 删除第 223-225 行：
```python
# 删除这三行
peak = abs(audio).max()
if peak > 0:
    audio = audio / peak * 0.95
```

**效果**: `_feed_wav_streaming()` 不再强制归一化到 peak=0.95。`soundfile` 的默认 float32 读取已经将 int16 映射到 [-1.0, 1.0]，与 `MockAudioStream._load_wav()` 的行为一致。这和 `AudioPipeline.read_chunk()` 的 `÷32768.0` 转换在语义上等价。

**风险评估**: 如果 WAV fixture 录制音量非常低（peak < 0.05），相关 KWS 测试可能 fail。这是**有意义的失败** — 它揭示了真实音频强度下模型检测能力的问题。

### Task 2.2: 添加 KWS 全链路检测断言

**文件**: `tests/e2e/test_full_cycle.py`

**新增测试**: 添加到 `TestFullStateCycle` 类中：

- `test_kws_detects_wake_through_full_signal_chain`:
  - 创建 orchestrator，音频源为 `wake_dami.wav`
  - 用 monkey-patch 包装 `orch.kws.detect`，记录 `True` 检测次数
  - 运行 orchestrator 6 秒
  - 断言 `kws` 通过完整链路 (`MockAudioStream.read() → int16 bytes → Pipeline.read_chunk() → list[float] → kws.detect()`) 至少检测到一次唤醒词

这个测试验证经过**每一个生产转换步骤**后 KWS 仍能正确检测。

---

## Phase 3: Audio Stream 加固 (P1)

### Task 3.1: AudioInputStream 静默失败添加 WARNING 日志

**文件**: `voice_core/src/audio/stream.py`

**修改**: 在 `read()` 方法中（第 40-45 行），当 `self._stream is None` 时：

- 首次返回静音时记录 `logger.warning("audio_input_stream_none_fallback")`
- 后续使用对数节流（count 达到 1, 2, 5, 10, 50, 100, 500, 1000...）记录 `logger.warning("audio_input_stream_none_persists", extra={"count": read_count})`

**实现**: 类似现有的 `_read_count`，新增 `_warn_threshold = 0` 类变量追踪下次告警阈值。

### Task 3.2: AudioInputStream 单元测试

**新建文件**: `tests/unit/test_audio_stream.py`

测试用例：

1. `test_read_returns_zeros_when_stream_is_none` — `_stream=None` 时 `read()` 返回正确长度的 `b"\x00"`
2. `test_read_logs_warning_when_stream_is_none` — 使用 `caplog` fixture 断言 WARNING 被记录
3. `test_read_warning_is_rate_limited` — 调用 read 50 次，WARNING 条数 << 50
4. `test_open_failure_sets_stream_to_none` — mock `sounddevice.InputStream` 抛异常，`open()` 不崩溃，`_stream` 为 `None`
5. `test_open_success_sets_stream` — mock `sounddevice.InputStream` 成功，`_stream` 非 `None`

---

## 影响范围

| 类别 | 文件 | 操作 |
|------|------|------|
| 源码修改 | `voice_core/src/logging/json_logger.py` | 修改 `JSONFormatter.format()` |
| 源码修改 | `voice_core/src/conversation/orchestrator.py` | 7 处 `debug` → `info` |
| 源码修改 | `voice_core/src/audio/stream.py` | `read()` 添加 WARNING 日志 |
| 测试修改 | `tests/e2e/test_pipeline.py` | 删除 3 行归一化代码 |
| 测试修改 | `tests/e2e/test_full_cycle.py` | 新增 1 个测试 |
| 测试新建 | `tests/unit/test_json_logger.py` | 6 个测试 |
| 测试新建 | `tests/unit/test_audio_stream.py` | 5 个测试 |

**总计**: 3 个源文件修改，2 个测试文件修改，2 个新测试文件，12 个新测试用例。

**零破坏性变更**: 所有修改仅新增字段、提升日志级别或删除测试中的误导线，不影响生产管线逻辑。

---

## 执行顺序

```
Task 1.1 (JSONFormatter fix) ── 第一优先级，所有日志输出依赖它
  │
  ├── Task 1.2 (orchestrator log levels) ── 依赖 1.1，日志才可见
  └── Task 1.3 (JSONFormatter tests) ── 依赖 1.1 确定方案后再写测试

Task 2.1 (移除 peak 归一化) ── 独立，可与 Phase 1 并行
Task 2.2 (KWS 全链路断言) ── 独立

Task 3.1 (stream WARNING) ── 独立
Task 3.2 (stream tests) ── 依赖 3.1

Phase 4 (验证) ── 依赖全部完成
```

---

## 验证

### 自动化验证
```bash
make test-unit          # 应通过，包含新增的 11 个单元测试
make test-e2e           # 应通过，peak 归一化移除后仍应检测到唤醒词
make test-all           # 全部通过
```

### 手动验证（真实硬件）
```bash
python3 voice_core/run.py
```
运行后验证：
1. 启动时显示 JSON 日志行：`{"ts":"...","level":"INFO","name":"...orchestrator","msg":"run_loop_started"}`
2. 每 ~16 秒出现 `loop_heartbeat` 日志，含 `state`、`peak`、`rms` 字段
3. 说出唤醒词后出现 `kws_wake_detected`，含 `confidence` 字段
4. 后续出现 `finalize_asr_result`、`processing_text`、`replying_done` 等完整流程日志
5. 如果麦克风不可用，看到 `WARNING` 级别的 `audio_input_stream_none_fallback`
