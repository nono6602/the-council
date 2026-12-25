from __future__ import annotations

import asyncio
import hashlib
import json
import os
import re
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any, Callable

import httpx

from .config import AppSettings, OpenAIConfig

JSON_FENCE_RE = re.compile(r"^```(?:json)?\s*|\s*```$", re.IGNORECASE)
SECRET_PATTERN = re.compile(r"(sk-[A-Za-z0-9_-]{8,}|Bearer\s+[A-Za-z0-9._-]+)", re.I)


class ProviderError(RuntimeError):
    """A truthful, user-safe provider failure."""

    def __init__(
        self,
        message: str,
        *,
        attempts: int = 1,
        usage: dict[str, int] | None = None,
        estimated_cost: float | None = None,
    ) -> None:
        super().__init__(message)
        self.attempts = max(1, int(attempts))
        self.usage = dict(usage or {})
        self.estimated_cost = estimated_cost


class ProviderNotConfigured(ProviderError):
    pass


class ProviderConnectionRequired(ProviderError):
    """A real provider/model has no current successful connectivity receipt."""


class JSONParseError(ProviderError):
    pass


@dataclass(slots=True)
class ProviderResult:
    data: Any
    raw_text: str
    latency_ms: int
    usage: dict[str, int]
    provider: str
    model: str
    estimated_cost: float | None = None
    currency: str | None = None
    is_demo: bool = False
    attempts: int = 1

    def metadata(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "provider": self.provider,
            "model": self.model,
            "response_time_ms": self.latency_ms,
            "usage": self.usage,
        }
        if self.estimated_cost is not None:
            payload["estimated_cost"] = round(self.estimated_cost, 6)
            payload["currency"] = self.currency
        payload["attempts"] = self.attempts
        return payload


def safe_error_message(error: Exception | str, known_secrets: list[str] | None = None) -> str:
    message = str(error)
    for secret in known_secrets or []:
        if secret:
            message = message.replace(secret, "[redacted]")
    message = SECRET_PATTERN.sub("[redacted]", message)
    message = " ".join(message.split())
    return message[:240] or "Unknown provider error"


def parse_json_content(raw: str) -> Any:
    text = raw.strip()
    if not text:
        raise JSONParseError("Provider returned an empty response")
    text = JSON_FENCE_RE.sub("", text).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    object_start = text.find("{")
    object_end = text.rfind("}")
    array_start = text.find("[")
    array_end = text.rfind("]")
    candidates: list[str] = []
    if object_start >= 0 and object_end > object_start:
        candidates.append(text[object_start : object_end + 1])
    if array_start >= 0 and array_end > array_start:
        candidates.append(text[array_start : array_end + 1])
    candidates.sort(key=len, reverse=True)
    for candidate in candidates:
        try:
            return json.loads(candidate)
        except json.JSONDecodeError:
            continue
    raise JSONParseError("Provider returned text that was not valid JSON")


class LLMProvider(ABC):
    provider_id: str
    is_demo: bool = False

    @abstractmethod
    async def generate_json(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        schema_name: str,
        model: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
        on_attempt: Callable[[], None] | None = None,
    ) -> ProviderResult:
        raise NotImplementedError


class DemoProvider(LLMProvider):
    """Marker provider. Rich deterministic demo generation lives in DemoEngine."""

    provider_id = "demo"
    is_demo = True

    async def generate_json(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        schema_name: str,
        model: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
        on_attempt: Callable[[], None] | None = None,
    ) -> ProviderResult:
        if on_attempt is not None:
            on_attempt()
        latency_ms = 1
        data = {
            "is_demo": True,
            "notice": "Simulated DemoProvider output; this was not produced by an external model API.",
            "schema": schema_name,
        }
        return ProviderResult(
            data=data,
            raw_text=json.dumps(data, ensure_ascii=False),
            latency_ms=latency_ms,
            usage={"prompt_tokens": 0, "completion_tokens": 0},
            provider="demo",
            model=model or "council-demo-v1",
            is_demo=True,
        )


class ManualProvider(LLMProvider):
    """Manual imports are user-supplied evidence and never pretend to generate."""

    provider_id = "manual"
    is_demo = False

    async def generate_json(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        schema_name: str,
        model: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
        on_attempt: Callable[[], None] | None = None,
    ) -> ProviderResult:
        raise ProviderNotConfigured(
            "Manual responses are user-supplied text and cannot generate new content."
        )


