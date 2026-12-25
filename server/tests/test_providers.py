from __future__ import annotations

import json
from typing import Any

import httpx
import pytest

from server.app.config import OpenAIConfig
from server.app.providers import (
    JSONParseError,
    OpenAICompatibleProvider,
    ProviderError,
    ProviderNotConfigured,
    parse_json_content,
    safe_error_message,
)


class StubResponse:
    def __init__(
        self,
        status_code: int = 200,
        *,
        payload: dict[str, Any] | None = None,
        text: str = "",
        headers: dict[str, str] | None = None,
    ) -> None:
        self.status_code = status_code
        self._payload = payload if payload is not None else {}
        self.text = text or json.dumps(self._payload)
        self.headers = headers or {}

    def json(self) -> Any:
        return self._payload


class StubAsyncClient:
    def __init__(self, state: dict[str, Any], timeout: float) -> None:
        self.state = state
        self.timeout = timeout

    async def __aenter__(self) -> "StubAsyncClient":
        return self

    async def __aexit__(self, *_args: Any) -> None:
        return None

    async def post(
        self, url: str, *, headers: dict[str, str], json: dict[str, Any]
    ) -> StubResponse:
        self.state["requests"].append(
            {"url": url, "headers": headers, "json": json, "timeout": self.timeout}
        )
        next_item = self.state["script"].pop(0)
        if isinstance(next_item, Exception):
            raise next_item
        return next_item


def _install_http_script(
    monkeypatch: pytest.MonkeyPatch, script: list[Any]
) -> dict[str, Any]:
    state: dict[str, Any] = {"requests": [], "script": list(script)}

    def client_factory(*, timeout: float, **_kwargs: Any) -> StubAsyncClient:
        return StubAsyncClient(state, timeout)

    monkeypatch.setattr("server.app.providers.httpx.AsyncClient", client_factory)
    monkeypatch.setenv("COUNCIL_RETRY_DELAY", "0")
    return state


def _provider(
    *,
    provider_id: str = "openai",
    api_key: str = "sk-unit-test-secret-123456",
    models: list[str] | None = None,
    price_table: dict[str, Any] | None = None,
    retries: int = 2,
    timeout: float = 4.0,
) -> OpenAICompatibleProvider:
    config = OpenAIConfig(
        api_key=api_key,
        base_url="https://provider.invalid/v1",
        models=models or ["model-a"],
        price_table=price_table or {},
    )
    return OpenAICompatibleProvider(
        provider_id,
        config,
        {
            "temperature": 0.3,
            "max_tokens": 1200,
            "timeout": timeout,
            "retry_attempts": retries,
        },
    )


def test_parse_json_content_handles_fences_embedded_objects_and_failures() -> None:
    assert parse_json_content('```json\n{"ok": true}\n```') == {"ok": True}
    assert parse_json_content('prefix {"a": 1, "b": "x"} suffix') == {
        "a": 1,
        "b": "x",
    }
    assert parse_json_content('[{"a": 1}]') == [{"a": 1}]
    with pytest.raises(JSONParseError):
        parse_json_content("")
    with pytest.raises(JSONParseError):
        parse_json_content("not json at all")


def test_safe_error_message_redacts_known_and_pattern_keys() -> None:
    message = (
        "Bearer abc.def.ghi failed with sk-abcdefghijk and custom-key-value"
    )
    safe = safe_error_message(message, ["custom-key-value"])
    assert "abc.def.ghi" not in safe
    assert "sk-abcdefghijk" not in safe
    assert "custom-key-value" not in safe
    assert safe.count("[redacted]") >= 3
    assert safe_error_message("   ") == "Unknown provider error"


