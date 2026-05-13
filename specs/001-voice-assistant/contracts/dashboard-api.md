# Dashboard API Contract

**Service**: dashboard_api
**Protocol**: REST + WebSocket (JSON)
**Base URL**: `http://localhost:9090/api`

## REST Endpoints

### System Status

```text
GET /system/status
→ 200 { cpu_percent, memory_mb, models: { kws, asr, tts, llm }, network_online, uptime_seconds }
```

### Audio Devices

```text
GET /audio/devices
→ 200 { input: [{index, name, sample_rate, channels}], output: [...] }

PUT /audio/device
← { type: "input"|"output", device_index: int }
→ 200 { updated: true }
→ 400 { error: "Device index out of range" }
```

### Hotwords

```text
GET /hotwords?sort=weight&order=desc&limit=100&offset=0
→ 200 { total, items: [{id, text, pinyin, weight, source, usage_count, created_at}] }

POST /hotwords
← { text: string, pinyin?: string, weight?: float }
→ 201 { id, text, weight }
→ 409 { error: "Hotword already exists" }

DELETE /hotwords/{id}
→ 200 { deleted: true }
→ 404 { error: "Hotword not found" }
```

### Conversations

```text
GET /conversations?limit=50&offset=0
→ 200 { total, items: [{id, user_raw_text, corrected_text, final_text, confidence_score, reply_text, created_at}] }

DELETE /conversations/{id}
→ 200 { deleted: true }
```

### Configuration

```text
GET /config
→ 200 { config: { ...SystemConfig keys } }

PUT /config
← { key: value, ... }
→ 200 { updated: [key, ...] }
→ 400 { error: "Invalid value for key: X" }
```

### Plugins

```text
GET /plugins
→ 200 { plugins: [{name, version, description, enabled, permissions}] }

PUT /plugins/{name}/toggle
← { enabled: bool }
→ 200 { name, enabled }
→ 404 { error: "Plugin not found" }

POST /plugins/install
← { source: "local", path: string }
→ 201 { name, version }
→ 400 { error: "Invalid plugin manifest" }
```

## WebSocket Events

```text
WS /ws/status
Server → Client events:
  - { type: "status", data: { cpu, memory, state, uptime } }
  - { type: "state_change", data: { from, to } }
  - { type: "error", data: { message, timestamp } }
  - { type: "conversation", data: { id, status: "asr"|"scoring"|"correcting"|"replying"|"done" } }
```
