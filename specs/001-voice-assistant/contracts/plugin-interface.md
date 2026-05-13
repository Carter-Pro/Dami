# Plugin Interface Contract

**Protocol**: MCP-compatible subprocess execution
**Language**: Python (run.py entry point)

## Plugin Manifest (plugin.yml)

```yaml
name: weather                    # Unique slug identifier
version: "1.0.0"                 # Semantic version
description: "查询天气信息"       # Chinese description for LLM context
author: ""
permissions:                     # Requested permissions
  - network
  - filesystem                   # Optional: "network", "filesystem", "audio"
config_schema:                   # JSON Schema for config validation
  api_key:
    type: string
    description: "天气API密钥"
    default: ""
  default_city:
    type: string
    default: "北京"
args_schema:                     # JSON Schema for function arguments
  type: object
  properties:
    city:
      type: string
      description: "城市名称"
    period:
      type: string
      enum: ["today", "3day", "7day"]
      default: "today"
  required: ["city"]
```

## Execution Contract

**Caller (voice_core)**:
```python
result = subprocess.run(
    ["python3", f"plugins/{plugin_name}/run.py"],
    input=json.dumps({
        "args": {"city": "北京", "period": "today"},
        "config": {"api_key": "...", "default_city": "北京"}
    }),
    capture_output=True,
    timeout=10,           # FR: 10s timeout
    text=True
)
```

**Plugin (run.py)** — stdout contract:
```text
Format: NDJSON (one JSON object per line)
  Line 1: { "status": "running" | "error" }
  Line 2 (if success): { "status": "done", "result": <any> }
  Line 2 (if error): { "status": "error", "message": "..." }
```

Exit code: 0 (success), 1 (error)

## Example Plugin

```python
# plugins/weather/run.py
import sys, json

def main():
    input_data = json.loads(sys.stdin.read())
    args = input_data["args"]
    config = input_data["config"]

    city = args.get("city", config.get("default_city", "北京"))
    period = args.get("period", "today")

    # Plugin logic here...
    result = {"city": city, "temperature": "25°C", "condition": "晴"}

    print(json.dumps({"status": "running"}))
    print(json.dumps({"status": "done", "result": result}))

if __name__ == "__main__":
    main()
```

## Sandbox Rules

| Permission | Allowed | Denied |
|-----------|---------|--------|
| network | Socket connections to any host | None |
| filesystem | Read/write within `plugins/{name}/` | Read/write outside plugin dir |
| audio | Access audio devices via voice_core API | Direct device access |
| (none) | stdin/stdout only | Network, filesystem, subprocess |

Voice-core enforces permissions before execution. Plugins requesting unapproved permissions are rejected with voice prompt "没有权限调用此功能".
