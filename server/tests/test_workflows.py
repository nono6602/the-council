from __future__ import annotations

import json
from typing import Any

from fastapi.testclient import TestClient

from .conftest import create_and_wait
from .fakes import FakeOpenAIProvider, attach_fake_provider


def _real_client(
    settings_factory: Any,
    fake: FakeOpenAIProvider,
    **settings_overrides: Any,
) -> TestClient:
    from server.app.main import create_app

    settings = settings_factory(
        openai_key="fake-openai-key-for-tests",
        openai_models=["gpt-test-a", "gpt-test-b"],
        **settings_overrides,
    )
    client = TestClient(create_app(settings))
    attach_fake_provider(client, fake)
    return client


def _single_payload(**overrides: Any) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "question": "Which pilot should a small community organisation launch first?",
        "mode": "single_model",
        "personalization_mode": "objective_first",
        "max_rounds": 1,
        "locale": "en",
        "provider": "openai",
        "model": "gpt-test-a",
    }
    payload.update(overrides)
    return payload


def test_real_single_model_workflow_context_isolation_and_repair(
    settings_factory: Any,
) -> None:
    preference_token = "PREFERENCE_TOKEN_ALPHA_918"
    fake = FakeOpenAIProvider(
        max_supplemental_rounds=1, repair_once={"task_interpretation"}
    )
    with _real_client(settings_factory, fake) as client:
        client.put(
            "/api/preferences",
            json={
                "mode": "objective_first",
                "preferences": [f"Protect {preference_token}"],
                "background": ["Local community volunteer"],
                "hard_constraints": ["Budget must remain under 1000"],
                "priorities": ["Reversibility"],
                "current_stance": "",
                "consent_to_use": True,
            },
        )
        session = create_and_wait(
            client,
            _single_payload(max_rounds=2, use_saved_context=True),
        )

        assert session["status"] == "complete", session.get("error")
        assert session["mode"] == "single_model"
        assert session["is_demo"] is False
        assert session["is_demo"] is False
        assert "gpt-test-a" in session["provider_summary"]
        assert "single-model multi-agent" in session["provider_summary"]
        assert session["report"]["is_demo"] is False
        assert session["bias_audit"]["is_demo"] is False
        assert all(item["is_demo"] is False for item in session["experts"])
        assert all(item["assigned_provider"] == "openai" for item in session["experts"])
        assert all(item["findings"] for item in session["experts"])
        assert all(item["context_received"] for item in session["experts"] if item["id"] != "chair")
        assert any(item.get("estimated_cost") is not None for item in session["experts"])
        assert all(item.get("usage") for item in session["experts"])

        assert len(session["cross_reviews"]) == 8
        assert len(session["cross_reviews"][0]["id"]) > 0
        assert all(item["is_demo"] is False for item in session["cross_reviews"])
        assert all(
            item["target_label"].startswith("Answer ")
            for item in session["cross_reviews"]
        )
        assert len(session["bias_audit"]["findings"]) == 8
        assert len(session["supplemental_rounds"]) == 1
        assert session["rounds_completed"] == 1
        assert len(session["adaptive_decisions"]) == 2
        assert session["adaptive_decisions"][0]["decision"] == "request_followup"
        assert session["adaptive_decisions"][1]["decision"] == "finish"
        assert session["adaptive_decisions"][0]["requests"]
        assert session["model_comparison"] == []

        personalisation = session["report"]["personalisation"]
        assert personalisation["mode"] == "objective_first"
        assert len(personalisation["options"]) == 4
        assert {item["rank_after"] for item in personalisation["options"]} == {1, 2, 3, 4}
        assert {item["id"] for item in personalisation["options"]} == {
            "option-1",
            "option-2",
            "option-3",
            "option-4",
        }
        assert personalisation["changes"]

        task_calls = [
            item for item in fake.calls if item["schema_name"] == "task_interpretation"
        ]
        assert len(task_calls) == 2
        assert "not valid JSON" in task_calls[1]["user_prompt"]

        for call in fake.calls:
            schema = call["schema_name"]
            combined = call["system_prompt"] + "\n" + call["user_prompt"]
            if schema in {
                "task_interpretation",
                "expert_assembly",
                "independent_finding",
                "cross_review",
                "bias_audit",
                "adaptive_decision",
                "supplemental_response",
                "final_synthesis",
            }:
                assert preference_token not in combined, (
                    f"Stored preference leaked into {schema}"
                )
            if schema == "personalisation_ranking":
                assert preference_token in combined

        intent_manifest = next(
            item
            for item in session["context_manifest"]
            if item["stage"] == "independent:domain-1"
        )
        assert any(
            "stored profile" in value.lower()
            for value in intent_manifest["items_withheld"]
        )
        assert any(
            item["stage"] == "personalisation_ranking"
            for item in session["context_manifest"]
        )
        assert any(
            item["type"] == "decision" for item in session["events"]
        )


