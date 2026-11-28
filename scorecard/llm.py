"""OpenRouter chat-completions client with a spend cap and retries, plus a mock for offline runs."""
from __future__ import annotations

import json
import re
import threading
import time
from dataclasses import dataclass

import requests

from . import config


class BudgetExceeded(RuntimeError):
    pass


class LLMError(RuntimeError):
    pass


@dataclass
class Reply:
    text: str
    model: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    reasoning_tokens: int = 0
    cost_usd: float = 0.0
    latency_s: float = 0.0
    generation_id: str = ""


class Ledger:
    """Running spend for one process. Refuses new calls once the cap is reached."""

    def __init__(self, cap_usd: float):
        self.cap = cap_usd
        self.spent = 0.0
        self.calls = 0
        self._lock = threading.Lock()

    def check(self):
        with self._lock:
            if self.spent >= self.cap:
                raise BudgetExceeded(f"spent ${self.spent:.4f}, cap is ${self.cap:.2f} (MAX_SPEND_USD)")

    def add(self, cost: float):
        with self._lock:
            self.spent += cost
            self.calls += 1


def fetch_models(timeout: int = 30) -> dict:
    """OpenRouter's public model list. Needs no key."""
    r = requests.get(f"{config.OPENROUTER_BASE_URL}/models", timeout=timeout)
    r.raise_for_status()
    return {m["id"]: m for m in r.json()["data"]}


def check_key(timeout: int = 30) -> dict:
    r = requests.get(f"{config.OPENROUTER_BASE_URL}/key",
                     headers={"Authorization": f"Bearer {config.OPENROUTER_API_KEY}"}, timeout=timeout)
    r.raise_for_status()
    return r.json().get("data", {})


def parse_json(text: str) -> dict:
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip())
    try:
        return json.loads(t)
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", t, flags=re.S)
        if not m:
            raise
        return json.loads(m.group(0))


class OpenRouter:
    def __init__(self, ledger: Ledger, model_info: dict | None = None):
        if not config.OPENROUTER_API_KEY:
            raise LLMError("OPENROUTER_API_KEY is not set. Copy .env.example to .env and add it.")
        self.ledger = ledger
        self.model_info = model_info or {}

    def _supports(self, model: str, param: str) -> bool:
        info = self.model_info.get(model)
        return True if info is None else param in info.get("supported_parameters", [])

    def _body(self, model, system, user, response_format, seed, max_tokens) -> dict:
        body = {
            "model": model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "max_tokens": max_tokens or config.MAX_OUTPUT_TOKENS,
            # Only route to providers that honour every parameter, so json_schema is never silently dropped.
            "provider": {"require_parameters": True},
        }
        if response_format is not None:
            body["response_format"] = response_format
        if seed is not None and self._supports(model, "seed"):
            body["seed"] = seed
        if self._supports(model, "temperature"):
            body["temperature"] = 0
        if config.REASONING_EFFORT and self._supports(model, "reasoning"):
            body["reasoning"] = {"effort": config.REASONING_EFFORT, "exclude": True}
        return body

    def complete(self, model: str, system: str, user: str, response_format: dict | None = None,
                 seed: int | None = None, max_tokens: int | None = None, tries: int = 4) -> Reply:
        self.ledger.check()
        body = self._body(model, system, user, response_format, seed, max_tokens)
        headers = {"Authorization": f"Bearer {config.OPENROUTER_API_KEY}",
                   "HTTP-Referer": "https://github.com/fuchsfranklin/multi-agentic-scorecard-creation",
                   "X-Title": "ASCO scorecard replication"}
        last = None
        for attempt in range(tries):
            t0 = time.time()
            try:
                r = requests.post(f"{config.OPENROUTER_BASE_URL}/chat/completions", json=body,
                                  headers=headers, timeout=config.REQUEST_TIMEOUT_S)
            except requests.RequestException as e:
                last = e
                time.sleep(2 ** attempt)
                continue
            if r.status_code in (408, 429, 500, 502, 503, 504):
                last = LLMError(f"HTTP {r.status_code}: {r.text[:300]}")
                time.sleep(min(60, 2 ** (attempt + 1)))
                continue
            if r.status_code != 200:
                raise LLMError(f"HTTP {r.status_code} from {model}: {r.text[:500]}")
            data = r.json()
            if "error" in data:
                raise LLMError(f"{model}: {data['error']}")
            usage = data.get("usage") or {}
            cost = float(usage.get("cost") or 0.0)  # OpenRouter always reports cost in usage now
            self.ledger.add(cost)
            return Reply(text=(data["choices"][0]["message"].get("content") or "").strip(),
                         model=data.get("model", model),
                         prompt_tokens=usage.get("prompt_tokens", 0),
                         completion_tokens=usage.get("completion_tokens", 0),
                         reasoning_tokens=(usage.get("completion_tokens_details") or {}).get("reasoning_tokens", 0),
                         cost_usd=cost, latency_s=round(time.time() - t0, 2), generation_id=data.get("id", ""))
        raise LLMError(f"{model} failed after {tries} tries: {last}")


class MockLLM:
    """Answers from the prompt text alone (finds the first hazard ratio). Tests the plumbing for free."""

    def __init__(self, ledger: Ledger):
        self.ledger = ledger

    def complete(self, model, system, user, response_format=None, seed=None, max_tokens=None, tries=1) -> Reply:
        self.ledger.check()
        self.ledger.add(0.0)
        hr = re.search(r"hazard ratio[^0-9]{0,40}(0\.\d+)", user, flags=re.I)
        out = {
            "efficacy": {"measure": "hr_death" if hr else "none",
                         "hazard_ratio": float(hr.group(1)) if hr else None,
                         "experimental_value": None, "control_value": None,
                         "quote": hr.group(0) if hr else "", "source_id": "mock"},
            "toxicity_not_assessable": True, "toxicities": [], "unresolved_toxicity_at_1_year": False,
            "bonus": {"tail_of_curve": False, "tail_endpoint": "none", "tail_quote": "", "palliation": False,
                      "palliation_quote": "", "qol": False, "qol_quote": "", "tfi_improvement_pct": None,
                      "tfi_quote": ""},
            "notes": "mock output",
        }
        if response_format and "review" in json.dumps(response_format):
            out = {"extraction": out, "changes": []}
        return Reply(text=json.dumps(out), model=f"mock:{model}", prompt_tokens=len(user) // 4)

