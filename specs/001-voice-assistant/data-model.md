# Data Model: Mac Mini 智慧语音助手

**Created**: 2026-05-13 | **Plan**: [plan.md](plan.md)

## Entities

### WakeWord

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| text | string | required, max 20 chars | 唤醒词文本 |
| confidence_threshold | float | 0.0-1.0, default 0.5 | 唤醒检测置信度阈值 |
| feedback_type | enum | "tts" or "chime" | 唤醒反馈方式 |
| feedback_text | string | required if tts, max 100 chars | TTS反馈文本（如"请说"） |
| chime_id | string | required if chime | 系统提示音标识 |

### Conversation

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| id | uuid | primary key | 对话唯一标识 |
| user_raw_text | string | required | 用户原始ASR识别文本 |
| corrected_text | string | nullable | 纠正后的文本 |
| final_text | string | required | 最终使用的文本 |
| confidence_score | float | 0.0-1.0 | 综合置信度评分 |
| correction_method | enum | "none", "local", "user_confirm", "remote" | 使用的纠正策略 |
| plugin_called | string | nullable | 被调用的插件名称 |
| reply_text | string | required | 系统回复文本 |
| audio_quality_score | float | 0.0-1.0 | 音频质量评分 |
| created_at | datetime | auto | 创建时间戳 |
| expires_at | datetime | per retention policy | 过期时间（自动清理） |

### Hotword

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| id | integer | primary key, autoincrement | 热词唯一ID |
| text | string | required, unique | 热词文本 |
| pinyin | string | nullable | 拼音表示 |
| weight | float | 0.0-1.0, default 0.5 | 权重 |
| source | enum | "preset", "rss_weibo", "rss_zhihu", "rss_douyin", "user_feedback", "training_data" | 来源 |
| created_at | datetime | auto | 首次添加时间 |
| last_used_at | datetime | auto | 最后使用时间 |
| usage_count | integer | default 0 | 使用次数 |
| ttl_days | integer | default 30 | 存活天数 |
| permanent | boolean | default false | 用户反馈后永久保留 |

**State transitions**:
- `preset` (weight=0.5) → RSS collection adds same word → weight overridden by RSS (0.7)
- Any source → user feedback confirms → `permanent=true`, weight += 0.1, ttl_days += 30
- TTL expires AND not `permanent` → deleted
- Max 1000 entries exceeded → delete lowest weight among expired (ttl<0), non-permanent

### Plugin

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| name | string | primary key, slug format | 插件唯一名称 |
| version | string | semver | 版本号 |
| description | string | required | 功能描述 |
| permissions | array[string] | enum: "network", "filesystem", "audio" | 权限声明 |
| entrypoint | string | path relative to plugin dir | 入口脚本 |
| config_schema | json | required | 配置项定义 |
| config | json | required | 当前配置值 |
| enabled | boolean | default true | 是否启用 |
| installed_at | datetime | auto | 安装时间 |

### SystemConfig

Key-value store for global parameters. Keys:

| Key | Type | Default | Description |
|-----|------|---------|-------------|
| audio_input_device | integer | 0 | 输入设备索引 |
| audio_output_device | integer | 0 | 输出设备索引 |
| voice_style | string | "female_soft" | TTS音色 |
| confidence_direct | float | 0.82 | 直接使用阈值 |
| confidence_local | float | 0.75 | 本地纠正阈值 |
| confidence_confirm | float | 0.65 | 用户确认阈值 |
| silence_timeout | float | 2.5 | 静默超时(秒) |
| confirmation_timeout | float | 5.0 | 用户确认超时(秒) |
| max_speech_duration | float | 30.0 | 最大单次说话时长(秒) |
| history_retention_days | integer | 30 | 对话保留天数(7/30/90/-1) |
| rss_collection_enabled | boolean | true | 启用RSS热词收集 |
| rss_collection_interval | integer | 60 | RSS收集间隔(分钟) |

### AudioQualitySnapshot (Transient)

| Field | Type | Description |
|-------|------|-------------|
| conversation_id | uuid | 关联对话 |
| snr_estimate | float | 信噪比估计(dB) |
| noise_level | enum | "quiet", "moderate", "loud" | 环境噪音等级 |
| clipping_detected | boolean | 是否检测到削波 |
| timestamp | datetime | 采集时间 |

## Relationships

```
WakeWord (1) ──── configures ──── SystemConfig (1)

Conversation (N) ──── has ──── (1) AudioQualitySnapshot

Hotword (N) ──── matched in ──── Conversation (N)

Plugin (N) ──── called by ──── Conversation (N)
```