def test_real_multi_model_fair_probe_and_bounded_two_rounds(
    settings_factory: Any,
) -> None:
    fake = FakeOpenAIProvider(max_supplemental_rounds=2)
    with _real_client(settings_factory, fake) as client:
        session = create_and_wait(
            client,
            {
                "question": "Should our team adopt a four-day work week?",
                "mode": "multi_model",
                "personalization_mode": "zero_context",
                "max_rounds": 2,
                "locale": "en",
            },
        )
        assert session["status"] == "complete", session.get("error")
        assert session["mode"] == "multi_model"
        assert session["is_demo"] is False
        assert "multi-model panel" in session["provider_summary"]
        assert "gpt-test-a" in session["provider_summary"]
        assert "gpt-test-b" in session["provider_summary"]
        assert {item["assigned_model"] for item in session["experts"]} == {
            "gpt-test-a",
            "gpt-test-b",
        }

        probe_calls = [
            item for item in fake.calls if item["schema_name"] == "model_probe"
        ]
        assert len(probe_calls) == 2
        assert {item["model"] for item in probe_calls} == {
            "gpt-test-a",
            "gpt-test-b",
        }
        assert probe_calls[0]["system_prompt"] == probe_calls[1]["system_prompt"]
        assert probe_calls[0]["user_prompt"] == probe_calls[1]["user_prompt"]
        assert probe_calls[0]["max_tokens"] == probe_calls[1]["max_tokens"]

        comparisons = session["model_comparison"]
        assert len(comparisons) == 2
        assert {item["model"] for item in comparisons} == {
            "gpt-test-a",
            "gpt-test-b",
        }
        assert all(item["provider"] == "openai" for item in comparisons)
        assert all("identical role, prompt and criteria" in item["role_basis"].lower() for item in comparisons)
        assert all("baseline" in item["raw_summary"].lower() for item in comparisons)
        assert all(item["response_time_ms"] >= 1 for item in comparisons)
        assert all(item["is_demo"] is False for item in comparisons)

        assert len(session["supplemental_rounds"]) == 2
        assert session["rounds_completed"] == 2
        assert [item["round"] for item in session["supplemental_rounds"]] == [1, 2]
        assert all(item["responses"] for item in session["supplemental_rounds"])
        decisions = session["adaptive_decisions"]
        assert decisions[-1]["decision"] == "finish"
        assert decisions[-1]["terminal"] is True
        assert all(
            item["decision"] == "request_followup" for item in decisions[:-1]
        )
        assert session["stop_record"]["reason"] == "round_cap"
        assert session["stop_record"]["round"] == 2
        adaptive_calls = [
            item for item in fake.calls if item["schema_name"] == "adaptive_decision"
        ]
        assert len(adaptive_calls) == 2
        assert "maximum supplemental rounds allowed by the user = 2" in adaptive_calls[0]["user_prompt"]
        assert "supplemental round is 2" in adaptive_calls[1]["user_prompt"]
        assert len([item for item in fake.calls if item["schema_name"] == "supplemental_response"]) == 2
        supplemental_calls = [
            item for item in fake.calls if item["schema_name"] == "supplemental_response"
        ]
        assert '"prior_supplemental_rounds": []' in supplemental_calls[0]["user_prompt"]
        assert '"id": "supp-1"' in supplemental_calls[1]["user_prompt"]

        cross_calls = [
            item for item in fake.calls if item["schema_name"] == "cross_review"
        ]
        assert len(cross_calls) == 4
        for call in cross_calls:
            prompt = call["system_prompt"] + "\n" + call["user_prompt"]
            assert "gpt-test-a" not in prompt
            assert "gpt-test-b" not in prompt
            assert any(
                f"Answer {letter}" in call["user_prompt"] for letter in "ABCDEFG"
            )
        relation_types = {item["type"] for item in session["relations"]}
        assert "challenge" in relation_types
        assert "evidence_request" in relation_types
        assert "synthesis" in relation_types


