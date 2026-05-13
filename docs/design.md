# Mac Mini 智慧语音助手 - 完整设计文档

**项目名称**: Mac Mini 智慧语音助手（Voice Assistant on Mac Mini）  
**硬件环境**: Mac mini M4, 16GB RAM  
**开发阶段**: 需求梳理完成，设计阶段  
**文档版本**: 1.0  
**最后更新**: 2026-05-13

---

## 1. 项目概述

### 1.1 目标与愿景

在Mac mini（M4芯片，16GB内存）上构建一个**离线优先、低功耗、自学习的智慧语音助手**，提供以下核心体验：

- **自然语音交互**：用户通过语音唤醒、对话、获得回复
- **零维护热词库**：自动从网络热搜同步最新词汇，用户纠正时自动学习
- **即插即用插件**：支持OpenClaw生态插件，LLM自动决策何时调用
- **隐私第一**：除了必要的远程LLM和插件调用，所有数据本地存储

### 1.2 核心约束

| 约束项 | 要求 |
|-------|------|
| 硬件 | M4芯片，16GB内存，低功耗 |
| 语言 | 中文为主（普通话非标准）、英文为辅、混合识别 |
| 延迟 | 端到端响应 < 6-8秒（从用户说话到TTS播放） |
| 准确率 | 尽量高，通过热词库和LLM纠正降低错误 |
| 网络 | 网络故障时语音播报错误，不崩溃 |
| 隐私 | 本地优先，用户数据不外泄（除非明确同意） |

---

## 2. 系统架构

### 2.1 整体架构图

```
┌─────────────────────────────────────────────────────────┐
│                    用户交互界面                           │
│  (Web Dashboard / Electron App + 系统菜单栏驻留)         │
└────────────────────┬────────────────────────────────────┘
                     │
        ┌────────────┴────────────┐
        ↓                         ↓
   ┌─────────────┐        ┌──────────────┐
   │  Audio I/O  │        │ Configuration│
   │  (麦克风/扬声器)      │  & Logging   │
   └─────┬───────┘        └──────────────┘
         │
    ┌────┴──────────────────────────────────────┐
    ↓                                            ↓
┌──────────────────┐                  ┌─────────────────┐
│  语音处理模块    │                  │  核心服务模块    │
│  (sherpa-onnx)   │                  │  (Python Core)  │
├──────────────────┤                  ├─────────────────┤
│ • VAD           │                  │ • ASR结果处理    │
│ • ASR (Zipformer)                  │ • 多维置信度评分 │
│ • KWS (唤醒词)   │                  │ • 热词库管理     │
│ • TTS (Matcha)   │                  │ • 对话管理       │
│ • 降噪 (后续)    │                  │ • 任务调度       │
└──────────────────┘                  └────────┬────────┘
                                               │
                    ┌──────────────────────────┼──────────────────────────┐
                    ↓                          ↓                          ↓
          ┌──────────────────┐      ┌─────────────────┐      ┌──────────────────┐
          │   LLM推理模块     │      │   插件系统      │      │   热词库模块     │
          ├──────────────────┤      ├─────────────────┤      ├──────────────────┤
          │ • 本地Qwen纠正   │      │ • MCP兼容      │      │ • RSS订阅收集    │
          │   (llama.cpp)    │      │ • Function Call │      │ • 用户反馈学习   │
          │ • Deepseek远程   │      │ • 沙箱隔离     │      │ • LRU缓存策略    │
          │ • 上下文管理     │      │ • 权限控制     │      │ • 动态权重调整   │
          └──────────────────┘      └────────┬────────┘      └──────────────────┘
                                             │
                        ┌────────────────────┴────────────────────┐
                        ↓                                         ↓
                  ┌──────────────┐                      ┌─────────────────┐
                  │  OpenClaw插件 │                      │  其他插件市场    │
                  │  (天气、音乐等)                      │  (用户自定义)   │
                  └──────────────┘                      └─────────────────┘
```

### 2.2 数据流架构

```
唤醒词检测 (Keyword Spotting)
    ↓ [唤醒词识别成功]
启动ASR录音
    ↓
[VAD检测 + 流式ASR] (实时返回中间结果)
    ↓ [用户停止说话或VAD无语音 + 超时]
ASR最终结果 + 置信度
    ↓
多维置信度评分 (4个维度)
    ├─ ASR模型置信度 (30%)
    ├─ 热词库匹配度 (30%)
    ├─ 语言模型合理性 (20%)
    └─ 音频质量评分 (20%)
    ↓
┌─────────────────────────────────────────┐
│ 置信度 ≥ 0.82 → 直接使用                │
│ 0.75 ≤ 置信度 < 0.82 → 本地纠正         │
│ 0.65 ≤ 置信度 < 0.75 → 本地纠正+确认    │
│ 置信度 < 0.65 → 触发Deepseek纠正        │
└─────────────────────────────────────────┘
    ↓
[用户确认或纠正结果]
    ↓ [确认正确]
更新热词库权重 + TTL延长
    ↓
[自然语言理解]
    ├─ 识别意图 (Deepseek或本地插件)
    ├─ 调用插件或执行命令
    └─ 生成回复文本
    ↓
[TTS流式播放]
    ↓
[等待下一轮交互或继续对话]
```

