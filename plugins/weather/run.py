#!/usr/bin/env python3
"""Weather plugin — lookup weather data. Per contracts/plugin-interface.md."""
import json
import sys


def main() -> None:
    input_data = json.loads(sys.stdin.read())
    args = input_data.get("args", {})
    config = input_data.get("config", {})
    city = args.get("city", config.get("default_city", "北京"))

    print(json.dumps({"status": "running"}))

    # Mock weather data (replace with real API call)
    result = {
        "city": city,
        "temperature": "22°C",
        "condition": "晴",
        "humidity": "45%",
        "wind": "东北风 3级",
    }
    print(json.dumps({"status": "done", "result": result}))


if __name__ == "__main__":
    main()