def test_real_zero_rounds_and_real_special_actions(settings_factory: Any) -> None:
    fake = FakeOpenAIProvider(max_supplemental_rounds=2)
    with _real_client(settings_factory, fake) as client:
        session = create_and_wait(
            client, _single_payload(max_rounds=0, personalization_mode="zero_context")
        )
        assert session["status"] == "complete", session.get("error")
        assert session["adaptive_decisions"][0]["decision"] == "finish"
        assert session["adaptive_decisions"][0]["round"] == 0
        assert session["supplemental_rounds"] == []
        assert not any(
            item["schema_name"] == "adaptive_decision" for item in fake.calls
        )

        follow = client.post(
            f"/api/sessions/{session['id']}/actions",
            json={
                "action": "follow_up",
                "prompt": "What would falsify this recommendation?",
                "target_expert_id": "domain-1",
            },
        )
        assert follow.status_code == 200, follow.text
        follow_session = follow.json()["session"]
        special = follow_session["special_rounds"][-1]
        assert special["action"] == "follow_up"
        assert special["responses"][0]["expert_id"] == "domain-1"
        assert special["responses"][0]["is_demo"] is False
        assert special["responses"][0]["summary"]
        assert not special["responses"][0].get("is_demo", False)

        ask = client.post(
            f"/api/sessions/{session['id']}/actions",
            json={
                "action": "ask_expert",
                "expert": {
                    "name": "Nadia Field",
                    "role": "Implementation Economist",
                    "expertise": ["Cost-benefit analysis"],
                    "objectives": ["Estimate implementation burden"],
                    "assigned_provider": "openai",
                    "assigned_model": "gpt-test-a",
                },
            },
        )
        assert ask.status_code == 200, ask.text
        asked_session = ask.json()["session"]
        invited = asked_session["experts"][-1]
        assert invited["id"].startswith("invited-")
        assert invited["status"] == "complete"
        assert invited["is_demo"] is False
        assert invited["assigned_provider"] == "openai"
        assert invited["findings"] is not None

        missing = client.post(
            f"/api/sessions/{session['id']}/actions",
            json={"action": "what_missing"},
        )
        assert missing.status_code == 200
        assert missing.json()["session"]["special_rounds"][-1]["action"] == "what_missing"

        challenge = client.post(
            f"/api/sessions/{session['id']}/actions",
            json={"action": "challenge_consensus"},
        )
        assert challenge.status_code == 200
        assert (
            challenge.json()["session"]["special_rounds"][-1]["action"]
            == "challenge_consensus"
        )

        before = len(fake.calls)
        challenge_session = create_and_wait(
            client,
            _single_payload(
                max_rounds=0, personalization_mode="challenge_me"
            ),
        )
        assert challenge_session["status"] == "complete", challenge_session.get(
            "error"
        )
        challenge_calls = fake.calls[before:]
        interpretation = next(
            item
            for item in challenge_calls
            if item["schema_name"] == "task_interpretation"
        )
        assert "Challenge Me:" in interpretation["user_prompt"]
        independent_calls = [
            item
            for item in challenge_calls
            if item["schema_name"] == "independent_finding"
        ]
        assert len(independent_calls) == 7
        assert all(
            "Challenge Me directive:" in item["user_prompt"]
            for item in independent_calls
        )


def test_chair_can_add_an_expert_and_execute_their_analysis(
    settings_factory: Any,
) -> None:
    fake = FakeOpenAIProvider(
        max_supplemental_rounds=0, add_expert_rounds={1}
    )
    with _real_client(settings_factory, fake) as client:
        session = create_and_wait(client, _single_payload(max_rounds=1))
        assert session["status"] == "complete", session.get("error")
        assert len(session["experts"]) == 9
        added = next(
            item for item in session["experts"] if item["id"] == "chair-added-1"
        )
        assert added["name"] == "Ari Okafor"
        assert added["role"] == "Implementation Feasibility Specialist"
        assert added["status"] == "challenged"
        assert "findings" not in added or added.get("findings") is None
        supplemental = session["supplemental_rounds"][0]
        response_ids = {item["expert_id"] for item in supplemental["responses"]}
        assert "chair-added-1" in response_ids
        added_response = next(
            item
            for item in supplemental["responses"]
            if item["expert_id"] == "chair-added-1"
        )
        assert added_response["summary"]
        assert session["adaptive_decisions"][0]["decision"] == "add_expert"
        assert session["adaptive_decisions"][0]["requests"][0][
            "target_expert_id"
        ] == "chair-added-1"