---

## 3. 核心模块设计

### 3.1 语音处理模块（sherpa-onnx集成）

#### 3.1.1 唤醒词检测 (Keyword Spotting)

**功能**：持续监听麦克风，检测用户的唤醒词，唤醒后进入ASR模式。

**技术方案**：
- 使用sherpa-onnx内置Keyword Spotting模型
- 支持单个唤醒词，通过配置文件自定义
- VAD辅助：减少误唤醒，提高准确率

**配置示例**：
```yaml
# config/keyword_spotting.yaml
model:
  path: "models/sherpa-onnx-keyword-spotting-zh"
  
wake_word: "你好助手"  # 用户可配置

# VAD辅助唤醒
vad:
  enabled: true
  threshold: 0.5

# 检测参数
detection:
  confidence_threshold: 0.5
  sample_rate: 16000
```

**输入/输出**：
- 输入：原始PCM音频流（16kHz, mono）
- 输出：唤醒词检测事件 (timestamp, confidence)

**性能指标**：
- 检测延迟：100-300ms
- 内存占用：20-50MB

---

#### 3.1.2 语音活动检测 (VAD)

**功能**：检测用户是否在说话，判断说话结束。

**技术方案**：
- 使用sherpa-onnx内置Silero VAD模型
- 结合超时策略（1.5-2.5秒）
- 支持连续对话（在对话过程中不触发VAD结束判断）

**配置示例**：
```yaml
# config/vad.yaml
model:
  path: "models/silero-vad-onnx"
  sample_rate: 16000

detection:
  threshold: 0.5
  min_speech_duration: 250  # ms
  max_speech_duration: 30000  # 30秒
  
timeout:
  silence_timeout: 2.0  # 秒，2秒无声则判定说话结束
  min_speech_before_timeout: 500  # ms，至少说500ms才算有效说话
```

**输入/输出**：
- 输入：PCM音频流，ASR中间结果
- 输出：语音段边界事件 (speech_start, speech_end)

**性能指标**：
- 检测延迟：50-100ms
- 内存占用：10-20MB

---

#### 3.1.3 自动语音识别 (ASR)

**功能**：将用户的语音转换为文本。

**技术方案**：
- 模型：Zipformer（中英混合，M4可承载）
- 模式：**流式识别**（边说话边返回中间结果，降低延迟）
- 输出：完整识别结果 + ASR模型置信度

**配置示例**：
```yaml
# config/asr.yaml
model:
  encoder: "models/sherpa-onnx-zipformer-bilingual-zh-en/encoder.onnx"
  decoder: "models/sherpa-onnx-zipformer-bilingual-zh-en/decoder.onnx"
  tokens: "models/sherpa-onnx-zipformer-bilingual-zh-en/tokens.txt"
  
decoding:
  method: "streaming"  # 流式解码
  sample_rate: 16000
  
output:
  include_confidence: true  # 返回置信度
  language_detection: true  # 检测中英文
```

**输入/输出**：
- 输入：PCM音频流（16kHz）
- 输出：
  - 中间结果（每100ms一次）：部分识别文本
  - 最终结果：完整识别文本 + ASR置信度 + 语言标签

**性能指标**：
- 流式延迟：100-200ms（相对实时）
- 最终结果延迟：200-500ms（从说话结束到完整结果）
- 内存占用：150-200MB

---

#### 3.1.4 文字转语音 (TTS)

**功能**：将文本转换为自然语音，实时流式播放。

**技术方案**：
- 模型：Matcha-TTS（sherpa-onnx支持）
- 模式：**流式输出**（边生成边播放，降低延迟）
- 音色：可配置选择（预载多个音色模型）

**配置示例**：
```yaml
# config/tts.yaml
model:
  path: "models/matcha-tts-zh"
  sample_rate: 22050  # TTS标准采样率
  
voice_styles:
  default: "female_soft"
  available:
    - "female_soft"      # 女性温柔
    - "female_bright"    # 女性明快
    - "male_normal"      # 男性正常
    - "male_emotional"   # 男性感性
    
streaming:
  enabled: true
  chunk_size: 2048  # samples，约100ms
  
text_format:
  language: "zh"
  max_length: 500  # 单次TTS最大字符数
```

