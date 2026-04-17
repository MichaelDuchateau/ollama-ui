"""Load and persist UI settings to settings.json."""

import json
from pathlib import Path

SETTINGS_PATH = Path(__file__).parent.parent / "settings.json"

DEFAULTS = {
    "connection": {
        "base_url": "http://localhost:11434",
        "timeout": 30,
    },
    "defaults": {
        "model": "",
        "system_prompt": "You are a helpful assistant.",
    },
    "generation": {
        "temperature": 0.8,
        "top_p": 0.9,
        "top_k": 40,
        "num_predict": 512,
        "seed": 0,
        "repeat_penalty": 1.1,
        "num_ctx": 2048,
    },
    "ui": {
        "show_token_stats": True,
        "streaming": True,
    },
}


def load() -> dict:
    if not SETTINGS_PATH.exists():
        return json.loads(json.dumps(DEFAULTS))
    try:
        with open(SETTINGS_PATH) as f:
            saved = json.load(f)
        # Deep-merge saved over defaults so new keys appear automatically
        merged = json.loads(json.dumps(DEFAULTS))
        for section, values in saved.items():
            if section in merged and isinstance(values, dict):
                merged[section].update(values)
            else:
                merged[section] = values
        return merged
    except Exception:
        return json.loads(json.dumps(DEFAULTS))


def save(settings: dict) -> None:
    with open(SETTINGS_PATH, "w") as f:
        json.dump(settings, f, indent=2)


def reset() -> dict:
    s = json.loads(json.dumps(DEFAULTS))
    save(s)
    return s