class OpenAICompatibleProvider(LLMProvider):
    """OpenAI-compatible chat completions provider used by OpenAI and DeepSeek."""

    def __init__(
        self,
        provider_id: str,
        config: OpenAIConfig,
        defaults: dict[str, Any],
    ) -> None:
        self.provider_id = provider_id
        self.config = config
        self.defaults = defaults

    @property
    def configured(self) -> bool:
        return bool(self.config.api_key)

    def supports_temperature(self, model: str) -> bool:
        if self.provider_id == "deepseek" and "reasoner" in model.lower():
            return False
        return True

    def supports_json_mode(self, model: str) -> bool:
        if self.provider_id == "deepseek" and "reasoner" in model.lower():
            return False
        return True

    def estimate_cost(
        self, model: str, usage: dict[str, int]
    ) -> tuple[float | None, str | None]:
        prices = self.config.price_table.get(model)
        if not prices:
            return None, None
        prompt_tokens = int(usage.get("prompt_tokens", 0))
        completion_tokens = int(usage.get("completion_tokens", 0))
        cost = (
            prompt_tokens * float(prices["input_per_million"])
            + completion_tokens * float(prices["output_per_million"])
        ) / 1_000_000
        return cost, str(prices.get("currency", "USD"))

    async def probe(self) -> tuple[bool, str]:
        if not self.configured:
            return False, "API key is not configured in the backend environment."
        timeout = min(float(self.defaults["timeout"]), 5.0)
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.get(
                    f"{self.config.base_url}/models",
                    headers={"Authorization": f"Bearer {self.config.api_key}"},
                )
            if 200 <= response.status_code < 300:
                return True, "Connection check passed (GET /models)."
            return (
                False,
                f"Connection check returned HTTP {response.status_code}. Key remains configured locally.",
            )
        except httpx.TimeoutException:
            return False, "Connection check timed out. Key remains configured locally."
        except httpx.HTTPError as exc:
            safe = safe_error_message(exc, [self.config.api_key])
            return False, f"Connection check failed: {safe}"

    async def generate_json(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        schema_name: str,
        model: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
        on_attempt: Callable[[], None] | None = None,
    ) -> ProviderResult:
        if not self.configured:
            raise ProviderNotConfigured(
                f"{self.provider_id.title()} API key is not configured on the backend."
            )
        selected_model = model or self.config.models[0]
        selected_temperature = (
            float(self.defaults["temperature"]) if temperature is None else temperature
        )
        selected_max_tokens = (
            int(self.defaults["max_tokens"]) if max_tokens is None else max_tokens
        )
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
        body: dict[str, Any] = {
            "model": selected_model,
            "messages": messages,
            "max_tokens": selected_max_tokens,
            "stream": False,
        }
        if self.supports_temperature(selected_model):
            body["temperature"] = selected_temperature
        if self.supports_json_mode(selected_model):
            body["response_format"] = {"type": "json_object"}

        attempts_allowed = int(self.defaults["retry_attempts"]) + 1
        retry_delay = float(os.getenv("COUNCIL_RETRY_DELAY", "0.65"))
        started = time.perf_counter()
        response: httpx.Response | None = None
        used_body = dict(body)
        attempt_index = 0
        http_attempts = 0
        json_mode_fallback_used = False

        while attempt_index < attempts_allowed:
            http_attempts += 1
            attempt_index += 1
            if on_attempt is not None:
                on_attempt()
            try:
                async with httpx.AsyncClient(
                    timeout=float(self.defaults["timeout"])
                ) as client:
                    response = await client.post(
                        f"{self.config.base_url}/chat/completions",
                        headers={
                            "Authorization": f"Bearer {self.config.api_key}",
                            "Content-Type": "application/json",
                        },
                        json=used_body,
                    )
                if (
                    response.status_code == 400
                    and "response_format" in used_body
                    and not json_mode_fallback_used
                ):
                    # Some OpenAI-compatible gateways reject JSON mode even when chat works.
                    used_body = dict(used_body)
                    used_body.pop("response_format", None)
                    json_mode_fallback_used = True
                    # This compatibility fallback is always attempted, even with retry_attempts=0.
                    attempts_allowed += 1
                    continue
                if (
                    response.status_code in {429, 500, 502, 503, 504}
                    and attempt_index < attempts_allowed
                ):
                    delay = retry_delay * (2 ** max(0, attempt_index - 1))
                    retry_after = response.headers.get("retry-after")
                    if retry_after:
                        try:
                            delay = max(delay, min(float(retry_after), 8.0))
                        except ValueError:
                            pass
                    if delay > 0:
                        await asyncio.sleep(delay)
                    continue
                if 200 <= response.status_code < 300:
                    break
                detail = safe_error_message(
                    response.text[:500], [self.config.api_key]
                )
                if response.status_code in {401, 403}:
                    raise ProviderError(
                        f"{self.provider_id.title()} authentication failed (HTTP {response.status_code}).",
                        attempts=http_attempts,
                    )
                raise ProviderError(
                    f"{self.provider_id.title()} returned HTTP {response.status_code}: {detail}",
                    attempts=http_attempts,
                )
            except ProviderError:
                raise
            except httpx.TimeoutException as exc:
                if attempt_index < attempts_allowed:
                    delay = retry_delay * (2 ** max(0, attempt_index - 1))
                    if delay > 0:
                        await asyncio.sleep(delay)
                    continue
                raise ProviderError(
                    f"{self.provider_id.title()} request timed out after "
                    f"{self.defaults['timeout']:.0f}s.",
                    attempts=http_attempts,
                ) from exc
            except httpx.HTTPError as exc:
                if attempt_index < attempts_allowed:
                    delay = retry_delay * (2 ** max(0, attempt_index - 1))
                    if delay > 0:
                        await asyncio.sleep(delay)
                    continue
                raise ProviderError(
                    f"{self.provider_id.title()} network error: "
                    f"{safe_error_message(exc, [self.config.api_key])}",
                    attempts=http_attempts,
                ) from exc

        if response is None:
            raise ProviderError(
                f"{self.provider_id.title()} request failed without a response.",
                attempts=http_attempts,
            )
        if not (200 <= response.status_code < 300):
            raise ProviderError(
                f"{self.provider_id.title()} returned HTTP {response.status_code}.",
                attempts=http_attempts,
            )
        try:
            payload = response.json()
        except ValueError as exc:
            raise ProviderError(
                f"{self.provider_id.title()} returned a non-JSON HTTP response.",
                attempts=http_attempts,
            ) from exc

        try:
            content = payload["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise ProviderError(
                f"{self.provider_id.title()} response did not include message content.",
                attempts=http_attempts,
            ) from exc
        if isinstance(content, list):
            content = "".join(
                str(part.get("text", ""))
                for part in content
                if isinstance(part, dict)
            )
        if not isinstance(content, str) or not content.strip():
            raise ProviderError(
                f"{self.provider_id.title()} returned an empty message.",
                attempts=http_attempts,
            )
        usage_raw = payload.get("usage") if isinstance(payload, dict) else {}
        usage: dict[str, int] = {}
        if isinstance(usage_raw, dict):
            for key in ("prompt_tokens", "completion_tokens", "total_tokens"):
                value = usage_raw.get(key)
                if isinstance(value, int):
                    usage[key] = value
        if "total_tokens" not in usage and usage:
            usage["total_tokens"] = usage.get("prompt_tokens", 0) + usage.get(
                "completion_tokens", 0
            )
        cost, currency = self.estimate_cost(selected_model, usage)
        try:
            parsed = parse_json_content(content)
        except JSONParseError as exc:
            raise JSONParseError(
                str(exc),
                attempts=http_attempts,
                usage=usage,
                estimated_cost=cost,
            ) from exc
        latency_ms = max(1, int((time.perf_counter() - started) * 1000))
        return ProviderResult(
            data=parsed,
            raw_text=content,
            latency_ms=latency_ms,
            usage=usage,
            provider=self.provider_id,
            model=selected_model,
            estimated_cost=cost,
            currency=currency,
            attempts=http_attempts,
        )