**输入/输出**：
- 输入：UTF-8文本（中英混合支持）
- 输出：PCM音频流（22050Hz, mono），实时流式

**性能指标**：
- 生成延迟：100-300ms（首包）
- 吞吐：约200ms生成1秒语音
- 内存占用：100-150MB

---

#### 3.1.5 音频设备管理

**功能**：管理麦克风和扬声器的输入输出，支持设备选择和切换。

**配置示例**：
```yaml
# config/audio_device.yaml
input:
  device_index: 0  # 0=default，用户可配置
  sample_rate: 16000
  channels: 1
  format: "int16"
  chunk_size: 512  # frames
  
output:
  device_index: 0  # 0=default
  sample_rate: 22050  # TTS采样率
  channels: 1
  format: "float32"
  
device_list:
  # 用户界面列出所有可用设备供选择
  enabled: true
```

**功能需求**：
- 列出所有可用输入/输出设备
- 支持设备热插拔（U盘转接的USB麦克风等）
- 设备可在UI中选择和持久化配置

---

### 3.2 ASR结果处理模块

#### 3.2.1 多维置信度评分

**目的**：不仅看ASR的置信度，综合多个维度给出更可靠的信心评分。

**四个维度**：

| 维度 | 权重 | 计算方法 |
|------|-----|---------|
| **ASR模型置信度** | 30% | sherpa-onnx直接返回的置信度 |
| **热词库匹配度** | 30% | 识别结果中有多少比例的词在热词库中（权重平均） |
| **语言模型合理性** | 20% | 本地轻量LLM对结果的合理性评分（0-1） |
| **音频质量评分** | 20% | 信噪比、频谱分析等音频质量指标 |

**合成公式**：
```
总置信度 = 0.3*ASR_conf + 0.3*热词匹配 + 0.2*LLM合理性 + 0.2*音频质量
```

**阈值策略**：
```
置信度 ≥ 0.82  →  高信心，直接使用
0.75 ≤ 置信度 < 0.82  →  中等信心，本地纠正
0.65 ≤ 置信度 < 0.75  →  低信心，本地纠正+用户确认
置信度 < 0.65  →  极低信心，触发Deepseek API纠正
```

**配置**：
```yaml
# config/confidence_scoring.yaml
weights:
  asr: 0.30
  hotword_match: 0.30
  language_model: 0.20
  audio_quality: 0.20

thresholds:
  direct_use: 0.82
  local_correction: 0.75
  confirmation_required: 0.65
  api_fallback: 0.65
```

---

#### 3.2.2 本地LLM纠正

**目的**：当ASR置信度不够高时，用本地轻量LLM纠正识别错误（特别是热词相关的错误）。

**技术方案**：
- 模型：Qwen2.5-3B（量化版）或DeepSeek-R1-Distill-1.5B
- 部署框架：**llama.cpp**（高性能，M4优化）
- 调用方式：通过REST API（llama.cpp自带HTTP服务器）
- 温度：0.3（低温度，保证纠正稳定性）

**纠正Prompt示例**：
```
用户说的话（识别可能有误）：{asr_result}
当前热词库（按热度排序）：{top_hotwords}
当前对话上下文：{recent_context}

请根据热词库和对话上下文纠正用户的话。
只输出纠正后的文本，不要解释。
```

**集成方式**：
```yaml
# config/local_llm.yaml
model:
  path: "models/qwen2.5-3b-q4_k_m.gguf"
  framework: "llama.cpp"
  api_endpoint: "http://localhost:8000"  # llama.cpp HTTP服务
  
inference:
  temperature: 0.3
  max_tokens: 100
  timeout: 1000  # ms
```

**性能**：
- 推理延迟：500-1000ms（100token）
- 内存占用：2-2.5GB（量化版）

---

### 3.3 热词库模块

#### 3.3.1 热词库架构

**三渠道热词来源**：

1. **RSS实时热搜**（定时异步更新）
   - 订阅微博、知乎、抖音等RSS源
   - 每小时/天自动爬取，提取关键词
   - Deepseek异步总结热词（2小时一次）

2. **用户反馈**（实时学习）
   - 用户纠正识别错误时，自动更新对应热词权重
   - 权重递增策略：weight += 0.1

3. **训练数据**（基础热词）
   - Zipformer和Qwen内置的训练数据中的常用词
   - 权重基准：0.5

#### 3.3.2 热词库数据结构