def test_real_manual_auto_review_sends_full_pasted_text_anonymously(
    settings_factory: Any,
) -> None:
    fake = FakeOpenAIProvider(max_supplemental_rounds=0)
    raw_one = "RAW_MANUAL_TOKEN_ALPHA. Evidence suggests option one is cheaper."
    raw_two = "RAW_MANUAL_TOKEN_BETA. Another alternative may protect accessibility."
    with _real_client(settings_factory, fake) as client:
        session = create_and_wait(
            client,
            {
                "question": "Which transport option should the student choose?",
                "mode": "manual",
                "personalization_mode": "zero_context",
                "max_rounds": 0,
                "locale": "en",
                "provider": "openai",
                "model": "gpt-test-a",
                "manual_responses": [
                    {
                        "label": "Platform response A",
                        "platform": "ChatGPT",
                        "content": raw_one,
                    },
                    {
                        "label": "Platform response B",
                        "platform": "Gemini",
                        "content": raw_two,
                    },
                ],
            },
        )
        assert session["status"] == "complete", session.get("error")
        assert session["mode"] == "manual"
        assert session["is_demo"] is False
        assert "openai / gpt-test-a automatic review" in session["provider_summary"]
        assert session["report"]["is_demo"] is False

        manual_experts = [item for item in session["experts"] if item["kind"] == "manual"]
        assert [item["raw_response"] for item in manual_experts] == [raw_one, raw_two]
        assert all(item["is_demo"] is False for item in manual_experts)
        assert len(session["model_comparison"]) == 2
        assert all(
            item["role_basis"].startswith("User-submitted text")
            for item in session["model_comparison"]
        )

        cross_calls = [
            item for item in fake.calls if item["schema_name"] == "cross_review"
        ]
        assert len(cross_calls) == 4
        for call in cross_calls:
            assert raw_one in call["user_prompt"]
            assert raw_two in call["user_prompt"]
            assert "ChatGPT" not in call["user_prompt"]
            assert "Gemini" not in call["user_prompt"]
            assert "openai" not in call["user_prompt"].lower()
            assert "gpt-test-a" not in call["user_prompt"]
        assert len(session["cross_reviews"]) == 8
        assert all(item["is_demo"] is False for item in session["cross_reviews"])
        assert all(
            item["target_expert_id"] in {"manual-1", "manual-2"}
            for item in session["cross_reviews"]
        )
        assert session["adaptive_decisions"][0]["decision"] == "finish"
        assert session["supplemental_rounds"] == []
        synthesis_calls = [
            item for item in fake.calls if item["schema_name"] == "final_synthesis"
        ]
        assert len(synthesis_calls) == 1
        manual_rule = synthesis_calls[0]["system_prompt"].lower()
        assert "kind is 'manual'" in manual_rule
        assert "never call them model calls" in manual_rule

        rating = client.post(
            f"/api/sessions/{session['id']}/actions",
            json={
                "action": "manual_rating",
                "model_id": "manual-model-1",
                "rating": {
                    "coverage": 3,
                    "accuracy": 2,
                    "evidence": 4,
                    "diversity": 3,
                    "notes": "Claim-level verification still required.",
                },
            },
        )
        assert rating.status_code == 200
        saved = rating.json()["session"]
        assert saved["manual_ratings"]["manual-model-1"]["evidence"] == 4
        assert saved["model_comparison"][0]["human_rating"]["accuracy"] == 2


def test_real_one_expert_failure_is_recorded_and_session_continues(
    settings_factory: Any,
) -> None:
    fake = FakeOpenAIProvider(
        max_supplemental_rounds=0,
        fail_rules=[
            (
                "independent_finding",
                "Maya Cohen",
                "Simulated upstream outage for Maya Cohen",
            )
        ],
    )
    with _real_client(settings_factory, fake) as client:
        session = create_and_wait(client, _single_payload(max_rounds=0))
        assert session["status"] == "partial", session.get("error")
        assert session["partial"] is True
        assert session["degraded"] is True
        failed = next(item for item in session["experts"] if item["id"] == "domain-1")
        assert failed["name"] == "Maya Cohen"
        assert failed["status"] == "error"
        assert "Simulated upstream outage" in failed["error"]
        assert "findings" not in failed
        assert all(
            item["findings"]
            for item in session["experts"]
            if item["id"] != "domain-1"
        )
        assert any(
            item["type"] == "error" and item.get("actor_id") == "domain-1"
            for item in session["events"]
        )
        assert all(
            review["target_expert_id"] != "domain-1"
            for review in session["cross_reviews"]
        )
        assert session["report"]
        assert any(
            "failure" in item.lower() or "failed" in item.lower()
            for item in session["report"]["decision_record"]
        )