class ProviderRegistry:
    def __init__(self, settings: AppSettings) -> None:
        self.settings = settings
        defaults = {
            "temperature": settings.temperature,
            "max_tokens": settings.max_tokens,
            "timeout": settings.request_timeout,
            "retry_attempts": settings.retry_attempts,
        }
        self.demo = DemoProvider()
        self.manual = ManualProvider()
        self.real: dict[str, OpenAICompatibleProvider] = {
            "openai": OpenAICompatibleProvider(
                "openai", settings.openai, defaults
            ),
            "deepseek": OpenAICompatibleProvider(
                "deepseek", settings.deepseek, defaults
            ),
        }
        self.connection_ttl_seconds = float(settings.connectivity_ttl_seconds)
        self._receipts: dict[tuple[str, str], dict[str, Any]] = {}
        self._probe_locks: dict[str, asyncio.Lock] = {
            name: asyncio.Lock() for name in self.real
        }

    @property
    def configured_real_providers(self) -> list[str]:
        return [name for name, provider in self.real.items() if provider.configured]

    def configured_provider(self, provider_id: str) -> OpenAICompatibleProvider:
        provider = self.real.get(provider_id)
        if provider is None:
            raise ProviderNotConfigured(f"Unknown provider: {provider_id}")
        if not provider.configured:
            raise ProviderNotConfigured(
                f"{provider_id.title()} is not configured on the backend. "
                "Add its API key to .env or use Demo / Manual mode."
            )
        return provider

    def resolve_model(
        self, provider_id: str, requested_model: str | None = None
    ) -> tuple[OpenAICompatibleProvider, str]:
        provider = self.configured_provider(provider_id)
        model = requested_model or provider.config.models[0]
        if requested_model and requested_model not in provider.config.models:
            raise ProviderNotConfigured(
                f"Model '{requested_model}' is not in the backend catalog for {provider_id}. "
                "Update the provider's *_MODELS environment variable first."
            )
        return provider, model

    @staticmethod
    def _utc_iso(value: datetime) -> str:
        return value.astimezone(UTC).isoformat().replace("+00:00", "Z")

    @staticmethod
    def _parse_timestamp(value: str | None) -> datetime | None:
        if not value:
            return None
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None

    def _receipt_is_active(self, receipt: dict[str, Any] | None) -> bool:
        if not receipt or receipt.get("status") != "connected":
            return False
        expires = self._parse_timestamp(receipt.get("expires_at"))
        return bool(expires and expires > datetime.now(UTC))

    @staticmethod
    def _public_receipt(receipt: dict[str, Any] | None) -> dict[str, Any] | None:
        if not receipt:
            return None
        return {
            "provider": receipt.get("provider"),
            "model": receipt.get("model"),
            "scope": receipt.get("scope", "provider_catalog"),
            "status": receipt.get("status"),
            "latency_ms": int(receipt.get("latency_ms", 0)),
            "tested_at": receipt.get("tested_at"),
            "expires_at": receipt.get("expires_at"),
            "error": receipt.get("error"),
        }

    def record_connection_receipt(
        self,
        provider_id: str,
        model: str | None = None,
        *,
        status: str = "connected",
        latency_ms: int = 0,
        tested_at: str | None = None,
        expires_at: str | None = None,
        error: str | None = None,
        ttl_seconds: float | None = None,
    ) -> dict[str, Any]:
        provider = self.real.get(provider_id)
        if provider is None:
            raise ProviderNotConfigured(f"Unknown provider: {provider_id}")
        selected_model = model or provider.config.models[0]
        if selected_model not in provider.config.models:
            raise ProviderNotConfigured(
                f"Model '{selected_model}' is not in the backend catalog for {provider_id}."
            )
        if status not in {"connected", "failed"}:
            raise ValueError("status must be 'connected' or 'failed'")
        now = datetime.now(UTC)
        tested = self._parse_timestamp(tested_at) or now
        ttl = self.connection_ttl_seconds if ttl_seconds is None else float(ttl_seconds)
        expires = self._parse_timestamp(expires_at) or (tested + timedelta(seconds=ttl))
        receipt = {
            "provider": provider_id,
            "model": selected_model,
            "scope": "provider_catalog",
            "status": status,
            "latency_ms": max(0, int(latency_ms)),
            "tested_at": self._utc_iso(tested),
            "expires_at": self._utc_iso(expires),
            "error": safe_error_message(error, [provider.config.api_key]) if error else None,
        }
        # GET /models verifies provider connectivity and credential acceptance,
        # not model-specific generation. A receipt therefore applies to the
        # provider's current catalog while retaining the triggering model.
        self._receipts[(provider_id, "*")] = receipt
        return dict(receipt)

    def mark_connected(
        self,
        provider_id: str,
        model: str | None = None,
        *,
        latency_ms: int = 1,
        ttl_seconds: float | None = None,
    ) -> dict[str, Any]:
        """Production receipt writer used by tests and trusted diagnostic code."""
        return self.record_connection_receipt(
            provider_id,
            model,
            status="connected",
            latency_ms=latency_ms,
            ttl_seconds=ttl_seconds,
        )

    def get_connection_receipt(
        self, provider_id: str, model: str | None = None
    ) -> dict[str, Any] | None:
        provider = self.real.get(provider_id)
        if provider is None:
            return None
        selected_model = model or (provider.config.models[0] if provider.config.models else "")
        receipt = self._receipts.get((provider_id, "*"))
        if receipt is None:
            receipt = self._receipts.get((provider_id, selected_model))
        return self._public_receipt(receipt)

    def require_connected(self, provider_id: str, model: str | None = None) -> dict[str, Any]:
        provider, selected_model = self.resolve_model(provider_id, model)
        receipt = self._receipts.get((provider.provider_id, "*"))
        if receipt is None:
            receipt = self._receipts.get((provider.provider_id, selected_model))
        if self._receipt_is_active(receipt):
            return dict(receipt or {})
        detail = "no connectivity test receipt exists"
        if receipt:
            expires = self._parse_timestamp(receipt.get("expires_at"))
            if receipt.get("status") == "failed":
                detail = f"the latest connectivity test failed: {receipt.get('error') or 'unknown error'}"
            elif expires and expires <= datetime.now(UTC):
                detail = f"the receipt expired at {receipt.get('expires_at')}"
        raise ProviderConnectionRequired(
            f"Connectivity is not verified for provider {provider.provider_id} "
            f"(requested model {selected_model}): {detail}. Run POST /api/providers/test "
            "for this provider before starting a real evaluation. The test checks provider-level "
            "/models access, not generation with a specific model."
        )

    async def test_connection(
        self, provider_id: str, model: str | None = None
    ) -> dict[str, Any]:
        if provider_id not in self.real:
            raise ProviderNotConfigured(
                f"Unsupported provider '{provider_id}'. Use openai, deepseek, demo or manual."
            )
        provider = self.real[provider_id]
        if not provider.config.models:
            raise ProviderNotConfigured(f"No models are configured for {provider_id}.")
        selected_model = model or provider.config.models[0]
        if selected_model not in provider.config.models:
            raise ProviderNotConfigured(
                f"Model '{selected_model}' is not in the backend catalog for {provider_id}."
            )
        async with self._probe_locks[provider_id]:
            started = time.perf_counter()
            if not provider.configured:
                ok = False
                note = "API key is not configured in the backend environment."
            else:
                try:
                    ok, note = await provider.probe()
                except Exception as exc:
                    ok = False
                    note = f"Connection check failed: {safe_error_message(exc, [provider.config.api_key])}"
            latency_ms = max(0, int((time.perf_counter() - started) * 1000))
            receipt = self.record_connection_receipt(
                provider_id,
                selected_model,
                status="connected" if ok else "failed",
                latency_ms=latency_ms,
                error=None if ok else note,
            )
            return self._public_receipt(receipt) or {}

    async def probe_provider(
        self, provider_id: str, model: str | None = None
    ) -> tuple[bool, str]:
        """Explicit diagnostic probe; never called by GET /settings."""
        receipt = await self.test_connection(provider_id, model)
        connected = receipt.get("status") == "connected"
        note = (
            f"Connection check passed in {receipt.get('latency_ms', 0)} ms."
            if connected
            else str(receipt.get("error") or "Connection check failed.")
        )
        return connected, note

    def _model_catalog(self, provider: OpenAICompatibleProvider) -> list[dict[str, Any]]:
        catalog: list[dict[str, Any]] = []
        for model in provider.config.models:
            price = provider.config.price_table.get(model)
            entry: dict[str, Any] = {
                "id": model,
                "name": model,
                "context_label": "Configured via environment",
                "pricing_available": bool(price),
            }
            if price:
                entry.update(
                    {
                        "input_per_million": price["input_per_million"],
                        "output_per_million": price["output_per_million"],
                        "currency": price["currency"],
                    }
                )
            catalog.append(entry)
        return catalog

    async def settings_payload(self) -> dict[str, Any]:
        providers: list[dict[str, Any]] = []
        for provider_id in ("openai", "deepseek"):
            provider = self.real[provider_id]
            provider_receipts = [
                receipt
                for (key_provider, _key_model), receipt in self._receipts.items()
                if key_provider == provider_id
            ]
            active = [
                receipt
                for receipt in provider_receipts
                if self._parse_timestamp(receipt.get("expires_at"))
                and (self._parse_timestamp(receipt.get("expires_at")) or datetime.now(UTC))
                > datetime.now(UTC)
            ]
            active_connected = [
                receipt for receipt in active if receipt.get("status") == "connected"
            ]
            active_failed = [
                receipt for receipt in active if receipt.get("status") == "failed"
            ]
            latest = max(
                provider_receipts,
                key=lambda item: str(item.get("tested_at", "")),
                default=None,
            )
            if not provider.configured:
                status = "unconfigured"
                note = "API key is not configured in the backend environment."
            elif active_connected:
                status = "connected"
                note = (
                    "Provider-level connectivity is verified for the current model catalog "
                    f"({len(provider.config.models)} model(s)); the last probe used "
                    f"'{latest.get('model') if latest else provider.config.models[0]}'. "
                    "This tests GET /models access, not generation with every individual model. "
                    f"Receipt expires after {int(self.connection_ttl_seconds)} seconds."
                )
            elif active_failed:
                status = "failed"
                note = str(active_failed[-1].get("error") or "The latest connectivity check failed.")
            else:
                status = "untested"
                if latest:
                    note = (
                        "The previous connectivity receipt has expired. "
                        "Run a new connection test before starting a real evaluation."
                    )
                else:
                    note = (
                        "Configured, but no provider-level connectivity receipt exists. "
                        "Run POST /api/providers/test before starting a real evaluation."
                    )
            providers.append(
                {
                    "id": provider_id,
                    "name": "OpenAI" if provider_id == "openai" else "DeepSeek",
                    "configured": provider.configured,
                    "status": status,
                    "models": self._model_catalog(provider),
                    "base_url": provider.config.base_url,
                    "note": note,
                    "last_test": self._public_receipt(latest),
                    "supports_temperature": any(
                        provider.supports_temperature(model)
                        for model in provider.config.models
                    ),
                    "supports_json_mode": any(
                        provider.supports_json_mode(model)
                        for model in provider.config.models
                    ),
                }
            )
        providers.extend(
            [
                {
                    "id": "demo",
                    "name": "Demo Provider",
                    "configured": True,
                    "status": "available_locally",
                    "models": [
                        {
                            "id": "council-demo-v1",
                            "name": "Council Demo Simulation",
                            "context_label": "Local preset simulation",
                            "pricing_available": True,
                            "input_per_million": 0,
                            "output_per_million": 0,
                            "currency": "USD",
                        }
                    ],
                    "note": "Clearly labelled simulated reasoning. No external API call or charge.",
                    "supports_temperature": False,
                    "supports_json_mode": True,
                },
                {
                    "id": "manual",
                    "name": "Manual Responses",
                    "configured": True,
                    "status": "available_locally",
                    "models": [],
                    "note": "Paste responses from any platform for side-by-side human review.",
                    "supports_temperature": False,
                    "supports_json_mode": False,
                },
            ]
        )
        return {
            "providers": providers,
            "defaults": {
                "max_rounds": self.settings.max_rounds,
                "max_tokens": self.settings.max_tokens,
                "temperature": self.settings.temperature,
                "timeout_seconds": self.settings.request_timeout,
            },
            "demo_notice": (
                "Demo content is simulated for classroom presentation and is never "
                "presented as a real model call."
            ),
            "connection_receipt_ttl_seconds": self.connection_ttl_seconds,
        }