@pytest.mark.asyncio
async def test_provider_retries_429_parses_json_usage_and_cost(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    content = '```json\n{"assessment":"ok","count":2}\n```'
    success = StubResponse(
        200,
        payload={
            "choices": [{"message": {"content": content}}],
            "usage": {
                "prompt_tokens": 1000,
                "completion_tokens": 1000,
                "total_tokens": 2000,
            },
        },
    )
    state = _install_http_script(
        monkeypatch,
        [
            StubResponse(429, text="slow down", headers={"retry-after": "0"}),
            success,
        ],
    )
    provider = _provider(
        price_table={
            "model-a": {
                "input_per_million": 2.0,
                "output_per_million": 4.0,
                "currency": "USD",
            }
        }
    )
    result = await provider.generate_json(
        system_prompt="Return JSON.",
        user_prompt="Assess this.",
        schema_name="test_schema",
        model="model-a",
        temperature=0.2,
        max_tokens=700,
    )
    assert result.data == {"assessment": "ok", "count": 2}
    assert result.provider == "openai"
    assert result.model == "model-a"
    assert result.latency_ms >= 1
    assert result.usage["total_tokens"] == 2000
    assert result.estimated_cost == pytest.approx(0.006)
    assert result.currency == "USD"
    assert result.is_demo is False
    assert len(state["requests"]) == 2
    request = state["requests"][1]
    assert request["url"] == "https://provider.invalid/v1/chat/completions"
    assert request["headers"]["Authorization"] == "Bearer sk-unit-test-secret-123456"
    assert request["json"]["model"] == "model-a"
    assert request["json"]["temperature"] == 0.2
    assert request["json"]["max_tokens"] == 700
    assert request["json"]["response_format"] == {"type": "json_object"}
    assert "sk-unit-test-secret-123456" not in json.dumps(result.metadata())


@pytest.mark.asyncio
async def test_provider_retries_exhausted_5xx_without_leaking_key(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    secret = "sk-unit-test-secret-999999"
    state = _install_http_script(
        monkeypatch,
        [
            StubResponse(503, text=f"unavailable {secret}"),
            StubResponse(503, text=f"unavailable {secret}"),
            StubResponse(503, text=f"unavailable {secret}"),
        ],
    )
    provider = _provider(api_key=secret, retries=2)
    with pytest.raises(ProviderError) as caught:
        await provider.generate_json(
            system_prompt="s",
            user_prompt="u",
            schema_name="test",
            model="model-a",
        )
    assert len(state["requests"]) == 3
    assert "HTTP 503" in str(caught.value)
    assert secret not in str(caught.value)


@pytest.mark.asyncio
async def test_provider_401_does_not_retry_or_echo_secret(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    secret = "sk-unit-auth-secret-888888"
    state = _install_http_script(
        monkeypatch,
        [StubResponse(401, text=f"bad credential {secret}")],
    )
    provider = _provider(api_key=secret, retries=3)
    with pytest.raises(ProviderError) as caught:
        await provider.generate_json(
            system_prompt="s",
            user_prompt="u",
            schema_name="test",
            model="model-a",
        )
    assert len(state["requests"]) == 1
    assert "authentication failed (HTTP 401)" in str(caught.value)
    assert secret not in str(caught.value)


@pytest.mark.asyncio
async def test_provider_timeout_network_and_malformed_response(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    secret = "sk-timeout-secret-123456"
    state = _install_http_script(
        monkeypatch,
        [
            httpx.ReadTimeout("timeout"),
            httpx.ConnectError(f"network failed with {secret}"),
        ],
    )
    provider = _provider(api_key=secret, retries=1, timeout=7.0)
    with pytest.raises(ProviderError) as caught:
        await provider.generate_json(
            system_prompt="s",
            user_prompt="u",
            schema_name="test",
            model="model-a",
        )
    assert len(state["requests"]) == 2
    assert "network error" in str(caught.value).lower()
    assert secret not in str(caught.value)
    assert all(item["timeout"] == 7.0 for item in state["requests"])

    _install_http_script(
        monkeypatch,
        [
            StubResponse(
                200,
                payload={"choices": [{"message": {"content": "not valid JSON"}}]},
            )
        ],
    )
    with pytest.raises(JSONParseError):
        await provider.generate_json(
            system_prompt="s",
            user_prompt="u",
            schema_name="test",
            model="model-a",
        )

    _install_http_script(
        monkeypatch,
        [StubResponse(200, payload={"choices": []})],
    )
    with pytest.raises(ProviderError) as empty:
        await provider.generate_json(
            system_prompt="s",
            user_prompt="u",
            schema_name="test",
            model="model-a",
        )
    assert "did not include message content" in str(empty.value)


@pytest.mark.asyncio
async def test_provider_retries_without_json_mode_when_gateway_rejects_it(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    state = _install_http_script(
        monkeypatch,
        [
            StubResponse(400, text="response_format unsupported"),
            StubResponse(
                200,
                payload={
                    "choices": [{"message": {"content": '{"ok":true}'}}],
                    "usage": {"prompt_tokens": 2, "completion_tokens": 3},
                },
            ),
        ],
    )
    provider = _provider(retries=1)
    result = await provider.generate_json(
        system_prompt="s",
        user_prompt="u",
        schema_name="test",
        model="model-a",
    )
    assert result.data == {"ok": True}
    assert len(state["requests"]) == 2
    assert "response_format" in state["requests"][0]["json"]
    assert "response_format" not in state["requests"][1]["json"]
    assert result.estimated_cost is None
    assert result.usage["total_tokens"] == 5


@pytest.mark.asyncio
async def test_json_mode_fallback_runs_once_when_retry_attempts_is_zero(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    state = _install_http_script(
        monkeypatch,
        [
            StubResponse(400, text="response_format is unsupported"),
            StubResponse(
                200,
                payload={
                    "choices": [{"message": {"content": '{"ok": true}'}}],
                    "usage": {"prompt_tokens": 4, "completion_tokens": 6},
                },
            ),
        ],
    )
    provider = _provider(retries=0)
    attempts = 0

    def on_attempt() -> None:
        nonlocal attempts
        attempts += 1

    result = await provider.generate_json(
        system_prompt="s",
        user_prompt="u",
        schema_name="test",
        model="model-a",
        on_attempt=on_attempt,
    )
    assert result.data == {"ok": True}
    assert result.attempts == 2
    assert attempts == 2
    assert len(state["requests"]) == 2
    assert "response_format" in state["requests"][0]["json"]
    assert "response_format" not in state["requests"][1]["json"]


@pytest.mark.asyncio
async def test_unconfigured_provider_and_reasoner_capabilities(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    provider = _provider(api_key="")
    assert provider.configured is False
    with pytest.raises(ProviderNotConfigured):
        await provider.generate_json(
            system_prompt="s",
            user_prompt="u",
            schema_name="test",
            model="model-a",
        )
    ok, note = await provider.probe()
    assert ok is False
    assert "not configured" in note

    deepseek = _provider(provider_id="deepseek", models=["deepseek-reasoner"])
    assert deepseek.supports_temperature("deepseek-reasoner") is False
    assert deepseek.supports_json_mode("deepseek-reasoner") is False
    assert deepseek.supports_temperature("deepseek-chat") is True

    _install_http_script(
        monkeypatch,
        [
            StubResponse(
                200,
                payload={
                    "choices": [
                        {"message": {"content": '{"reasoned":true}'}}
                    ]
                },
            )
        ],
    )
    state: dict[str, Any] = {}
    result = await deepseek.generate_json(
        system_prompt="s",
        user_prompt="u",
        schema_name="test",
        model="deepseek-reasoner",
    )
    assert result.data == {"reasoned": True}
    assert result.provider == "deepseek"
    del state