def test_multi_model_primary_failure_falls_back_truthfully(
    settings_factory: Any,
) -> None:
    fake = FakeOpenAIProvider(
        max_supplemental_rounds=0, fail_models={"gpt-test-a"}
    )
    with _real_client(settings_factory, fake) as client:
        session = create_and_wait(
            client,
            {
                "question": "Should the library extend weekend opening hours?",
                "mode": "multi_model",
                "personalization_mode": "zero_context",
                "max_rounds": 0,
                "locale": "en",
            },
        )
        assert session["status"] == "partial", session.get("error")
        assert session["partial"] is True
        assert session["degraded"] is True
        assert session["is_demo"] is False
        assert session["report"]
        assert {item["requested_model"] for item in session["experts"]} == {
            "gpt-test-a",
            "gpt-test-b",
        }
        fallback_experts = [
            item for item in session["experts"] if item["fallback_from"]
        ]
        assert fallback_experts
        assert all(
            item["requested_model"] == "gpt-test-a"
            and item["assigned_model"] == "gpt-test-b"
            and item["fallback_from"] == "openai/gpt-test-a"
            for item in fallback_experts
        )
        assert session["fallback_from"] == "openai/gpt-test-a"
        assert any(
            call["status"] == "ok"
            and call["fallback_from"] == "openai/gpt-test-a"
            and call["requested_model"] == "gpt-test-a"
            and call["actual_model"] == "gpt-test-b"
            for call in session["model_calls"]
        )
        assert any(
            item["type"] == "error"
            and "gpt-test-a" in item["message_en"]
            and "failed" in item["message_en"].lower()
            for item in session["events"]
        )
        assert any(
            "fallback" in item["message_en"].lower()
            for item in session["events"]
        )
        assert len(session["model_comparison"]) == 2
        probes = {item["requested_model"]: item for item in session["model_comparison"]}
        assert probes["gpt-test-a"]["status"] == "failed"
        assert probes["gpt-test-a"]["error"]
        assert probes["gpt-test-b"]["status"] == "complete"
        assert any(
            item["type"] == "error"
            and "Fair model probe" in item["message_en"]
            for item in session["events"]
        )


def test_all_independent_failures_fail_the_session_without_fabrication(
    settings_factory: Any,
) -> None:
    fake = FakeOpenAIProvider(always_fail={"independent_finding"})
    with _real_client(settings_factory, fake) as client:
        session = create_and_wait(client, _single_payload(max_rounds=1))
        assert session["status"] == "failed"
        assert session["current_stage"] == "failed"
        assert "All independent expert calls failed" in session["error"]
        assert "report" not in session
        assert len(session["experts"]) == 8
        assert all(item["status"] == "error" for item in session["experts"])
        assert all(not item.get("findings") for item in session["experts"])
        assert any(event["type"] == "error" for event in session["events"])


def test_provider_auth_failure_redacts_key_and_fails_truthfully(
    settings_factory: Any,
) -> None:
    secret = "sk-test-workflow-secret-987654321"
    fake = FakeOpenAIProvider(
        fail_rules=[
            (
                "task_interpretation",
                "",
                f"Authentication failed for bearer {secret}",
            )
        ]
    )
    with _real_client(settings_factory, fake) as client:
        created = client.post("/api/sessions", json=_single_payload())
        created.raise_for_status()
        session_id = created.json()["id"]
        from .conftest import wait_for_session

        session = wait_for_session(client, session_id)
        assert session["status"] == "failed"
        assert session["current_stage"] == "failed"
        assert "Task interpretation failed" in session["error"]
        assert "[redacted]" in session["error"]
        assert secret not in json.dumps(session)
        assert session["is_demo"] is False
        assert "report" not in session
        assert session["experts"][0]["status"] == "error"

