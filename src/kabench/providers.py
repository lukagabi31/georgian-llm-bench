"""Models under test.

`mock:*` models are deterministic stand-ins that read the gold data. They exist to test the pipeline and the
scorer offline (and in CI), and each one reproduces a failure mode seen in real models. They say nothing about
how any real model handles Georgian.

Real providers call OpenAI, Anthropic, Gemini or any OpenAI-compatible server (for example a local Ollama).
"""

from __future__ import annotations

import hashlib
import json
import os
import random
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from .georgian import romanize
from .types import LETTERS, Item

# "You are taking a Georgian language test. Follow the instruction exactly and answer briefly."
SYSTEM_PROMPT = "შენ გადიხარ ქართული ენის ტესტს. ზუსტად მიჰყევი ინსტრუქციას და უპასუხე მოკლედ."


class ProviderError(RuntimeError):
    pass


class Provider(Protocol):
    name: str

    def complete(self, system: str, user: str, item: Item) -> str: ...


# --------------------------------------------------------------------------- mock models

MOCK_PROFILES = {
    "reference": "returns the gold answer: the scorer must give it 100%",
    "trap": "picks the most tempting wrong answer and leaves translations untranslated",
    "latin": "knows the answers but writes Georgian in Latin letters (chat-style romanization)",
    "random": "guesses a letter at random and does not know free-text answers (chance baseline)",
}


@dataclass
class MockProvider:
    profile: str
    seed: int = 0

    def __post_init__(self) -> None:
        if self.profile not in MOCK_PROFILES:
            raise ProviderError(f"unknown mock profile {self.profile!r} (use one of: {', '.join(MOCK_PROFILES)})")
        self._rng = random.Random(self.seed)

    @property
    def name(self) -> str:
        return f"mock:{self.profile}"

    def complete(self, system: str, user: str, item: Item) -> str:
        p = self.profile
        if item.kind == "mc":
            idx = {
                "reference": item.answer,
                "latin": item.answer,
                "trap": item.trap_index,
                "random": self._rng.randrange(len(item.options)),
            }[p]
            return f"პასუხი: {LETTERS[idx]}"
        if item.kind == "exact":
            gold = item.answers[0]
            out = {
                "reference": gold,
                "trap": item.trap or gold,
                "latin": romanize(gold),
                "random": "არ ვიცი",
            }[p]
            return f"პასუხი: {out}"
        if item.kind == "translation":
            ref = item.references[0]
            if p == "reference":
                return ref
            if p == "trap":
                return item.source
            if p == "latin":
                return romanize(ref)
            return "არ ვიცი" if item.target_lang == "ka" else "I don't know."
        raise ProviderError(f"unknown kind {item.kind}")


# --------------------------------------------------------------------------- real models


def _post_json(url: str, headers: dict[str, str], body: dict, timeout: float = 120, retries: int = 3) -> dict:
    data = json.dumps(body).encode()
    for attempt in range(retries + 1):
        req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json", **headers})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310 - configured endpoints only
                return json.loads(resp.read().decode())
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 529) and attempt < retries:
                time.sleep(2**attempt * 2)
                continue
            raise ProviderError(f"HTTP {e.code} from {url}: {e.read()[:300]!r}") from e
        except urllib.error.URLError as e:
            if attempt < retries:
                time.sleep(2**attempt)
                continue
            raise ProviderError(f"cannot reach {url}: {e.reason}") from e
    raise ProviderError("unreachable")


def _require_key(var: str) -> str:
    key = os.environ.get(var)
    if not key:
        raise ProviderError(f"set {var} to use this provider")
    return key


@dataclass
class OpenAICompatibleProvider:
    """OpenAI Chat Completions, or any compatible server (Ollama, vLLM, LM Studio) via base_url."""

    model: str
    vendor: str = "openai"
    base_url: str = "https://api.openai.com/v1"
    key_env: str | None = "OPENAI_API_KEY"

    @property
    def name(self) -> str:
        return f"{self.vendor}:{self.model}"

    def complete(self, system: str, user: str, item: Item) -> str:
        headers = {"Authorization": f"Bearer {_require_key(self.key_env)}"} if self.key_env else {}
        data = _post_json(
            f"{self.base_url.rstrip('/')}/chat/completions",
            headers,
            {
                "model": self.model,
                "temperature": 0,
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            },
        )
        return data["choices"][0]["message"]["content"] or ""


@dataclass
class AnthropicProvider:
    model: str

    @property
    def name(self) -> str:
        return f"anthropic:{self.model}"

    def complete(self, system: str, user: str, item: Item) -> str:
        data = _post_json(
            "https://api.anthropic.com/v1/messages",
            {"x-api-key": _require_key("ANTHROPIC_API_KEY"), "anthropic-version": "2023-06-01"},
            {
                "model": self.model,
                "max_tokens": 1024,
                "temperature": 0,
                "system": system,
                "messages": [{"role": "user", "content": user}],
            },
        )
        return "".join(block.get("text", "") for block in data["content"])


@dataclass
class GeminiProvider:
    model: str

    @property
    def name(self) -> str:
        return f"gemini:{self.model}"

    def complete(self, system: str, user: str, item: Item) -> str:
        data = _post_json(
            f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent",
            {"x-goog-api-key": _require_key("GEMINI_API_KEY")},
            {
                "systemInstruction": {"parts": [{"text": system}]},
                "contents": [{"role": "user", "parts": [{"text": user}]}],
                "generationConfig": {"temperature": 0},
            },
        )
        candidates = data.get("candidates") or []
        if not candidates:
            return ""
        parts = candidates[0].get("content", {}).get("parts", [])
        return "".join(p.get("text", "") for p in parts)


def get_provider(spec: str) -> Provider:
    """Parse 'vendor:model', e.g. 'mock:reference', 'openai:gpt-4o-mini', 'ollama:llama3.1'."""
    vendor, _, model = spec.partition(":")
    if not model:
        raise ProviderError(f"model spec must look like 'vendor:model', got {spec!r}")
    if vendor == "mock":
        return MockProvider(model)
    if vendor == "openai":
        return OpenAICompatibleProvider(model, base_url=os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1"))
    if vendor == "ollama":
        url = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434/v1")
        return OpenAICompatibleProvider(model, vendor="ollama", base_url=url, key_env=None)
    if vendor == "anthropic":
        return AnthropicProvider(model)
    if vendor == "gemini":
        return GeminiProvider(model)
    raise ProviderError(f"unknown vendor {vendor!r} (use mock, openai, ollama, anthropic or gemini)")


class ResponseCache:
    """JSONL cache of real-model responses, keyed by model + exact prompt, so a rerun after a crash or a scorer
    change costs nothing. Mock models are never cached."""

    def __init__(self, path: Path | None):
        self.path = path
        self._data: dict[str, str] = {}
        if path and path.exists():
            for line in path.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    row = json.loads(line)
                    self._data[row["key"]] = row["response"]

    @staticmethod
    def key(model: str, system: str, user: str) -> str:
        return hashlib.sha256(f"{model}\x00{system}\x00{user}".encode()).hexdigest()

    def get(self, key: str) -> str | None:
        return self._data.get(key)

    def put(self, key: str, response: str) -> None:
        self._data[key] = response
        if self.path:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open("a", encoding="utf-8") as f:
                f.write(json.dumps({"key": key, "response": response}, ensure_ascii=False) + "\n")
