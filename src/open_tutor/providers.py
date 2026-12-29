"""The one interface to a language model.

A provider is any object with a `name` and this method:

    reply(system, messages, tools, call_tool) -> str

    system      instructions and the facts of the page, as text
    messages    [{"role": "user" | "assistant", "text": "..."}], oldest first, ending with the student
    tools       [{"name", "description", "schema"}]; a provider may ignore them
    call_tool   call_tool(name, arguments) -> dict; runs one of those tools

It returns the text to show and raises ProviderError with a message for the student if it can't.
To add another service, write such a class and return it from `from_config`.
"""
from __future__ import annotations

import json
from typing import Callable, Protocol

import httpx

from . import config

ROUNDS = 6            # how many times a model may ask for tools before it must answer
TIMEOUT_S = 90


class ProviderError(RuntimeError):
    pass


class Provider(Protocol):
    name: str

    def reply(self, system: str, messages: list[dict], tools: list[dict],
              call_tool: Callable[[str, dict], dict]) -> str: ...


def _post(client: httpx.Client, url: str, headers: dict, body: dict) -> dict:
    try:
        r = client.post(url, headers=headers, json=body)
    except httpx.HTTPError as e:
        raise ProviderError(f"The AI service couldn't be reached ({type(e).__name__}).") from None
    if r.status_code != 200:
        raise ProviderError(f"The AI service answered with error {r.status_code}. Check the key, model name and address.")
    try:
        data = r.json()
    except ValueError:
        data = None
    if not isinstance(data, dict):
        raise ProviderError("The AI service sent something unreadable.")
    return data


class OpenAICompatible:
    """Any server with an OpenAI-style /chat/completions address: OpenAI, Ollama, LM Studio and others."""

    def __init__(self, model: str, key: str = "", base_url: str = "https://api.openai.com/v1",
                 transport: httpx.BaseTransport | None = None):
        self.name, self.model, self.key, self.url, self.transport = model, model, key, base_url.rstrip("/"), transport

    def reply(self, system, messages, tools, call_tool):
        msgs = [{"role": "system", "content": system}] + [{"role": m["role"], "content": m["text"]} for m in messages]
        specs = [{"type": "function", "function": {"name": t["name"], "description": t["description"],
                                                   "parameters": t["schema"]}} for t in tools]
        headers = {"Authorization": f"Bearer {self.key}"} if self.key else {}
        with httpx.Client(timeout=TIMEOUT_S, transport=self.transport) as client:
            for turn in range(ROUNDS):
                body = {"model": self.model, "messages": msgs}
                if specs:
                    body |= {"tools": specs, "tool_choice": "auto" if turn < ROUNDS - 1 else "none"}
                data = _post(client, f"{self.url}/chat/completions", headers, body)
                msg = (data.get("choices") or [{}])[0].get("message") or {}
                calls = msg.get("tool_calls") or []
                if not calls:
                    return (msg.get("content") or "").strip()
                msgs.append({"role": "assistant", "content": msg.get("content") or "", "tool_calls": calls})
                for c in calls:
                    fn = c.get("function") or {}
                    try:
                        args = json.loads(fn.get("arguments") or "{}")
                    except ValueError:
                        args = {}
                    msgs.append({"role": "tool", "tool_call_id": c.get("id", ""),
                                 "content": json.dumps(call_tool(fn.get("name", ""), args))})
        return ""


class Anthropic:
    """The Anthropic Messages API."""

    def __init__(self, model: str, key: str, base_url: str = "https://api.anthropic.com/v1",
                 transport: httpx.BaseTransport | None = None):
        self.name, self.model, self.key, self.url, self.transport = model, model, key, base_url.rstrip("/"), transport

    def reply(self, system, messages, tools, call_tool):
        msgs = [{"role": m["role"], "content": m["text"]} for m in messages]
        specs = [{"name": t["name"], "description": t["description"], "input_schema": t["schema"]} for t in tools]
        headers = {"x-api-key": self.key, "anthropic-version": "2023-06-01"}
        with httpx.Client(timeout=TIMEOUT_S, transport=self.transport) as client:
            for turn in range(ROUNDS):
                body = {"model": self.model, "max_tokens": 4096, "system": system, "messages": msgs}
                if specs:
                    body |= {"tools": specs, "tool_choice": {"type": "auto" if turn < ROUNDS - 1 else "none"}}
                blocks = _post(client, f"{self.url}/messages", headers, body).get("content") or []
                calls = [b for b in blocks if b.get("type") == "tool_use"]
                if not calls:
                    return "\n\n".join(b["text"] for b in blocks if b.get("type") == "text").strip()
                msgs.append({"role": "assistant", "content": blocks})
                msgs.append({"role": "user", "content": [
                    {"type": "tool_result", "tool_use_id": c["id"],
                     "content": json.dumps(call_tool(c["name"], c.get("input") or {}))} for c in calls]})
        return ""


def from_config() -> tuple[Provider | None, str]:
    """The configured provider, or None. The second value says what is missing when the setup is half done."""
    kind, key, url, model = (config.get(k) for k in ("PROVIDER", "API_KEY", "BASE_URL", "MODEL"))
    if not (key or url):
        return None, ""
    kind = (kind or "openai").lower()
    if kind not in ("openai", "anthropic"):
        return None, "OPEN_TUTOR_PROVIDER must be openai or anthropic."
    if not model:
        return None, "Set OPEN_TUTOR_MODEL to the name of the model to use."
    if url and not url.startswith(("http://", "https://")):
        return None, "OPEN_TUTOR_BASE_URL must start with http:// or https://."
    if kind == "anthropic" and not key:
        return None, "Set OPEN_TUTOR_API_KEY to use the Anthropic provider."
    cls = Anthropic if kind == "anthropic" else OpenAICompatible
    return (cls(model, key, url) if url else cls(model, key)), ""