```python
# 热词库记录结构
hotword_entry = {
    "text": "ChatGPT",  # 热词文本
    "pinyin": "cha te ji pi ti",  # 拼音（辅助ASR纠正）
    "weight": 0.85,  # 权重（0-1）
    "source": "rss_weibo",  # 来源：rss_weibo, user_feedback, training_data
    "timestamp": "2026-05-13T10:30:00",  # 首次添加时间
    "last_used": "2026-05-13T14:20:00",  # 最后使用时间
    "usage_count": 42,  # 被使用的次数
    "ttl_days": 30,  # 存活时间（天），用户常用词延长
}
```

#### 3.3.3 LRU缓存与TTL策略

**保留机制**：
```
基础保留 = 30天（最近30天的热词）
用户反馈 = 延长30天（用户使用过的词不会过期）
热度权重 = usage_count / max_usage * TTL延长系数
```

**淘汰规则**：
```
最大容量：1000条活跃热词
超限时：
  1. 删除已过期（TTL < 0）的热词
  2. 删除权重最低的热词
  3. 保留用户反馈词（永不删除）
```

**配置**：
```yaml
# config/hotword_db.yaml
storage:
  backend: "sqlite"  # 本地SQLite数据库
  path: "data/hotwords.db"
  
cache_policy:
  max_entries: 1000
  ttl_days: 30
  weight_decay_per_day: 0.01  # 每天权重衰减1%
  
update_sources:
  rss:
    enabled: true
    interval_hours: 1
    deepseek_summary_interval: 2  # Deepseek总结间隔（小时）
  
  user_feedback:
    enabled: true
    weight_increment: 0.1
    ttl_extension_days: 30
```

---

#### 3.3.4 RSS热词收集插件

**工作流程**：
```
定时任务（每N小时）
  ↓
[RSS订阅源列表]
  ├─ weibo_trending (微博热搜)
  ├─ zhihu_trending (知乎热搜)
  ├─ douyin_trends (抖音热搜)
  ├─ xiaohongshu_trends (小红书热搜)
  └─ user_custom_sources (用户自定义)
  ↓
拉取RSS feed + 解析
  ↓
关键词提取（分词 + TF-IDF）
  ↓
去重、过滤停用词
  ↓
[Deepseek异步总结]（可选，2小时一次）
  目的：确保提取的关键词真的是热词
  ↓
写入热词库（带source标记）
  ↓
更新完成日志
```

**配置示例**：
```yaml
# plugins/hotword-collector/config.yaml
enabled: true

rss_sources:
  weibo:
    url: "https://rsshub.app/weibo/search/hot"
    update_interval_hours: 1
    
  zhihu:
    url: "https://rsshub.app/zhihu/hot"
    update_interval_hours: 1
    
  douyin:
    url: "https://rsshub.app/douyin/rank/hot"
    update_interval_hours: 2
    
  xiaohongshu:
    url: "https://rsshub.app/xiaohongshu/user_posted/XxxxxXxxx"  # 用户自定义
    update_interval_hours: 2

keyword_extraction:
  method: "jieba_tfidf"  # 分词 + TF-IDF
  stopwords_file: "data/stopwords_zh.txt"
  min_keyword_length: 2
  max_keywords_per_source: 50

deepseek_summary:
  enabled: true
  interval_hours: 2
  prompt: "这是最近的热搜关键词列表，请过滤掉无关的词汇，只保留真正的热词"
  
persistence:
  source_tag: "rss_trending"
  weight: 0.7
```

---

### 3.4 核心对话处理模块

#### 3.4.1 意图理解与插件调用

**工作流程**：
```
[纠正后的ASR文本]
  ↓
[发送给Deepseek]
  输入：
    - 用户输入文本
    - 对话历史（最近N条）
    - 可用插件列表 + 函数签名
  输出：
    - 意图识别
    - Function Call决策（调用哪个插件）
    - 回复文本
  ↓
[如果有Function Call]
  ├─ 检查权限
  ├─ 在沙箱中调用插件
  ├─ 获得结果
  └─ 生成最终回复
  ↓
[TTS播放回复]
```

**对话历史管理**：
- Deepseek支持1M上下文，我们可以：
  - 保存用户整个会话的完整对话历史
  - 不需要压缩，但需要管理：
    - 单次请求的tokens（建议 < 100K）
    - 内存占用（整个对话历史存储在内存）

**配置**：
```yaml
# config/deepseek_api.yaml
api:
  endpoint: "https://api.deepseek.com/v1"
  model: "deepseek-chat"  # 或 deepseek-reasoner for complex tasks
  api_key: "${DEEPSEEK_API_KEY}"  # 环境变量
  
inference:
  temperature: 0.7
  max_tokens: 500
  top_p: 0.9
  
conversation:
  max_history_length: 50  # 保存最近50条对话
  context_window: 100000  # 单次请求的token限制（远小于1M）
  
error_handling:
  timeout: 30  # 秒
  retry_count: 2
  fallback_text: "我遇到了问题，请稍后重试"
```

