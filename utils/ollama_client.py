"""Thin wrapper around the Ollama REST API."""

import json
import requests

BASE_URL = "http://localhost:11434"


def is_running() -> bool:
    try:
        r = requests.get(f"{BASE_URL}/api/version", timeout=2)
        return r.status_code == 200
    except requests.exceptions.ConnectionError:
        return False


def get_version() -> str:
    r = requests.get(f"{BASE_URL}/api/version", timeout=2)
    return r.json().get("version", "unknown")


def list_models() -> list[dict]:
    r = requests.get(f"{BASE_URL}/api/tags", timeout=5)
    r.raise_for_status()
    return r.json().get("models", [])


def list_running() -> list[dict]:
    r = requests.get(f"{BASE_URL}/api/ps", timeout=5)
    r.raise_for_status()
    return r.json().get("models", [])


def show_model(name: str) -> dict:
    r = requests.post(f"{BASE_URL}/api/show", json={"model": name}, timeout=5)
    r.raise_for_status()
    return r.json()


def delete_model(name: str) -> None:
    r = requests.delete(f"{BASE_URL}/api/delete", json={"model": name}, timeout=10)
    r.raise_for_status()


def pull_model(name: str):
    """Yields progress dicts while pulling a model."""
    with requests.post(
        f"{BASE_URL}/api/pull",
        json={"model": name, "stream": True},
        stream=True,
        timeout=600,
    ) as r:
        r.raise_for_status()
        for line in r.iter_lines():
            if line:
                yield json.loads(line)


def chat_stream(model: str, messages: list[dict], options: dict | None = None):
    """Yields content chunks from a streaming chat completion."""
    payload = {"model": model, "messages": messages, "stream": True}
    if options:
        payload["options"] = options
    with requests.post(
        f"{BASE_URL}/api/chat",
        json=payload,
        stream=True,
        timeout=300,
    ) as r:
        r.raise_for_status()
        for line in r.iter_lines():
            if line:
                chunk = json.loads(line)
                yield chunk
