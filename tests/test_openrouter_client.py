"""The real client, with the network replaced, so the request it would send can be checked without a key."""
import json

import pytest

from scorecard import config, llm


class FakeResponse:
    def __init__(self, status, payload):
        self.status_code = status
        self._payload = payload
        self.text = json.dumps(payload)

    def json(self):
        return self._payload


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(config, "OPENROUTER_API_KEY", "sk-test")
    info = {"m/reasoning": {"supported_parameters": ["reasoning", "seed", "response_format"]},
            "m/plain": {"supported_parameters": ["temperature", "seed", "response_format"]}}
    return llm.OpenRouter(llm.Ledger(1.0), info)


def test_request_body_and_usage(client, monkeypatch):
    sent = {}

    def fake_post(url, json=None, headers=None, timeout=None):
        sent.update(url=url, body=json, headers=headers)
        return FakeResponse(200, {"id": "gen-1", "model": "m/reasoning",
                                  "choices": [{"message": {"content": '{"ok": 1}'}}],
                                  "usage": {"prompt_tokens": 10, "completion_tokens": 5, "cost": 0.002,
                                            "completion_tokens_details": {"reasoning_tokens": 3}}})

    monkeypatch.setattr(llm.requests, "post", fake_post)
    r = client.complete("m/reasoning", "sys", "user", response_format={"type": "json_object"}, seed=7)
    body = sent["body"]
    assert sent["url"].endswith("/chat/completions")
    assert sent["headers"]["Authorization"] == "Bearer sk-test"
    assert body["provider"] == {"require_parameters": True}
    assert body["seed"] == 7 and "temperature" not in body  # model does not list temperature
    assert body["reasoning"]["effort"] == config.REASONING_EFFORT
    assert (r.cost_usd, r.reasoning_tokens, client.ledger.spent) == (0.002, 3, 0.002)


def test_temperature_only_when_supported(client, monkeypatch):
    sent = {}
    monkeypatch.setattr(llm.requests, "post", lambda url, json=None, **k: sent.update(body=json) or
                        FakeResponse(200, {"choices": [{"message": {"content": "x"}}], "usage": {}}))
    client.complete("m/plain", "s", "u")
    assert sent["body"]["temperature"] == 0 and "reasoning" not in sent["body"]


def test_retries_then_raises_on_client_error(client, monkeypatch):
    calls = []
    monkeypatch.setattr(llm.time, "sleep", lambda s: None)

    def flaky(url, json=None, **k):
        calls.append(1)
        return FakeResponse(503, {}) if len(calls) == 1 else FakeResponse(400, {"error": "bad schema"})

    monkeypatch.setattr(llm.requests, "post", flaky)
    with pytest.raises(llm.LLMError, match="HTTP 400"):
        client.complete("m/plain", "s", "u")
    assert len(calls) == 2


def test_missing_key_is_a_clear_error(monkeypatch):
    monkeypatch.setattr(config, "OPENROUTER_API_KEY", "")
    with pytest.raises(llm.LLMError, match="OPENROUTER_API_KEY"):
        llm.OpenRouter(llm.Ledger(1.0))