---

#### 3.4.2 插件系统

**插件架构**：
- 基于MCP（Model Context Protocol）标准
- 支持OpenClaw生态插件
- 用户可自定义插件

**插件权限隔离**：
- 沙箱执行（subprocess + chroot 或容器化）
- 权限声明：哪些资源可以访问（文件、网络、系统调用）
- 审计日志：记录所有插件调用

**内置插件示例**：
```
weather: 天气查询 (OpenClaw支持)
music: 音乐播放 (Spotify/网易云)
search: 网络搜索 (Google/Bing)
note: 笔记记录
calendar: 日历管理
news: 新闻推荐
```

**插件调用流程**：
```
Deepseek返回：
{
  "action": "function_call",
  "function": {
    "name": "weather",
    "arguments": {
      "city": "北京",
      "period": "7day"
    }
  }
}
  ↓
[权限检查] 该插件有网络权限吗？
  ↓ Yes
[沙箱执行] 调用 plugins/weather/run.py
  ↓
[结果返回] 天气数据
  ↓
[生成回复] Deepseek整合结果生成自然语言回复
```

**配置**：
```yaml
# config/plugins.yaml
sandboxing:
  enabled: true
  method: "subprocess"  # subprocess, docker, vm
  timeout_seconds: 10
  memory_limit_mb: 256
  
plugins:
  weather:
    enabled: true
    path: "plugins/weather"
    permissions:
      - network
      - read_config
    config:
      api_key: "${WEATHER_API_KEY}"
      
  music:
    enabled: true
    path: "plugins/music"
    permissions:
      - network
      - local_audio
    config:
      service: "netease_cloud"
      
  user_plugins:
    enabled: true
    path: "plugins/custom"
    permissions: []  # 用户自定义，需显式声明
    sandboxing: true
```

---

### 3.5 用户界面与配置

#### 3.5.1 Web Dashboard（后端服务）

**功能**：
- 系统配置（模型选择、音频设备、阈值调整）
- 对话历史查看
- 热词库管理（查看、添加、删除、权重调整）
- 日志查看
- 插件管理（启用/禁用、权限管理）

**技术栈**：
- 后端：Python Flask/FastAPI
- 前端：React/Vue
- 通信：REST API + WebSocket（实时日志）

**API示例**：
```
GET /api/config/audio
  返回当前音频设备配置和可用设备列表

POST /api/config/audio
  更新音频设备设置

GET /api/hotwords
  获取当前热词库

POST /api/hotwords/manual
  用户手动添加热词

DELETE /api/hotwords/{id}
  删除热词

GET /api/conversations
  获取对话历史

POST /api/settings/confidence-thresholds
  配置置信度阈值

GET /api/system/status
  系统状态（内存、CPU、模型加载状态）
```

#### 3.5.2 系统菜单栏驻留（Electron App）

**功能**：
- Mac系统菜单栏中的快速入口
- 显示当前状态（唤醒状态、网络连接）
- 快速打开Dashboard
- 快速停止当前对话

---

## 4. 实时交互流程设计

### 4.1 完整的6阶段流程

