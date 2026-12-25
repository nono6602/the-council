from __future__ import annotations

import asyncio
import copy
import json
import re
import threading
from typing import Any

import pytest
from fastapi.testclient import TestClient

from server.app.invariants import (
    apply_report_epistemics,
    enforce_minority_rule,
    public_session_view,
)
from server.app.main import create_app
from server.app.normalizers import (
    JSONParseError,
    freeze_candidate_set,
    normalize_adaptive,
    normalize_bias_audit,
    normalize_cross_reviews,
    normalize_finding,
    normalize_model_probe,
    normalize_personalisation,
    normalize_report,
    normalize_supplement_response,
)

from .conftest import create_and_wait, wait_for_session
from .fakes import FakeOpenAIProvider, attach_fake_provider


def _career_payload(**overrides: Any) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "question": "I prefer stability, but what career paths should I consider after graduating?",
        "mode": "demo",
        "personalization_mode": "objective_first",
        "max_rounds": 1,
        "locale": "en",
        "demo_case_id": "career-decisions",
    }
    payload.update(overrides)
    return payload


def _single_payload(**overrides: Any) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "question": "Which pilot should a small community organisation launch first?",
        "mode": "single_model",
        "personalization_mode": "objective_first",
        "max_rounds": 0,
        "locale": "en",
        "provider": "openai",
        "model": "gpt-test-a",
    }
    payload.update(overrides)
    return payload


