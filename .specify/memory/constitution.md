<!--
  Sync Impact Report
  ==================
  Version change: N/A → 1.0.0 (initial ratification)
  Modified principles: N/A (initial creation)
  Added sections:
    - Core Principles (5 principles)
    - Technical Constraints
    - Development Workflow
    - Governance
  Removed sections: N/A
  Templates requiring updates:
    - .specify/templates/plan-template.md ✅ compatible (Constitution Check gate present)
    - .specify/templates/spec-template.md ✅ compatible (no constitution-specific sections)
    - .specify/templates/tasks-template.md ✅ compatible (no constitution-specific sections)
  Follow-up TODOs: None
-->

# 智慧语音助手 Constitution

## Core Principles

### I. 离线优先 (Offline-First)

语音识别(ASR)、语音合成(TTS)、唤醒词检测(KWS)和本地LLM纠正全部本地执行，无网络时正常运作。意图理解和回复生成依赖远程LLM，网络故障时语音提示"网络不可用，请稍后重试"后返回待机。网络仅用于增强功能（Deepseek远程纠正、插件调用、RSS热词收集），网络故障时系统必须优雅降级而非崩溃。

**Why**: 用户隐私和系统可靠性要求核心语音处理不依赖网络。设计文档明确约束"网络故障时语音播报错误，不崩溃"。

### II. 隐私第一 (Privacy First)

用户语音数据仅在内存中临时处理，处理后立即删除。ASR识别结果和对话历史本地加密存储(SQLite)。Deepseek API请求仅发送必要的纠正文本和意图信息。插件调用需用户显式授权权限。所有数据存储位于`~/.voice_assistant/`，不外泄。

**Why**: 设计文档要求"除了必要的远程LLM和插件调用，所有数据本地存储"，用户数据不外泄。

### III. 低延迟响应 (Low-Latency Pipeline)

端到端响应时间（从用户说话结束到TTS开始播放）MUST控制在6-8秒以内。每个处理阶段有明确的延迟预算：ASR流式识别200-500ms、置信度评分100-500ms、本地纠正500-1000ms、远程纠正2-5s、TTS首包100-300ms。模块设计MUST优先考虑流式处理以降低感知延迟。

**Why**: 设计文档定义"端到端响应 < 6-8秒"为核心约束，过长的等待会破坏语音交互的自然感。

### IV. 自适应学习 (Self-Learning Hotword System)

热词库MUST支持三种来源的持续更新：RSS热搜自动收集（定时异步）、用户纠正反馈（实时学习权重递增）、模型训练数据（基础热词）。热词权重动态调整，用户反馈词永不淘汰。系统MUST在识别结果置信度不足时自动利用热词库进行纠正。

**Why**: 设计文档定义"零维护热词库"为核心体验目标，系统需自我进化以减少用户手动干预。

### V. 模块化与可扩展 (Modularity & Extensibility)

系统MUST保持模块间清晰边界：语音处理(sherpa-onnx)、ASR结果处理、热词库管理、LLM推理、插件系统各自独立。插件系统基于MCP标准，支持OpenClaw生态，在沙箱中隔离执行。所有模块通过配置驱动(YAML)，支持运行时热更新。

**Why**: 设计文档定义了独立模块架构和"即插即用插件"目标。模块化确保各组件可独立测试、替换和演进。

## Technical Constraints

| 约束项 | 要求 |
|-------|------|
| 目标硬件 | Mac mini M4, 16GB RAM |
| 语言支持 | 中文为主（普通话非标准）、英文为辅、混合识别 |
| 内存限制 | 所有模型总占用 < 12GB（含ASR 200MB/TTS 150MB/本地LLM 2.5GB） |
| CPU占用 | 待机(KWS) <5%，主动ASR 40-50% |
| 音频采样率 | 输入: 16kHz mono int16，输出: 22050Hz mono float32 |
| 配置格式 | YAML，所有参数可在Web Dashboard中修改 |
| 数据存储 | SQLite本地加密存储，路径 `~/.voice_assistant/` |
| 插件沙箱 | subprocess + 权限白名单，超时10s，内存限制256MB |

## Development Workflow

- **技术栈锁定**: 语音处理(sherpa-onnx)、ASR模型(Zipformer)、TTS(Matcha-TTS)、本地LLM框架(llama.cpp)、本地LLM模型(Qwen2.5-3B量化)、远程LLM(Deepseek API)、后端(FastAPI)、前端(React)、桌面(Electron)
- **开发阶段**: 按12周路线图分5个Phase推进（核心语音→热词纠正→对话插件→UI配置→测试优化）
- **测试要求**: 集成测试覆盖核心交互流程（唤醒→ASR→纠正→TTS），插件调用需沙箱安全测试
- **错误处理**: 所有外部依赖（网络、模型、插件）必须有降级策略，不得因单个组件失败导致系统崩溃
- **配置管理**: 所有可调参数通过YAML文件暴露，支持Web Dashboard编辑，修改后立即生效或下次启动生效

## Governance

本Constitution是项目架构决策的最高准则，所有设计文档(spec/plan/tasks)和代码实现MUST遵守上述原则。

**修正流程**:
1. 提出修正建议并说明理由
2. 评估对现有模块和模板的影响
3. 更新Constitution版本号（语义版本规则：MAJOR为原则删除/重新定义，MINOR为新增原则/章节，PATCH为措辞修正）
4. 同步更新受影响的模板文件(spec/plan/tasks)和设计文档

**合规审核**: 每个Phase完成后必须对照Constitution检查是否偏离原则。plan.md中的"Constitution Check"门禁必须在Phase 0研究前通过。

**版本**: 1.0.1 | **批准**: 2026-05-13 | **最后修正**: 2026-05-13