```
┌─────────────────────────────────────────────────────────┐
│ 阶段1: 唤醒等待                                         │
├─────────────────────────────────────────────────────────┤
│ 状态: 后台待机，持续KWS监听                             │
│ 输入: 原始麦克风音频流                                  │
│ 处理:                                                    │
│   • Keyword Spotting检测唤醒词                          │
│   • VAD辅助减少误唤醒                                  │
│ 输出: 唤醒词检测事件 (confidence > 0.5)                │
│ 动作: → 进入阶段2                                       │
│ 性能: CPU占用 <5%，延迟 100-300ms                      │
└─────────────────────────────────────────────────────────┘
                         ↓
┌─────────────────────────────────────────────────────────┐
│ 阶段2: 用户说话（ASR识别）                              │
├─────────────────────────────────────────────────────────┤
│ 状态: 主动监听，显示UI反馈                              │
│ 输入: 原始麦克风音频流                                  │
│ 处理:                                                    │
│   • VAD检测语音段 (speech_start / speech_end)          │
│   • 流式ASR解码（每100ms返回中间结果）                 │
│   • UI实时显示识别中间结果                              │
│ 输出:                                                    │
│   • 中间结果 (每100ms)：部分识别文本                   │
│   • 最终结果 (说话结束)：完整文本 + ASR置信度          │
│ 判定说话结束: VAD无语音 + 超时(1.5-2.5s)              │
│ 动作: → 进入阶段3                                       │
│ 性能: CPU占用 40-50%，内存 150-200MB                   │
└─────────────────────────────────────────────────────────┘
                         ↓
┌─────────────────────────────────────────────────────────┐
│ 阶段3: ASR结果处理与置信度评估                          │
├─────────────────────────────────────────────────────────┤
│ 输入: ASR最终结果 + ASR置信度                           │
│ 处理:                                                    │
│   ① 多维置信度评分 (4个维度)                           │
│   ② 查询热词库匹配度                                   │
│   ③ 调用本地Qwen评估语言合理性                         │
│   ④ 计算综合置信度                                     │
│                                                          │
│ 置信度分支:                                             │
│   • ≥ 0.82: 高信心，直接使用 → 跳到阶段5             │
│   • 0.75-0.82: 中等信心，本地纠正+确认                │
│   • 0.65-0.75: 低信心，本地纠正+用户确认              │
│   • < 0.65: 极低信心，触发Deepseek API纠正            │
│                                                          │
│ 输出: 可信度较高的文本 + 确认需求标志                  │
│ 性能: 100-500ms                                         │
└─────────────────────────────────────────────────────────┘
                         ↓
         [置信度分支①: 直接使用]
                或
         [置信度分支②/③: 本地纠正]
                或
         [置信度分支④: Deepseek纠正]
                
┌─────────────────────────────────────────────────────────┐
│ 阶段3.1: 本地LLM纠正（可选）                            │
├─────────────────────────────────────────────────────────┤
│ 触发条件: 置信度 0.65-0.82                             │
│ 输入:                                                    │
│   • ASR识别结果                                        │
│   • 热词库 (Top 50)                                    │
│   • 对话上下文                                         │
│ 处理: Qwen2.5-3B(量化) 热词纠正 (T=0.3)               │
│ 输出: 纠正后的文本 + 纠正置信度                         │
│ 动作:                                                    │
│   • 如果纠正置信度 ≥ 0.75 → TTS确认后使用             │
│   • 如果纠正置信度 < 0.75 → 触发Deepseek             │
│ 性能: 500-1000ms (100token)                           │
└─────────────────────────────────────────────────────────┘
                         ↓
┌─────────────────────────────────────────────────────────┐
│ 阶段3.2: 用户确认（如果需要）                          │
├─────────────────────────────────────────────────────────┤
│ 触发条件: 本地纠正置信度 0.65-0.80                     │
│ 交互: TTS播报确认 "我听到你说的是：[文本]，对吗？"     │
│ 用户回复:                                               │
│   • "是" / "对" → 确认正确 → 更新热词库 → 进入阶段4   │
│   • "不是" / "不对" → 确认错误 → 触发Deepseek         │
│ 超时: 5秒无回复 → 默认为正确 (可配置)                  │
│ 性能: 取决于用户响应 (1-10s)                          │
└─────────────────────────────────────────────────────────┘
                或
┌─────────────────────────────────────────────────────────┐
│ 阶段3.3: Deepseek API纠正（网络调用）                   │
├─────────────────────────────────────────────────────────┤
│ 触发条件: 本地纠正失败 或 置信度 < 0.65                │
│ 请求:                                                    │
│   • ASR原始结果 (或本地纠正失败信息)                   │
│   • 对话上下文                                         │
│   • Prompt: "用户想说什么？请纠正这句话"               │
│ 响应:                                                    │
│   • 纠正后的文本                                       │
│   • 意图理解                                           │
│   • 函数调用决策 (如果需要)                            │
│ 网络故障降级: 语音播报错误 "我没听清，请重试"          │
│ 性能: 2-5s (取决于网络和API延迟)                      │
└─────────────────────────────────────────────────────────┘
                         ↓
┌─────────────────────────────────────────────────────────┐
│ 阶段4: 意图理解与插件调用                               │
├─────────────────────────────────────────────────────────┤
│ 输入: 处理完的用户文本 + 对话历史                       │
│ 处理 (Deepseek Function Calling):                      │
│   ① 理解用户意图                                      │
│   ② 判断是否需要调用插件                              │
│   ③ 如果需要，返回function_call指令                  │
│                                                          │
│ 分支A: 直接回答                                        │
│   • Deepseek返回自然语言回复                          │
│   • → 进入阶段5 (TTS播放)                             │
│                                                          │
│ 分支B: 调用插件                                        │
│   • Deepseek返回: {"action": "weather", "args": {...}}│
│   • 权限检查 → 沙箱执行 → 获得结果                    │
│   • Deepseek整合结果生成最终回复                      │
│   • → 进入阶段5 (TTS播放)                             │
│                                                          │
│ 错误处理:                                               │
│   • 插件执行失败 → 语音通知用户                       │
│   • 权限拒绝 → 语音通知用户                           │
│ 性能: 2-5s (Deepseek API)                             │
└─────────────────────────────────────────────────────────┘
                         ↓
┌─────────────────────────────────────────────────────────┐
│ 阶段5: TTS播放                                          │
├─────────────────────────────────────────────────────────┤
│ 输入: 待播放的文本 + 音色配置                           │
│ 处理:                                                    │
│   • Matcha-TTS流式生成语音（每100ms一个chunk）        │
│   • 音频设备实时播放                                   │
│   • UI显示"正在播放"状态                               │
│ 可中断: VAD检测到新语音 → 立即停止播放 → 进入阶段2    │
│ 输出: 扬声器音频                                        │
│ 性能:                                                    │
│   • 首包延迟: 100-300ms                               │
│   • 总播放时间: 文本长度 * 0.5-1s                    │
│ 动作: → 进入阶段6                                       │
└─────────────────────────────────────────────────────────┘
                         ↓
┌─────────────────────────────────────────────────────────┐
│ 阶段6: 对话继续或结束                                   │
├─────────────────────────────────────────────────────────┤
│ 状态: TTS播放完成                                       │
│ 用户可能:                                               │
│   ① 继续说话（同一轮对话） → 回到阶段2 (VAD检测新语音)│
│   ② 停顿2.5秒 → 阶段2超时 → 返回阶段1 (等待唤醒)    │
│   ③ 说新的唤醒词 → 重新启动 (阶段1)                  │
│                                                          │
│ 对话历史管理:                                           │
│   • 保存用户输入 + 系统回复                            │
│   • 保留最近50条对话 (可配置)                         │
│   • 用于下一轮对话的上下文                            │
│ 性能: 实时完成                                          │
└─────────────────────────────────────────────────────────┘
```

