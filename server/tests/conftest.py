from __future__ import annotations

import os
import tempfile
import time
from pathlib import Path
from typing import Any, Callable

os.environ.setdefault(
    "COUNCIL_DATA_DIR", tempfile.mkdtemp(prefix="the-council-test-bootstrap-")
)
os.environ.setdefault("COUNCIL_DEMO_DELAY", "0.001")
os.environ.setdefault("COUNCIL_RETRY_DELAY", "0")

import pytest
from fastapi.testclient import TestClient

from server.app.config import AppSettings, OpenAIConfig
from server.app.main import create_app


def build_settings(
    data_dir: Path,
    *,
    openai_key: str = "",
    deepseek_key: str = "",
    openai_models: list[str] | None = None,
    deepseek_models: list[str] | None = None,
    demo_delay: float = 0.001,
    retry_attempts: int = 0,
    request_timeout: float = 4.0,
    cors_origins: list[str] | None = None,
) -> AppSettings:
    return AppSettings(
        data_dir=data_dir,
        database_path=data_dir / "council.db",
        openai=OpenAIConfig(
            api_key=openai_key,
            base_url="https://openai.invalid/v1",
            models=openai_models or ["gpt-test-a", "gpt-test-b"],
        ),
        deepseek=OpenAIConfig(
            api_key=deepseek_key,
            base_url="https://deepseek.invalid/v1",
            models=deepseek_models or ["deepseek-test-a", "deepseek-test-b"],
        ),
        temperature=0.25,
        max_tokens=1400,
        max_rounds=2,
        request_timeout=request_timeout,
        retry_attempts=retry_attempts,
        demo_delay=demo_delay,
        cors_origins=cors_origins or ["http://127.0.0.1:5173"],
    )


@pytest.fixture
def settings_factory(tmp_path: Path) -> Callable[..., AppSettings]:
    counter = 0

    def factory(**overrides: Any) -> AppSettings:
        nonlocal counter
        counter += 1
        data_dir = tmp_path / f"store-{counter}"
        data_dir.mkdir(parents=True, exist_ok=True)
        return build_settings(data_dir, **overrides)

    return factory


@pytest.fixture
def client(settings_factory: Callable[..., AppSettings]) -> TestClient:
    settings = settings_factory()
    with TestClient(create_app(settings)) as test_client:
        yield test_client


def wait_for_session(
    client: TestClient, session_id: str, *, timeout: float = 8.0
) -> dict[str, Any]:
    deadline = time.monotonic() + timeout
    last: dict[str, Any] = {}
    while time.monotonic() < deadline:
        response = client.get(f"/api/sessions/{session_id}")
        if response.status_code == 200:
            last = response.json()
            if last.get("status") in {"complete", "partial", "failed"}:
                return last
        time.sleep(0.01)
    raise AssertionError(
        f"Session {session_id} did not settle within {timeout}s; last state: "
        f"{last.get('status')} / {last.get('current_stage')} / {last.get('error')}"
    )


def create_and_wait(
    client: TestClient, payload: dict[str, Any], *, timeout: float = 8.0
) -> dict[str, Any]:
    response = client.post("/api/sessions", json=payload)
    assert response.status_code == 201, response.text
    return wait_for_session(client, response.json()["id"], timeout=timeout)