class BlockingSchemaFake(FakeOpenAIProvider):
    """Pause one provider role so tests can inspect a genuinely running session."""

    def __init__(self, schema_name: str, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.block_schema = schema_name
        self.blocked = threading.Event()
        self.release = threading.Event()

    async def generate_json(self, **kwargs: Any) -> Any:
        if (
            kwargs.get("schema_name") == self.block_schema
            and not self.blocked.is_set()
        ):
            self.blocked.set()
            await asyncio.to_thread(self.release.wait, 10)
        return await super().generate_json(**kwargs)


class MaliciousRankingFake(FakeOpenAIProvider):
    def _response(
        self,
        schema_name: str,
        model: str,
        system_prompt: str,
        user_prompt: str,
    ) -> dict[str, Any]:
        if schema_name == "personalisation_ranking":
            return {
                "before_label": "Objective order",
                "after_label": "Tampered order",
                "options": [
                    {
                        "id": "option-1",
                        "label": "Run a two-week pilot",
                        "rank_after": 4,
                    },
                    {
                        "id": "option-1",
                        "label": "Duplicate option-1",
                        "rank_after": 1,
                    },
                    {
                        "id": "ghost-99",
                        "label": "Keep a do-nothing comparator",
                        "rank_after": 1,
                    },
                    {
                        "id": "option-4",
                        "label": "TAMPERED LABEL",
                        "rank_after": 2,
                    },
                ],
                "changes": [
                    {
                        "option_id": "ghost-99",
                        "from_rank": 1,
                        "to_rank": 4,
                        "reason": "MODEL_SUPPLIED_CHANGE_MUST_BE_IGNORED",
                    }
                ],
                "preserved": ["MODEL_SUPPLIED_PRESERVED_MUST_BE_IGNORED"],
                "disclosure": "Ranking attempt retained for invariant testing.",
            }
        return super()._response(schema_name, model, system_prompt, user_prompt)


class DuplicateAdaptiveFake(FakeOpenAIProvider):
    def _response(
        self,
        schema_name: str,
        model: str,
        system_prompt: str,
        user_prompt: str,
    ) -> dict[str, Any]:
        if schema_name == "adaptive_decision":
            return {
                "decision": "request_followup",
                "rationale": "Repeat the exact same check in the next round.",
                "requests": [
                    {
                        "target_expert_id": "domain-1",
                        "prompt": "Repeat the exact same comparator test.",
                        "reason": "Duplicate fingerprint regression.",
                    }
                ],
                "questions_for_user": [],
            }
        return super()._response(schema_name, model, system_prompt, user_prompt)


class NoProgressFake(FakeOpenAIProvider):
    def _response(
        self,
        schema_name: str,
        model: str,
        system_prompt: str,
        user_prompt: str,
    ) -> dict[str, Any]:
        if schema_name == "supplemental_response":
            return {
                "summary": "This round only restates evidence already supplied.",
                "key_points": [],
                "revisions": [],
                "evidence": [
                    {
                        "type": "unverified_claim",
                        "claim": "The task asks for an evaluation.",
                        "basis": "Directly stated in the current prompt.",
                        "verification_status": "unverified",
                    }
                ],
                "uncertainties": [],
            }
        return super()._response(schema_name, model, system_prompt, user_prompt)


class EmptyCrossReviewFake(FakeOpenAIProvider):
    def _response(
        self,
        schema_name: str,
        model: str,
        system_prompt: str,
        user_prompt: str,
    ) -> dict[str, Any]:
        if schema_name == "cross_review":
            return {}
        return super()._response(schema_name, model, system_prompt, user_prompt)


class EmptySynthesisFake(FakeOpenAIProvider):
    def _response(
        self,
        schema_name: str,
        model: str,
        system_prompt: str,
        user_prompt: str,
    ) -> dict[str, Any]:
        if schema_name == "final_synthesis":
            return {}
        return super()._response(schema_name, model, system_prompt, user_prompt)


class MinorityRuleFake(FakeOpenAIProvider):
    def _response(
        self,
        schema_name: str,
        model: str,
        system_prompt: str,
        user_prompt: str,
    ) -> dict[str, Any]:
        data = super()._response(schema_name, model, system_prompt, user_prompt)
        if schema_name == "cross_review":
            reviews = data.get("reviews") or []
            if reviews:
                reviews[0]["stance"] = "challenge"
                reviews[0]["flags"] = [
                    {
                        "type": "missing_alternatives",
                        "target_claim": (
                            "finds that the current prompt supports a staged test"
                        ),
                        "critique": (
                            "The response omits a do-nothing comparator and a firm stop condition."
                        ),
                        "severity": "material",
                    }
                ]
            return data
        if schema_name == "final_synthesis":
            data["minority_opinions"] = []
            data["agreement"].append(
                {
                    "title": "Chair and failed expert must be filtered",
                    "description": "Synthetic author-filter test.",
                    "expert_ids": ["chair", "domain-2"],
                }
            )
            return data
        return data


def _make_client(
    settings_factory: Any,
    *,
    fake: FakeOpenAIProvider | None = None,
    mark_connected: bool = False,
    **overrides: Any,
) -> TestClient:
    settings = settings_factory(
        openai_key="fake-openai-key-for-tests",
        openai_models=["gpt-test-a", "gpt-test-b"],
        **overrides,
    )
    client = TestClient(create_app(settings))
    if fake is not None:
        attach_fake_provider(client, fake, mark_connected=mark_connected)
    return client


def _all_absent(
    haystack: str,
    needles: list[str],
    *,
    word_tokens: bool = False,
    case_sensitive: bool = False,
) -> None:
    searchable = haystack if case_sensitive else haystack.lower()
    for needle in needles:
        if not needle:
            continue
        target = needle if case_sensitive else needle.lower()
        if word_tokens:
            match = re.search(
                rf"(?<![A-Za-z0-9_]){re.escape(target)}(?![A-Za-z0-9_])",
                searchable,
            )
            assert match is None, f"Found identity token {needle!r}"
        else:
            assert target not in searchable, f"Found identity token {needle!r}"


def test_provider_gate_failure_connected_receipt_and_dual_model_catalog(
    settings_factory: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    fake = FakeOpenAIProvider(max_supplemental_rounds=0)
    with _make_client(settings_factory, fake=fake, mark_connected=False) as client:
        registry = client.app.state.council.registry
        probe_calls = 0
        outcome = {"result": (True, "Connection check passed in test.")}

        async def fake_probe() -> tuple[bool, str]:
            nonlocal probe_calls
            probe_calls += 1
            return outcome["result"]

        monkeypatch.setattr(registry.real["openai"], "probe", fake_probe)

        settings = client.get("/api/settings")
        assert settings.status_code == 200
        openai = next(
            item for item in settings.json()["providers"] if item["id"] == "openai"
        )
        assert openai["status"] == "untested"
        assert openai["last_test"] is None
        assert probe_calls == 0
        assert "fake-openai-key-for-tests" not in settings.text

        blocked_session = client.post("/api/sessions", json=_single_payload())
        assert blocked_session.status_code == 503
        assert blocked_session.json()["code"] == "provider_not_connected"

        blocked_multi = client.post(
            "/api/sessions",
            json=_single_payload(mode="multi_model", model=None),
        )
        assert blocked_multi.status_code == 503

        blocked_manual = client.post(
            "/api/sessions",
            json={
                "question": "Compare two pasted answers about local transport.",
                "mode": "manual",
                "personalization_mode": "zero_context",
                "max_rounds": 0,
                "locale": "en",
                "provider": "openai",
                "manual_responses": [
                    {
                        "label": "Imported A",
                        "platform": "ChatGPT",
                        "content": "One manually pasted answer.",
                    }
                ],
            },
        )
        assert blocked_manual.status_code == 503
        assert probe_calls == 0

        outcome["result"] = (False, "Connection check returned HTTP 401.")
        failed = client.post(
            "/api/providers/test",
            json={"provider": "openai", "model": "gpt-test-a"},
        )
        assert failed.status_code == 200, failed.text
        assert failed.json()["status"] == "failed"
        assert "HTTP 401" in failed.json()["error"]
        assert probe_calls == 1
        failed_settings = client.get("/api/settings").json()
        failed_openai = next(
            item for item in failed_settings["providers"] if item["id"] == "openai"
        )
        assert failed_openai["status"] == "failed"
        assert failed_openai["last_test"]["status"] == "failed"
        rejected = client.post("/api/sessions", json=_single_payload())
        assert rejected.status_code == 503
        assert "latest connectivity test failed" in rejected.json()["detail"]

        outcome["result"] = (True, "Connection check passed in test.")
        connected = client.post(
            "/api/providers/test",
            json={"provider": "openai", "model": "gpt-test-a"},
        )
        assert connected.status_code == 200, connected.text
        receipt = connected.json()
        assert receipt["status"] == "connected"
        assert receipt["model"] == "gpt-test-a"
        assert receipt["tested_at"] and receipt["expires_at"]
        assert probe_calls == 2
        connected_openai = next(
            item
            for item in client.get("/api/settings").json()["providers"]
            if item["id"] == "openai"
        )
        assert connected_openai["status"] == "connected"
        assert connected_openai["last_test"]["scope"] == "provider_catalog"

        session = create_and_wait(
            client,
            _single_payload(
                mode="multi_model",
                model=None,
                max_rounds=0,
                question="Should our team adopt a four-day work week?",
            ),
        )
        assert session["status"] == "complete", session.get("error")
        assert {item["assigned_model"] for item in session["experts"]} == {
            "gpt-test-a",
            "gpt-test-b",
        }
        assert len(session["model_comparison"]) == 2
        assert {
            item["requested_model"] for item in session["model_comparison"]
        } == {"gpt-test-a", "gpt-test-b"}

        registry.record_connection_receipt(
            "openai", "gpt-test-a", status="connected", ttl_seconds=-1
        )
        calls_before_action = len(fake.calls)
        blocked_action = client.post(
            f"/api/sessions/{session['id']}/actions",
            json={
                "action": "follow_up",
                "prompt": "What evidence would change the conclusion?",
            },
        )
        assert blocked_action.status_code == 503
        assert blocked_action.json()["code"] == "provider_not_connected"
        assert len(fake.calls) == calls_before_action


def test_explicit_per_run_context_authorization_demo_and_real(
    client: TestClient, settings_factory: Any
) -> None:
    token = "PREFERENCE_TOKEN_EXPLICIT_CONSENT_774"
    client.put(
        "/api/preferences",
        json={
            "mode": "objective_first",
            "preferences": [f"Protect {token}"],
            "background": ["Graduate this year"],
            "hard_constraints": ["Stay near family"],
            "priorities": ["Stability"],
            "current_stance": "I assume stability means a corporate job.",
            "consent_to_use": True,
        },
    )

    for mode in ("objective_first", "personalised", "challenge_me"):
        demo = create_and_wait(
            client,
            _career_payload(personalization_mode=mode, use_saved_context=False),
        )
        assert demo["status"] == "complete", demo.get("error")
        assert demo["use_saved_context"] is False
        assert demo["personalization_snapshot"]["preferences"] == []
        assert demo["personalization_snapshot"]["consent_to_use"] is False
        assert token not in json.dumps(demo, ensure_ascii=False)
        if mode == "objective_first":
            assert demo["report"]["personalisation"]["changes"] == []
            frozen = demo["objective_candidate_set"]
            assert frozen["baseline_hash"] == demo["report"]["personalisation"][
                "baseline_hash"
            ]
            assert demo["report"]["personalisation"]["set_equal"] is True
        if mode in {"personalised", "challenge_me"}:
            assert any(
                "no stored profile was authorised" in value.lower()
                or "no stored personal context" in value.lower()
                for value in [
                    demo["report"]["personalisation"].get("disclosure", ""),
                    *[
                        item.get("reason", "")
                        for item in demo["context_manifest"]
                        if item.get("stage") == "personalisation_ranking"
                    ],
                ]
            )

    fake = FakeOpenAIProvider(max_supplemental_rounds=0)
    with _make_client(settings_factory, fake=fake, mark_connected=True) as real_client:
        real_client.put(
            "/api/preferences",
            json={
                "mode": "personalised",
                "preferences": [f"Protect {token}"],
                "background": ["Graduate this year"],
                "hard_constraints": [],
                "priorities": [],
                "current_stance": "",
                "consent_to_use": True,
            },
        )
        real = create_and_wait(
            real_client,
            _single_payload(
                personalization_mode="personalised",
                use_saved_context=False,
            ),
        )
        assert real["status"] == "complete", real.get("error")
        assert real["personalization_snapshot"]["preferences"] == []
        assert real["personalization_snapshot"]["consent_to_use"] is False
        assert not [
            call
            for call in fake.calls
            if call["schema_name"] == "personalisation_ranking"
        ]
        for call in fake.calls:
            assert token not in call["system_prompt"] + call["user_prompt"]
        assert real["report"]["personalisation"]["set_equal"] is True
        assert real["report"]["personalisation"]["changes"] == []


def test_explicit_save_clear_all_and_restart_history_semantics(
    settings_factory: Any,
) -> None:
    blocking = BlockingSchemaFake("expert_assembly")
    settings = settings_factory(
        openai_key="fake-openai-key-for-tests",
        openai_models=["gpt-test-a", "gpt-test-b"],
    )
    with TestClient(create_app(settings)) as client:
        attach_fake_provider(client, blocking, mark_connected=True)
        created = client.post("/api/sessions", json=_single_payload())
        assert created.status_code == 201
        session_id = created.json()["id"]
        assert blocking.blocked.wait(5), "Real workflow did not reach provider block"

        assert client.get("/api/sessions").json()["items"] == []
        store = client.app.state.council.store
        assert store.get_session(session_id) is None
        running = client.get(f"/api/sessions/{session_id}").json()
        assert running["status"] == "running"
        assert running["is_saved"] is False

        saved = client.post(f"/api/sessions/{session_id}/save")
        assert saved.status_code == 200
        assert saved.json()["is_saved"] is True
        assert saved.json()["saved_at"]
        assert store.get_session(session_id) is not None
        assert [item["id"] for item in client.get("/api/sessions").json()["items"]] == [
            session_id
        ]

        cleared = client.delete("/api/sessions")
        assert cleared.status_code == 200
        assert cleared.json() == {"deleted": 1}
        assert client.get("/api/sessions").json()["items"] == []
        assert store.get_session(session_id) is None
        still_running = client.get(f"/api/sessions/{session_id}").json()
        assert still_running["status"] == "running"
        assert still_running["is_saved"] is False
        assert still_running["saved_at"] is None

        blocking.release.set()
        finished = wait_for_session(client, session_id)
        assert finished["status"] in {"complete", "partial"}
        assert client.get("/api/sessions").json()["items"] == []

    # Fresh service: unsaved work disappears; only explicitly saved work survives.
    restart_settings = settings_factory(demo_delay=0.001)
    with TestClient(create_app(restart_settings)) as first:
        unsaved = create_and_wait(first, _career_payload())
        kept = create_and_wait(first, _career_payload(title="Kept Snapshot"))
        saved_kept = first.post(f"/api/sessions/{kept['id']}/save")
        assert saved_kept.status_code == 200
        saved_id = kept["id"]
        unsaved_id = unsaved["id"]

    with TestClient(create_app(restart_settings)) as second:
        items = second.get("/api/sessions").json()["items"]
        assert [item["id"] for item in items] == [saved_id]
        assert second.get(f"/api/sessions/{saved_id}").status_code == 200
        assert second.get(f"/api/sessions/{unsaved_id}").status_code == 404

        store = second.app.state.council.store
        interrupted = store.get_session(saved_id)
        assert interrupted is not None
        interrupted["status"] = "running"
        interrupted["current_stage"] = "synthesis"
        interrupted["stop_record"] = None
        interrupted["adaptive_decisions"] = []
        interrupted["is_saved"] = True
        store.save_session(interrupted)

    with TestClient(create_app(restart_settings)) as third:
        recovered = third.get(f"/api/sessions/{saved_id}")
        assert recovered.status_code == 200
        body = recovered.json()
        assert body["status"] == "failed"
        assert body["is_saved"] is True
        assert body["stop_record"]["reason"] == "server_restart_interrupted"
        assert body["adaptive_decisions"][-1]["decision"] == "finish"
        assert body["adaptive_decisions"][-1]["terminal"] is True
        assert "restarted before" in body["error"].lower()
        assert "server restarted" in body["degraded_reason"].lower()


def test_objective_first_candidate_set_is_programmatically_restored() -> None:
    baseline = [
        {"id": "a", "label": "Alpha", "summary": "First", "tradeoffs": ["t1"]},
        {"id": "b", "label": "Beta", "summary": "Second", "tradeoffs": ["t2"]},
        {"id": "c", "label": "Gamma", "summary": "Third", "tradeoffs": ["t3"]},
        {"id": "d", "label": "Delta", "summary": "Fourth", "tradeoffs": ["t4"]},
    ]
    frozen = freeze_candidate_set(baseline, "objective_first")
    raw = {
        "options": [
            {"id": "a", "label": "Alpha", "rank_after": 4},
            {"id": "a", "label": "Alpha duplicate", "rank_after": 1},
            {"id": "wrong-id", "label": "Beta", "rank_after": 1},
            {"id": "never-existed", "label": "Invented", "rank_after": 2},
        ],
        "changes": [
            {
                "option_id": "never-existed",
                "from_rank": 1,
                "to_rank": 4,
                "reason": "MODEL_SUPPLIED_CHANGE",
            }
        ],
        "preserved": ["MODEL_SUPPLIED_PRESERVED"],
    }
    result = normalize_personalisation(
        raw,
        "objective_first",
        set(),
        frozen,
        context_note="Authorised preference",
    )
    assert result["set_equal"] is True
    assert result["baseline_option_ids"] == ["a", "b", "c", "d"]
    assert result["after_option_ids"] == ["b", "a", "c", "d"]
    assert result["baseline_hash"] == result["after_hash"]
    assert result["baseline_hash"] == frozen["baseline_hash"]
    assert result["verified_preserved_count"] == result["total"] == 4
    assert result["restored_option_ids"] == ["c", "d"]
    assert set(result["removed_unknown_ids"]) == {"wrong-id", "never-existed"}
    assert result["removed_duplicate_ids"] == ["a"]
    assert {item["rank_after"] for item in result["options"]} == {1, 2, 3, 4}
    assert {item["id"] for item in result["options"]} == {"a", "b", "c", "d"}
    assert {item["label"] for item in result["options"]} == {
        "Alpha",
        "Beta",
        "Gamma",
        "Delta",
    }
    assert all(
        "MODEL_SUPPLIED" not in item["reason"] for item in result["changes"]
    )
    assert all("MODEL_SUPPLIED" not in item for item in result["preserved"])
    assert {item["option_id"] for item in result["changes"]} == {"a", "b"}


def test_objective_first_real_flow_recovers_malicious_model_output(
    settings_factory: Any,
) -> None:
    fake = MaliciousRankingFake(max_supplemental_rounds=0)
    with _make_client(settings_factory, fake=fake, mark_connected=True) as client:
        client.put(
            "/api/preferences",
            json={
                "mode": "objective_first",
                "preferences": ["Protect stability and predictable work"],
                "background": [],
                "hard_constraints": [],
                "priorities": ["Stability"],
                "current_stance": "",
                "consent_to_use": True,
            },
        )
        session = create_and_wait(
            client,
            _single_payload(
                personalization_mode="objective_first",
                use_saved_context=True,
                max_rounds=0,
            ),
        )
        assert session["status"] == "complete", session.get("error")
        ranking_calls = [
            call
            for call in fake.calls
            if call["schema_name"] == "personalisation_ranking"
        ]
        assert len(ranking_calls) == 1
        prompt = ranking_calls[0]["system_prompt"] + ranking_calls[0]["user_prompt"]
        assert "Frozen baseline candidate set (authoritative" in prompt
        assert "option-1" in prompt and "option-4" in prompt

        frozen = session["objective_candidate_set"]
        assert frozen["policy"] == "ranking_only_never_add_remove_merge_replace"
        assert frozen["baseline_hash"]
        personalisation = session["report"]["personalisation"]
        assert personalisation["set_equal"] is True
        assert personalisation["baseline_option_ids"] == frozen["baseline_option_ids"]
        assert set(personalisation["after_option_ids"]) == set(
            frozen["baseline_option_ids"]
        )
        assert len(personalisation["after_option_ids"]) == len(
            frozen["baseline_option_ids"]
        )
        assert personalisation["after_option_ids"][0] == "option-2"
        assert personalisation["baseline_hash"] == frozen["baseline_hash"]
        assert personalisation["after_hash"] == frozen["baseline_hash"]
        assert personalisation["verified_preserved_count"] == 4
        assert personalisation["total"] == 4
        assert personalisation["restored_option_ids"] == ["option-3"]
        assert personalisation["removed_unknown_ids"] == ["ghost-99"]
        assert "option-1" in personalisation["removed_duplicate_ids"]
        labels = {
            item["id"]: item["label"] for item in personalisation["options"]
        }
        assert labels == {
            "option-1": "Run a two-week pilot",
            "option-2": "Keep a do-nothing comparator",
            "option-3": "Verify external claims",
            "option-4": "Publish decision criteria",
        }
        assert all(
            "MODEL_SUPPLIED" not in item["reason"]
            for item in personalisation["changes"]
        )
        assert all(
            "MODEL_SUPPLIED" not in item for item in personalisation["preserved"]
        )

        export = client.get(f"/api/sessions/{session['id']}/export?format=md")
        assert export.status_code == 200
        markdown = export.text
        assert "## Budget & Stop Record" in markdown
        assert "## Model Call Ledger" in markdown
        assert "## Before / After Personalisation" in markdown
        assert "Frozen objective candidate set" in markdown
        assert "Programmatic verification" in markdown
        assert "set equal `true`" in markdown
        assert "ghost-99" in markdown
        assert "## Identity Reveal" in markdown
        assert "### Anchored claims" in markdown


def test_demo_zero_lexical_overlap_uses_safe_preserved_fallback(
    client: TestClient,
) -> None:
    client.put(
        "/api/preferences",
        json={
            "mode": "personalised",
            "preferences": ["zzqv unmatched semantic-free token"],
            "background": [],
            "hard_constraints": [],
            "priorities": [],
            "current_stance": "",
            "consent_to_use": True,
        },
    )
    session = create_and_wait(
        client,
        _career_payload(
            personalization_mode="personalised",
            use_saved_context=True,
        ),
    )
    assert session["status"] == "complete", session.get("error")
    personalisation = session["report"]["personalisation"]
    assert personalisation["set_equal"] is True
    assert personalisation["changes"] == []
    assert len(personalisation["options"]) == 6
    assert personalisation["verified_preserved_count"] == 6
    assert "no evidence of preference overlap" in personalisation[
        "after_label"
    ].lower()
    assert "no clear lexical overlap" in personalisation["disclosure"].lower()


def test_runtime_identity_mask_public_artifact_blind_prompts_and_explicit_reveal(
    settings_factory: Any,
) -> None:
    fake = BlockingSchemaFake("bias_audit", max_supplemental_rounds=0)
    with _make_client(settings_factory, fake=fake, mark_connected=True) as client:
        created = client.post(
            "/api/sessions",
            json=_single_payload(
                mode="multi_model",
                model=None,
                max_rounds=0,
                question="Which pilot should a small community organisation launch first?",
            ),
        )
        assert created.status_code == 201
        session_id = created.json()["id"]
        try:
            assert fake.blocked.wait(5), "Bias audit never reached the provider"
            running = client.get(f"/api/sessions/{session_id}").json()
            assert running["status"] == "running"
            assert running["current_stage"] == "bias_audit"
            assert "_private_identity_map" not in running
            assert "_compare_revealed_at" not in running
            assert "identity_reveal" not in running

            artifact = running["public_review_artifact"]
            assert artifact
            assert [row["order"] for row in artifact] == list(
                range(1, len(artifact) + 1)
            )
            assert len({row["artifact_id"] for row in artifact}) == 1
            assert {row["round"] for row in artifact} == {1}
            assert len({row["created_at"] for row in artifact}) == 1
            assert all(
                row["anonymous_id"].startswith("Answer ") for row in artifact
            )

            non_chair = [
                expert
                for expert in running["experts"]
                if expert["id"] != "chair"
            ]
            names = [expert["name"] for expert in non_chair]
            expert_ids = [expert["id"] for expert in non_chair]
            brands = ["openai", "gpt-test-a", "gpt-test-b"]
            artifact_blob = json.dumps(artifact, ensure_ascii=False)
            _all_absent(artifact_blob, names + brands)
            _all_absent(
                artifact_blob,
                expert_ids,
                word_tokens=True,
            )

            assert running["model_comparison"]
            assert all(
                item["label"].startswith("Model probe ")
                for item in running["model_comparison"]
            )
            assert all(
                item["requested_provider"] is None
                and item["requested_model"] is None
                and item["provider"] == "masked_until_reveal"
                and item["model"] == "masked_until_reveal"
                and item["masked"] is True
                for item in running["model_comparison"]
            )
            assert running["provider_summary"].startswith("Real provider panel")
            assert running["cross_reviews"]
            assert all(
                review["reviewer_name"] == "Anonymous reviewer"
                and review["target_expert_id"] == review["target_label"]
                and review["masked"] is True
                for review in running["cross_reviews"]
            )
            assert {
                relation["from"] for relation in running["relations"]
            } <= {"chair", "anonymous-participant"}
            assert {
                relation["to"] for relation in running["relations"]
            } <= {"chair", "anonymous-participant"}

            outside_experts = copy.deepcopy(running)
            outside_experts.pop("experts", None)
            _all_absent(
                json.dumps(outside_experts, ensure_ascii=False),
                brands,
            )
            # The public experts panel retains assigned model metadata by design.
            assert all(
                expert["assigned_provider"] == "openai"
                and expert["assigned_model"] in {"gpt-test-a", "gpt-test-b"}
                for expert in non_chair
            )

            unfinished_export = client.get(
                f"/api/sessions/{session_id}/export?format=md"
            )
            assert unfinished_export.status_code == 200
            export_bytes = unfinished_export.text.encode("utf-8")
            assert "No completed report" in unfinished_export.text
            _all_absent(
                unfinished_export.text,
                brands + names,
            )
            assert b"_private_identity_map" not in export_bytes

            explicit = client.get(f"/api/sessions/{session_id}/compare-models")
            assert explicit.status_code == 200
            revealed = explicit.json()
            assert revealed["session_id"] == session_id
            assert revealed["status"] == "running"
            assert revealed["revealed_at"]
            assert revealed["identity_map"]
            assert set(revealed["identity_map"]) == {
                row["anonymous_id"] for row in artifact
            }
            assert all(
                item["label"] != "Model probe A"
                and item["requested_model"] in {"gpt-test-a", "gpt-test-b"}
                and item["masked"] is False
                for item in revealed["model_comparison"]
            )
            still_masked = client.get(f"/api/sessions/{session_id}").json()
            assert still_masked["model_comparison"][0]["masked"] is True
            assert still_masked["model_comparison"][0]["requested_model"] is None
        finally:
            fake.release.set()

        final = wait_for_session(client, session_id)
        assert final["status"] == "complete", final.get("error")
        assert "_private_identity_map" not in final
        assert final["identity_reveal"]["mapping"]
        assert final["report"]["identity_reveal"] == final["identity_reveal"]
        assert final["cross_reviews"][0]["reviewer_id"] != "anonymous-reviewer"

        prompt_calls = [
            call
            for call in fake.calls
            if call["schema_name"] in {"cross_review", "bias_audit"}
        ]
        assert len([c for c in prompt_calls if c["schema_name"] == "cross_review"]) == 4
        assert len([c for c in prompt_calls if c["schema_name"] == "bias_audit"]) == 1
        non_chair_final = [
            expert for expert in final["experts"] if expert["id"] != "chair"
        ]
        names = [expert["name"] for expert in non_chair_final]
        ids = [expert["id"] for expert in non_chair_final]
        for call in prompt_calls:
            combined = call["system_prompt"] + "\n" + call["user_prompt"]
            _all_absent(combined, ["openai", "gpt-test-a", "gpt-test-b"] + names)
            # The permanent reviewer's own generic role word (e.g. "The Explorer")
            # is expected; the actual lowercase expert id must not be passed.
            _all_absent(
                combined,
                ids,
                word_tokens=True,
                case_sensitive=True,
            )
            if call["schema_name"] == "bias_audit":
                assert "sycophancy" in combined
                assert "confirmation_bias" in combined
                assert "%" not in combined


def test_failed_cross_reviewers_and_empty_structured_output_degrade_truthfully(
    settings_factory: Any,
) -> None:
    empty = EmptyCrossReviewFake(max_supplemental_rounds=0)
    with _make_client(settings_factory, fake=empty, mark_connected=True) as client:
        session = create_and_wait(client, _single_payload(max_rounds=0))
        assert session["status"] == "partial", session.get("error")
        assert session["partial"] is True
        assert session["degraded"] is True
        assert session["cross_reviews"] == []
        assert session["stage_states"]["cross_review"] == "degraded"
        failed_reviewers = [
            expert
            for expert in session["experts"]
            if expert["archetype"] in {"explorer", "critic", "auditor", "outsider"}
            and expert["status"] == "error"
        ]
        assert len(failed_reviewers) == 4
        assert all(
            expert.get("error")
            and "cross-review output" in expert["error"].lower()
            for expert in failed_reviewers
        )
        assert "identity_reveal" in session["report"]
        assert session["stop_record"]["reason"] == "round_limit_zero"
        assert session["adaptive_decisions"][-1]["terminal"] is True

    empty_report = EmptySynthesisFake(max_supplemental_rounds=0)
    with _make_client(
        settings_factory, fake=empty_report, mark_connected=True
    ) as client:
        session = create_and_wait(client, _single_payload(max_rounds=0))
        assert session["status"] == "partial", session.get("error")
        assert session["partial"] is True
        assert "report" not in session
        assert session["stop_record"]["reason"] == "orchestration_error"
        assert session["adaptive_decisions"][-1]["decision"] == "finish"
        assert session["adaptive_decisions"][-1]["terminal"] is True
        assert any(
            expert.get("findings")
            for expert in session["experts"]
            if expert["id"] != "chair"
        )


def test_evidence_anchors_downgrade_untrusted_verification_and_reject_bad_claims() -> None:
    finding = normalize_finding(
        {
            "summary": "A claim with one self-reported verification and one trusted anchor.",
            "key_points": ["Separate evidence layers."],
            "evidence": [
                {
                    "type": "verified_fact",
                    "claim": "A journal article proves this.",
                    "basis": "Model memory.",
                    "source_label": "Imaginary Journal of Facts",
                    "verification_status": "verified",
                },
                {
                    "type": "verified_fact",
                    "claim": "The user asks for an evaluation.",
                    "basis": "Directly present in the prompt.",
                    "verification_status": "verified",
                    "anchor": {
                        "source_type": "user_input",
                        "source_id": "current_prompt",
                        "locator": "question",
                    },
                },
            ],
        },
        "test",
        trusted_sources={("user_input", "current_prompt")},
    )
    unverified, trusted = finding["evidence"]
    assert unverified["type"] == "unverified_claim"
    assert unverified["verification_status"] == "unverified"
    assert unverified["anchor"] is None
    assert unverified["self_reported"] is True
    assert unverified["anchor_rejected"] is True
    assert unverified["source_label"] == "Imaginary Journal of Facts"
    assert trusted["type"] == "verified_fact"
    assert trusted["verification_status"] == "verified"
    assert trusted["anchor"]["source_type"] == "user_input"

    target_text = json.dumps(
        {
            "summary": "A staged approach lowers reversal cost.",
            "key_points": ["Run a bounded pilot."],
        }
    )
    reviews = normalize_cross_reviews(
        {
            "reviews": [
                {
                    "label": "Answer A",
                    "stance": "challenge",
                    "summary": "The claim needs a comparator.",
                    "flags": [
                        {
                            "type": "missing_alternatives",
                            "target_claim": "A staged approach lowers reversal cost.",
                            "critique": "Name the comparator.",
                            "severity": "material",
                        },
                        {
                            "type": "weak_evidence",
                            "target_claim": "This sentence never appeared in the answer.",
                            "critique": "Fabricated anchor must fail.",
                            "severity": "material",
                        },
                    ],
                }
            ]
        },
        {"id": "critic", "name": "Reviewer", "archetype": "critic"},
        {
            "Answer A": {
                "target_expert_id": "domain-1",
                "target_text": target_text,
            }
        },
        1,
        "cr-test",
    )
    valid_flag, invalid_flag = reviews[0]["flags"]
    assert valid_flag["anchor_valid"] is True
    assert valid_flag["anchor_status"] == "matched"
    assert invalid_flag["anchor_valid"] is False
    assert invalid_flag["anchor_status"] == "unverified_target_claim"

    report = {
        "evidence_and_limitations": {
            "verified_facts": [
                "The user supplied the current task.",
                "An invisible external source proves the opposite.",
            ],
            "unverified_claims": [],
            "inferences": [],
            "value_judgements": [],
            "limitations": ["No retrieval."],
        }
    }
    applied = apply_report_epistemics(
        report,
        {
            "locale": "en",
            "mode": "single_model",
            "experts": [],
            "supplemental_rounds": [],
        },
    )
    assert applied["evidence_and_limitations"]["verified_facts"] == [
        "The user supplied the current task."
    ]
    assert "An invisible external source proves the opposite." in applied[
        "evidence_and_limitations"
    ]["unverified_claims"]
    assert all(
        item["anchor"]["source_type"] in {"user_input", "system_record", "retrieval"}
        for item in applied["claim_anchors"]
    )


def test_minority_rule_filters_invalid_authors_and_preserves_material_challenge() -> None:
    session = {
        "locale": "en",
        "experts": [
            {
                "id": "domain-1",
                "name": "Successful Expert",
                "status": "challenged",
                "findings": {
                    "evidence": [
                        {
                            "id": "ev-risk",
                            "type": "inference",
                            "claim": "A major risk is excluded by the majority framing.",
                            "basis": "Trade-off analysis.",
                        }
                    ]
                },
            },
            {
                "id": "domain-2",
                "name": "Failed Expert",
                "status": "error",
                "error": "Provider failure",
            },
            {"id": "chair", "name": "Chair", "archetype": "chair", "status": "complete"},
            {
                "id": "critic",
                "name": "Critic",
                "archetype": "critic",
                "status": "complete",
                "findings": {"evidence": []},
            },
        ],
        "cross_reviews": [
            {
                "id": "cr-valid-material",
                "reviewer_id": "critic",
                "target_expert_id": "domain-1",
                "target_label": "Answer A",
                "stance": "challenge",
                "summary": "The plan omits a do-nothing comparator.",
                "flags": [
                    {
                        "type": "missing_alternatives",
                        "target_claim": "A major risk is excluded",
                        "critique": "Add an explicit comparator and stop condition.",
                        "severity": "material",
                        "anchor_valid": True,
                    }
                ],
            },
            {
                "id": "cr-failed-reviewer",
                "reviewer_id": "domain-2",
                "target_expert_id": "domain-1",
                "stance": "challenge",
                "summary": "Must be filtered because reviewer failed.",
                "flags": [],
            },
        ],
    }
    report = {
        "agreement": [
            {"title": "Agreement", "expert_ids": ["domain-1", "domain-2", "chair"]}
        ],
        "disagreements": [
            {
                "title": "Disagreement",
                "positions": [
                    {"label": "Valid", "expert_ids": ["domain-1", "domain-2"]},
                    {"label": "Invalid", "expert_ids": ["chair"]},
                ],
            }
        ],
        "overlooked_alternatives": [
            {"title": "Alternative", "proposed_by": ["domain-2", "chair"]}
        ],
        "minority_opinions": [
            {
                "title": "Existing valid view",
                "expert_ids": ["critic"],
                "position": "A different reasoned caveat.",
                "why_retained": "Independent minority view.",
            },
            {
                "title": "Failed author view",
                "expert_ids": ["domain-2"],
                "position": "Must be removed.",
                "why_retained": "Invalid.",
            },
        ],
    }
    result = enforce_minority_rule(report, session, {"domain-1", "critic"})
    assert result["agreement"][0]["expert_ids"] == ["domain-1"]
    assert result["disagreements"][0]["positions"][0]["expert_ids"] == ["domain-1"]
    assert result["disagreements"][0]["positions"][1]["expert_ids"] == []
    assert result["overlooked_alternatives"][0]["proposed_by"] == []
    programmatic = [
        item
        for item in result["minority_opinions"]
        if item.get("provenance") == "programmatic_material_challenge"
    ]
    assert len(programmatic) == 1
    assert programmatic[0]["expert_ids"] == ["critic"]
    assert programmatic[0]["anchor"]["source_type"] == "cross_review"
    assert programmatic[0]["anchor"]["source_id"] == "cr-valid-material"
    assert all(
        "domain-2" not in item["expert_ids"] and "chair" not in item["expert_ids"]
        for item in result["minority_opinions"]
    )
    assert any(
        item.get("provenance") == "programmatic_grounded_evidence"
        and item["expert_ids"] == ["domain-1"]
        for item in result["minority_opinions"]
    )


def test_minority_rule_reintegrates_omitted_material_challenge_end_to_end(
    settings_factory: Any,
) -> None:
    fake = MinorityRuleFake(
        max_supplemental_rounds=0,
        fail_rules=[
            (
                "independent_finding",
                "Idris Young",
                "Simulated failure for the second domain expert.",
            )
        ],
    )
    with _make_client(settings_factory, fake=fake, mark_connected=True) as client:
        session = create_and_wait(client, _single_payload(max_rounds=0))
        assert session["status"] == "partial", session.get("error")
        report = session["report"]
        material = [
            item
            for item in report["minority_opinions"]
            if item.get("provenance") == "programmatic_material_challenge"
        ]
        assert material
        assert all(
            item["expert_ids"] != ["chair"]
            and "domain-2" not in item["expert_ids"]
            for item in material
        )
        assert all(
            "chair" not in item.get("expert_ids", [])
            and "domain-2" not in item.get("expert_ids", [])
            for item in report["agreement"]
        )


def test_adaptive_duplicate_requests_stop_before_repeating_work(
    settings_factory: Any,
) -> None:
    fake = DuplicateAdaptiveFake(max_supplemental_rounds=2)
    with _make_client(settings_factory, fake=fake, mark_connected=True) as client:
        session = create_and_wait(
            client,
            _single_payload(
                personalization_mode="zero_context",
                max_rounds=2,
            ),
        )
        assert session["status"] == "partial", session.get("error")
        assert session["partial"] is True
        assert session["degraded"] is True
        assert session["stop_record"]["reason"] == "duplicate_requests"
        assert session["stop_record"]["duplicate_requests"] >= 1
        assert session["stop_record"]["round"] == 1
        assert session["rounds_completed"] == 1
        assert session["adaptive_decisions"][-1]["decision"] == "finish"
        assert session["adaptive_decisions"][-1]["terminal"] is True
        assert session["adaptive_decisions"][-1]["stop_reason"] == "duplicate_requests"
        assert (
            len(
                [
                    call
                    for call in fake.calls
                    if call["schema_name"] == "supplemental_response"
                ]
            )
            == 1
        )


def test_adaptive_no_progress_stops_and_records_zero_evidence_gain(
    settings_factory: Any,
) -> None:
    fake = NoProgressFake(max_supplemental_rounds=2)
    with _make_client(settings_factory, fake=fake, mark_connected=True) as client:
        session = create_and_wait(
            client,
            _single_payload(
                personalization_mode="zero_context",
                max_rounds=2,
            ),
        )
        assert session["status"] == "partial", session.get("error")
        assert session["stop_record"]["reason"] == "no_progress"
        assert session["stop_record"]["evidence_gain"] == 0
        assert session["supplemental_rounds"][0]["evidence_gain"] == 0
        assert session["adaptive_decisions"][-1]["decision"] == "finish"
        assert session["adaptive_decisions"][-1]["terminal"] is True
        assert session["adaptive_decisions"][-1]["stop_reason"] == "no_progress"
        assert (
            len(
                [
                    call
                    for call in fake.calls
                    if call["schema_name"] == "supplemental_response"
                ]
            )
            == 1
        )


def test_session_budget_stops_before_overrun_with_terminal_finish(
    settings_factory: Any,
) -> None:
    fake = FakeOpenAIProvider(max_supplemental_rounds=0)
    with _make_client(settings_factory, fake=fake, mark_connected=True) as client:
        session = create_and_wait(
            client,
            _single_payload(
                max_rounds=1,
                budget={
                    "max_llm_calls": 5,
                    "max_total_tokens": 200000,
                    "max_estimated_cost_usd": 2.0,
                    "max_wall_seconds": 600,
                },
            ),
        )
        assert session["status"] in {"partial", "failed"}
        assert session["budget"]["limits"]["max_llm_calls"] == 5
        assert session["budget"]["used"]["llm_calls"] <= 5
        assert session["budget"]["used"]["llm_calls"] == len(fake.calls)
        assert session["budget"]["exhausted"] is True
        assert session["stop_record"]["reason"] == "budget_exhausted"
        assert session["stop_record"]["terminated_at"]
        assert session["stop_record"]["round"] >= 0
        assert session["adaptive_decisions"][-1]["decision"] == "finish"
        assert session["adaptive_decisions"][-1]["terminal"] is True
        assert session["adaptive_decisions"][-1]["stop_reason"] == "budget_exhausted"
        failed = [
            expert
            for expert in session["experts"]
            if expert["status"] == "error"
        ]
        assert failed
        assert all(not expert.get("findings") for expert in failed)
        if session["status"] == "partial":
            assert "report" not in session


def test_structured_output_normalizers_reject_empty_payloads() -> None:
    with pytest.raises(JSONParseError):
        normalize_finding({}, "x")
    with pytest.raises(JSONParseError):
        normalize_cross_reviews(
            {},
            {"id": "critic", "name": "Reviewer", "archetype": "critic"},
            {},
            1,
            "cr",
        )
    with pytest.raises(JSONParseError):
        normalize_bias_audit({})
    with pytest.raises(JSONParseError):
        normalize_adaptive({}, {"domain-1"})
    with pytest.raises(JSONParseError):
        normalize_report({}, "Question", {"domain-1"})
    with pytest.raises(JSONParseError):
        normalize_supplement_response({}, "supp")
    with pytest.raises(JSONParseError):
        normalize_model_probe({}, "probe")


def test_public_session_view_unit_mask_preserves_only_public_expert_assignment() -> None:
    session = {
        "id": "ses_mask",
        "title": "Generic question",
        "question": "Generic question",
        "status": "running",
        "is_demo": False,
        "provider_summary": "openai/gpt-test-a · openai/gpt-test-b · multi-model panel",
        "model_comparison": [
            {
                "id": "probe-1",
                "label": "openai / gpt-test-a",
                "provider": "openai",
                "model": "gpt-test-a",
                "requested_provider": "openai",
                "requested_model": "gpt-test-a",
                "actual_provider": "openai",
                "actual_model": "gpt-test-a",
                "raw_summary": "openai/gpt-test-a says hello.",
                "error": "openai failed gpt-test-a",
            }
        ],
        "model_calls": [
            {
                "stage": "independent_finding",
                "requested_provider": "openai",
                "requested_model": "gpt-test-a",
                "actual_provider": "openai",
                "actual_model": "gpt-test-a",
                "error": "openai/gpt-test-a network error",
            }
        ],
        "experts": [
            {
                "id": "domain-1",
                "name": "Maya Cohen",
                "assigned_provider": "openai",
                "assigned_model": "gpt-test-a",
                "requested_provider": "openai",
                "requested_model": "gpt-test-a",
                "fallback_from": "openai/gpt-test-a",
                "error": "openai/gpt-test-a error",
                "model_calls": [
                    {
                        "requested_provider": "openai",
                        "requested_model": "gpt-test-a",
                        "actual_provider": "openai",
                        "actual_model": "gpt-test-a",
                    }
                ],
            }
        ],
        "events": [
            {
                "message_en": "openai/gpt-test-a completed",
                "meta": {"model": "gpt-test-b"},
            }
        ],
        "relations": [
            {
                "id": "rel-cr-domain-1",
                "from": "domain-1",
                "to": "critic",
                "rationale": "openai review",
            }
        ],
        "cross_reviews": [
            {
                "id": "cr-domain-1",
                "reviewer_id": "critic",
                "reviewer_name": "The Critic",
                "target_expert_id": "domain-1",
                "target_label": "Answer A",
                "summary": "openai/gpt-test-a output",
            }
        ],
        "public_review_artifact": [
            {
                "anonymous_id": "Answer A",
                "order": 1,
                "response": {"summary": "openai/gpt-test-a output"},
            }
        ],
        "identity_reveal": {
            "mapping": {"Answer A": {"expert_name": "Maya Cohen", "model": "gpt-test-a"}}
        },
        "report": {
            "identity_reveal": {
                "mapping": {"Answer A": {"expert_name": "Maya Cohen"}}
            }
        },
        "_private_identity_map": {
            "Answer A": {
                "expert_id": "domain-1",
                "expert_name": "Maya Cohen",
                "provider": "openai",
                "model": "gpt-test-a",
            }
        },
    }
    masked = public_session_view(session)
    assert "_private_identity_map" not in masked
    assert "identity_reveal" not in masked
    assert "identity_reveal" not in masked["report"]
    assert masked["model_comparison"][0]["label"] == "Model probe A"
    assert masked["model_comparison"][0]["requested_provider"] is None
    assert masked["model_comparison"][0]["requested_model"] is None
    assert masked["model_comparison"][0]["provider"] == "masked_until_reveal"
    assert masked["model_comparison"][0]["model"] == "masked_until_reveal"
    assert masked["experts"][0]["assigned_provider"] == "openai"
    assert masked["experts"][0]["assigned_model"] == "gpt-test-a"
    assert masked["experts"][0]["requested_provider"] == "masked_until_reveal"
    assert masked["experts"][0]["requested_model"] == "masked_until_reveal"
    assert masked["experts"][0]["fallback_from"] is None
    assert masked["cross_reviews"][0]["id"] == "masked-review-1"
    assert masked["cross_reviews"][0]["reviewer_id"] == "anonymous-reviewer"
    assert masked["cross_reviews"][0]["target_expert_id"] == "Answer A"
    assert masked["relations"][0]["id"] == "masked-relation-1"
    assert masked["relations"][0]["from"] == "anonymous-participant"
    assert masked["relations"][0]["to"] == "anonymous-participant"
    outside = copy.deepcopy(masked)
    outside.pop("experts")
    _all_absent(json.dumps(outside, ensure_ascii=False), ["openai", "gpt-test-a"])


def test_public_session_view_does_not_relabel_manual_runs_as_real_provider_panel() -> None:
    session = {
        "id": "ses_manual_mask",
        "title": "Manual comparison",
        "question": "Compare two answers.",
        "status": "running",
        "mode": "manual",
        "is_demo": False,
        "provider_summary": "Manual import · openai / gpt-test automatic review",
        "model_comparison": [
            {
                "id": "manual-model-1",
                "label": "Pasted response 1",
                "provider": "manual",
                "model": "manual-import",
                "requested_provider": "manual",
                "requested_model": "manual-import",
                "is_demo": False,
            }
        ],
        "experts": [
            {
                "id": "manual-1",
                "name": "Pasted response 1",
                "kind": "manual",
                "assigned_provider": "manual",
                "assigned_model": "manual-import",
            }
        ],
    }

    masked = public_session_view(session)

    assert masked["model_comparison"][0]["provider"] == "manual"
    assert "Real provider panel" not in masked["provider_summary"]
    outside_experts = copy.deepcopy(masked)
    outside_experts.pop("experts")
    _all_absent(
        json.dumps(outside_experts, ensure_ascii=False),
        ["openai", "gpt-test"],
    )
