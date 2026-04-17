"""Thin wrapper around the Ollama REST API."""

import json
import requests

_DEFAULT_BASE_URL = "http://localhost:11434"
_DEFAULT_TIMEOUT = 30


def _base_url() -> str:
    try:
        from utils import settings_manager as sm
        return sm.load()["connection"]["base_url"].rstrip("/")
    except Exception:
        return _DEFAULT_BASE_URL


def _timeout() -> int:
    try:
        from utils import settings_manager as sm
        return int(sm.load()["connection"]["timeout"])
    except Exception:
        return _DEFAULT_TIMEOUT


def is_running() -> bool:
    try:
        r = requests.get(f"{_base_url()}/api/version", timeout=2)
        return r.status_code == 200
    except requests.exceptions.ConnectionError:
        return False


def get_version() -> str:
    r = requests.get(f"{_base_url()}/api/version", timeout=2)
    return r.json().get("version", "unknown")


def list_models() -> list[dict]:
    r = requests.get(f"{_base_url()}/api/tags", timeout=_timeout())
    r.raise_for_status()
    return r.json().get("models", [])


def list_running() -> list[dict]:
    r = requests.get(f"{_base_url()}/api/ps", timeout=_timeout())
    r.raise_for_status()
    return r.json().get("models", [])


def show_model(name: str) -> dict:
    r = requests.post(f"{_base_url()}/api/show", json={"model": name}, timeout=_timeout())
    r.raise_for_status()
    return r.json()


def delete_model(name: str) -> None:
    r = requests.delete(f"{_base_url()}/api/delete", json={"model": name}, timeout=_timeout())
    r.raise_for_status()


def pull_model(name: str):
    """Yields progress dicts while pulling a model."""
    with requests.post(
        f"{_base_url()}/api/pull",
        json={"model": name, "stream": True},
        stream=True,
        timeout=600,
    ) as r:
        r.raise_for_status()
        for line in r.iter_lines():
            if line:
                yield json.loads(line)


def chat_stream(model: str, messages: list[dict], options: dict | None = None, stream: bool = True):
    """Yields chunks from a chat completion. If stream=False, yields a single final chunk."""
    payload = {"model": model, "messages": messages, "stream": stream}
    if options:
        payload["options"] = options
    with requests.post(
        f"{_base_url()}/api/chat",
        json=payload,
        stream=stream,
        timeout=_timeout(),
    ) as r:
        r.raise_for_status()
        if stream:
            for line in r.iter_lines():
                if line:
                    yield json.loads(line)
        else:
            yield r.json()
