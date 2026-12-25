from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parents[2]
load_dotenv(ROOT_DIR / ".env")


def _as_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _as_int(value: str | None, default: int, *, minimum: int = 0, maximum: int = 100000) -> int:
    try:
        parsed = int(value or default)
    except (TypeError, ValueError):
        parsed = default
    return max(minimum, min(maximum, parsed))


def _as_float(
    value: str | None,
    default: float,
    *,
    minimum: float = 0.0,
    maximum: float = 10.0,
) -> float:
    try:
        parsed = float(value if value not in (None, "") else default)
    except (TypeError, ValueError):
        parsed = default
    return max(minimum, min(maximum, parsed))


def _split_csv(value: str | None, fallback: list[str]) -> list[str]:
    if not value:
        return fallback
    items = [item.strip() for item in value.split(",") if item.strip()]
    return items or fallback


def _parse_price_table(raw: str | None) -> dict[str, dict[str, Any]]:
    if not raw:
        return {}
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        return {}
    if not isinstance(parsed, dict):
        return {}
    clean: dict[str, dict[str, Any]] = {}
    for model, prices in parsed.items():
        if not isinstance(prices, dict):
            continue
        try:
            clean[str(model)] = {
                "input_per_million": float(prices["input_per_million"]),
                "output_per_million": float(prices["output_per_million"]),
                "currency": str(prices.get("currency", "USD")),
            }
        except (KeyError, TypeError, ValueError):
            continue
    return clean


@dataclass(slots=True)
class OpenAIConfig:
    api_key: str = ""
    base_url: str = "https://api.openai.com/v1"
    models: list[str] = field(default_factory=lambda: ["gpt-4.1-mini", "gpt-4.1"])
    price_table: dict[str, dict[str, Any]] = field(default_factory=dict)


@dataclass(slots=True)
class AppSettings:
    data_dir: Path
    database_path: Path
    openai: OpenAIConfig
    deepseek: OpenAIConfig
    temperature: float
    max_tokens: int
    max_rounds: int
    request_timeout: float
    retry_attempts: int
    demo_delay: float
    cors_origins: list[str]
    connectivity_ttl_seconds: float = 300.0
    max_llm_calls: int = 30
    max_total_tokens: int = 200_000
    max_estimated_cost_usd: float = 2.0
    max_wall_seconds: float = 600.0

    @property
    def configured_real_providers(self) -> list[str]:
        providers: list[str] = []
        if self.openai.api_key:
            providers.append("openai")
        if self.deepseek.api_key:
            providers.append("deepseek")
        return providers


def get_settings() -> AppSettings:
    data_dir_raw = os.getenv("COUNCIL_DATA_DIR", "./data")
    data_dir = Path(data_dir_raw).expanduser()
    if not data_dir.is_absolute():
        data_dir = (ROOT_DIR / data_dir).resolve()
    data_dir.mkdir(parents=True, exist_ok=True)

    openai = OpenAIConfig(
        api_key=os.getenv("OPENAI_API_KEY", "").strip(),
        base_url=os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/"),
        models=_split_csv(os.getenv("OPENAI_MODELS"), ["gpt-4.1-mini", "gpt-4.1"]),
        price_table=_parse_price_table(os.getenv("OPENAI_PRICE_TABLE")),
    )
    deepseek = OpenAIConfig(
        api_key=os.getenv("DEEPSEEK_API_KEY", "").strip(),
        base_url=os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com").rstrip("/"),
        models=_split_csv(
            os.getenv("DEEPSEEK_MODELS"), ["deepseek-chat", "deepseek-reasoner"]
        ),
        price_table=_parse_price_table(os.getenv("DEEPSEEK_PRICE_TABLE")),
    )
    cors_default = (
        "http://127.0.0.1:5173,http://localhost:5173,"
        "http://127.0.0.1:4173,http://localhost:4173"
    )
    return AppSettings(
        data_dir=data_dir,
        database_path=data_dir / "council.db",
        openai=openai,
        deepseek=deepseek,
        temperature=_as_float(
            os.getenv("COUNCIL_DEFAULT_TEMPERATURE"), 0.35, maximum=2.0
        ),
        max_tokens=_as_int(
            os.getenv("COUNCIL_MAX_TOKENS"), 1800, minimum=256, maximum=16000
        ),
        max_rounds=_as_int(os.getenv("COUNCIL_MAX_ROUNDS"), 2, maximum=2),
        request_timeout=_as_float(
            os.getenv("COUNCIL_REQUEST_TIMEOUT"), 90.0, minimum=3.0, maximum=600.0
        ),
        retry_attempts=_as_int(os.getenv("COUNCIL_RETRY_ATTEMPTS"), 2, maximum=4),
        demo_delay=_as_float(
            os.getenv("COUNCIL_DEMO_DELAY"), 0.35, minimum=0.0, maximum=5.0
        ),
        cors_origins=_split_csv(
            os.getenv("COUNCIL_CORS_ORIGINS"), cors_default.split(",")
        ),
        connectivity_ttl_seconds=_as_float(
            os.getenv("COUNCIL_CONNECTIVITY_TTL_SECONDS"),
            300.0,
            minimum=5.0,
            maximum=3600.0,
        ),
        max_llm_calls=_as_int(
            os.getenv("COUNCIL_BUDGET_MAX_LLM_CALLS"), 30, minimum=1, maximum=500
        ),
        max_total_tokens=_as_int(
            os.getenv("COUNCIL_BUDGET_MAX_TOTAL_TOKENS"),
            200_000,
            minimum=100,
            maximum=5_000_000,
        ),
        max_estimated_cost_usd=_as_float(
            os.getenv("COUNCIL_BUDGET_MAX_COST_USD"),
            2.0,
            minimum=0.0,
            maximum=1000.0,
        ),
        max_wall_seconds=_as_float(
            os.getenv("COUNCIL_BUDGET_MAX_WALL_SECONDS"),
            600.0,
            minimum=1.0,
            maximum=7200.0,
        ),
    )


def debug_enabled() -> bool:
    return _as_bool(os.getenv("COUNCIL_DEBUG"), False)

