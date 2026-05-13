# LLM Service IPC Contract

**Service**: llm_service (llama.cpp HTTP server)
**Protocol**: OpenAI-compatible REST API
**Base URL**: `http://localhost:8000/v1`

## Endpoints Used

### Chat Completions (Correction Mode)

```text
POST /chat/completions
← {
    model: "qwen2.5-3b",
    messages: [
      { role: "system", content: "你是一个语音识别纠正助手。根据热词库和对话上下文纠正用户的语音识别结果。只输出纠正后的文本，不要解释。" },
      { role: "user", content: "用户说的可能是：{asr_result}\n热词库参考：{hotwords}\n上下文：{context}" }
    ],
    temperature: 0.3,
    max_tokens: 100
  }
→ 200 {
    choices: [{ message: { content: "纠正后的文本" } }],
    usage: { prompt_tokens, completion_tokens }
  }
```

### Chat Completions (Language Model Reasonability)

```text
POST /chat/completions
← {
    model: "qwen2.5-3b",
    messages: [
      { role: "system", content: "评估以下中文文本的语言合理性和语义通顺度，只输出0到1之间的一个浮点数。" },
      { role: "user", content: "{asr_result}" }
    ],
    temperature: 0.1,
    max_tokens: 5
  }
→ 200 { choices: [{ message: { content: "0.87" } }] }
```

## Health Check

```text
GET /health
→ 200 { status: "ok", model_loaded: true }
→ 503 { status: "loading", model_loaded: false }
```

## Error Handling

- Connection refused → llm_service process not started → voice_core logs error, skips local correction
- Timeout (>1000ms) → correction skipped, confidence score uses ASR + hotword only
- Model OOM → llm_service crashes → voice_core detects via health check, restarts process