### 4.2 端到端性能目标

| 阶段 | 操作 | 目标延迟 | 说明 |
|------|------|---------|------|
| 1 | KWS唤醒 | 100-300ms | 检测延迟 |
| 2 | ASR识别 | 500-2000ms | 取决于用户说话长度 |
| 3 | 置信度评分 | 100-500ms | 多维评分 + 热词查询 |
| 3.1 | 本地纠正 | 500-1000ms | Qwen推理 |
| 3.2 | 用户确认 | 1-10s | 取决于用户响应 |
| 3.3 | Deepseek纠正 | 2-5s | 网络API调用 |
| 4 | 意图理解 | 2-5s | Deepseek API |
| 5 | TTS生成 | 100-300ms (首包) | 流式输出 |
| **总计** | **完整流程** | **6-8s** | 从说话到播放 |

---

## 5. 数据存储与隐私

### 5.1 本地存储结构

```
~/.voice_assistant/
├── models/                      # 所有模型文件（不外传）
│   ├── sherpa-onnx/
│   │   ├── asr-zipformer/
│   │   ├── keyword-spotting/
│   │   ├── vad-silero/
│   │   └── tts-matcha/
│   └── local_llm/
│       └── qwen2.5-3b-q4_k_m.gguf
│
├── data/                        # 用户数据（本地存储）
│   ├── hotwords.db              # SQLite热词库
│   ├── conversations.db         # 对话历史
│   ├── system_config.yaml       # 系统配置
│   └── user_preferences.json    # 用户偏好
│
├── cache/                       # 缓存（临时）
│   ├── audio_temp/              # 临时音频缓存
│   └── tts_cache/               # TTS生成缓存
│
└── logs/                        # 日志（可选）
    ├── system.log
    ├── asr.log
    └── api_calls.log
```

### 5.2 数据隐私政策

**原则**：本地优先，用户数据不外泄

| 数据类型 | 存储位置 | 外泄条件 | 隐私保护 |
|---------|---------|---------|---------|
| 语音录音 | 本地内存（临时） | 否 | 处理后即删除 |
| ASR识别结果 | 本地SQLite | 否 | 本地加密存储 |
| 对话历史 | 本地SQLite | 否 | 本地加密存储 |
| 热词库 | 本地SQLite | 否 | 本地存储 |
| Deepseek API请求 | Deepseek服务器 | 是 | 用户输入和意图 |
| 插件调用数据 | 取决于插件 | 可能 | 用户需显式授权 |

**用户可配置**：
- 对话历史是否开启自动删除（N天后自动清理）
- 是否使用Deepseek API（可完全离线使用）
- 哪些插件可以访问哪些权限

### 5.3 安全考虑

**威胁模型**：
1. 本地权限提升攻击
2. 插件恶意代码执行
3. Deepseek API密钥泄露

**防御措施**：
1. 文件权限管理（只有当前用户可读写）
2. 插件沙箱隔离（subprocess + 权限白名单）
3. API密钥加密存储（不硬编码）

---

## 6. 配置系统

所有配置都通过YAML文件集中管理，支持UI编辑并持久化：

```
config/
├── application.yaml             # 应用全局配置
├── audio_device.yaml            # 音频设备配置
├── asr.yaml                     # ASR模型配置
├── vad.yaml                     # VAD模型配置
├── tts.yaml                     # TTS模型配置
├── keyword_spotting.yaml        # 唤醒词配置
├── deepseek_api.yaml            # Deepseek API配置
├── local_llm.yaml               # 本地LLM配置
├── hotword_db.yaml              # 热词库配置
├── plugins.yaml                 # 插件配置
└── ui_preferences.yaml          # UI偏好设置
```

所有参数都支持在Web Dashboard中修改，修改后立即生效或下次启动生效（取决于参数类型）。

---

## 7. 错误处理与降级

### 7.1 常见错误场景

| 场景 | 症状 | 处理策略 |
|------|------|---------|
| 网络故障 | Deepseek API超时 | 语音播报"网络连接失败，请检查网络" |
| 麦克风问题 | 无法获取音频 | UI提示"请检查麦克风连接" |
| 本地LLM崩溃 | 纠正进程失败 | 自动重启，失败则跳过纠正 |
| TTS生成失败 | 音频生成失败 | 文字显示在UI上，语音通知失败 |
| 插件权限拒绝 | 插件无权访问资源 | 语音通知"没有权限调用此功能" |
| ASR识别失败 | 超时或模型错误 | 语音播报"没听清，请重试" |

### 7.2 网络故障降级

当Deepseek API不可用时的降级策略：
1. 如果ASR置信度 ≥ 0.82，直接使用
2. 如果本地LLM可用，用本地纠正
3. 其他情况，语音播报错误并询问是否重试

---

## 8. 开发路线图（12周）

### Phase 1: 核心语音处理（第1-3周）
- [ ] 集成sherpa-onnx（ASR、VAD、KWS、TTS）
- [ ] 音频设备管理和配置
- [ ] 基础KWS唤醒流程
- [ ] 流式ASR和TTS实现

### Phase 2: 热词与纠正系统（第4-6周）
- [ ] 热词库设计和实现（SQLite）
- [ ] 多维置信度评分算法
- [ ] 本地LLM纠正集成（llama.cpp）
- [ ] RSS热词收集插件

### Phase 3: 对话与插件系统（第7-9周）
- [ ] Deepseek API集成（对话管理）
- [ ] 插件系统框架（沙箱隔离）
- [ ] Function Calling实现
- [ ] OpenClaw插件适配

### Phase 4: UI与配置（第10-11周）
- [ ] Web Dashboard（Flask/FastAPI + React）
- [ ] 配置管理UI
- [ ] 日志查看和热词管理
- [ ] Electron菜单栏驻留

### Phase 5: 测试与优化（第12周）
- [ ] 集成测试和压力测试
- [ ] 性能优化（内存、延迟）
- [ ] 用户体验调整
- [ ] 文档和部署脚本

---

## 9. 技术栈总结

| 组件 | 技术方案 | 理由 |
|------|---------|------|
| **语音处理** | sherpa-onnx | 开源、离线、M4优化、功能全 |
| **ASR模型** | Zipformer | 中英混合、轻量、准确 |
| **TTS模型** | Matcha-TTS | 音质好、流式输出 |
| **本地LLM框架** | llama.cpp | 高性能、低延迟、M4优化 |
| **本地LLM模型** | Qwen2.5-3B | 最新、中文优化、知识库新 |
| **远程LLM** | Deepseek API | 强大、1M上下文、国内友好 |
| **热词库** | SQLite | 轻量、支持本地查询 |
| **插件系统** | MCP标准 | 开放、易扩展、OpenClaw兼容 |
| **后端框架** | FastAPI | 高性能、异步支持 |
| **前端框架** | React | 组件化、用户体验好 |
| **桌面应用** | Electron | 跨平台、Mac原生体验 |
| **配置管理** | YAML | 易读、易维护 |

---

## 10. 参考资源

- [sherpa-onnx GitHub](https://github.com/k2-fsa/sherpa-onnx)
- [Deepseek API文档](https://api.deepseek.com)
- [llama.cpp GitHub](https://github.com/ggerganov/llama.cpp)
- [RSSHub中文路由](https://github.com/DIYgod/RSSHub)
- [OpenClaw插件市场](https://openclaw.io)

