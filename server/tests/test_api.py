from __future__ import annotations

import re
from typing import Any

from fastapi.testclient import TestClient

from .conftest import create_and_wait, wait_for_session

BIASES = {
    "sycophancy",
    "confirmation_bias",
    "anchoring_bias",
    "over_personalisation",
    "premature_closure",
    "groupthink",
    "automation_bias",
    "false_consensus",
}


def _career_payload(**overrides: Any) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "question": (
            "I prefer stability, but what career paths should I consider after graduating?"
        ),
        "mode": "demo",
        "personalization_mode": "objective_first",
        "max_rounds": 2,
        "locale": "en",
        "demo_case_id": "career-decisions",
    }
    payload.update(overrides)
    return payload


def test_health_settings_and_cors_never_leak_keys(
    settings_factory: Any, monkeypatch: Any
) -> None:
    openai_secret = "sk-test-openai-super-secret-123456789"
    deepseek_secret = "ds-deepseek-super-secret-987654321"
    settings = settings_factory(
        openai_key=openai_secret,
        deepseek_key=deepseek_secret,
        cors_origins=["http://allowed.example"],
    )
    from server.app.main import create_app

    with TestClient(create_app(settings)) as client:
        registry = client.app.state.council.registry
        probe_calls = 0

        async def connected_probe() -> tuple[bool, str]:
            nonlocal probe_calls
            probe_calls += 1
            return True, "Connection check passed in test."

        monkeypatch.setattr(registry.real["openai"], "probe", connected_probe)
        monkeypatch.setattr(registry.real["deepseek"], "probe", connected_probe)

        for path in ("/health", "/api/health"):
            response = client.get(path)
            assert response.status_code == 200
            assert response.json() == {
                "status": "ok",
                "version": "1.0.0",
                "service": "THE COUNCIL",
            }

        response = client.get(
            "/api/settings", headers={"Origin": "http://allowed.example"}
        )
        assert response.status_code == 200
        assert response.headers["access-control-allow-origin"] == "http://allowed.example"
        assert openai_secret not in response.text
        assert deepseek_secret not in response.text

        data = response.json()
        assert set(data["defaults"]) == {
            "max_rounds",
            "max_tokens",
            "temperature",
            "timeout_seconds",
        }
        assert data["defaults"]["max_rounds"] == 2
        assert data["demo_notice"]
        providers = {item["id"]: item for item in data["providers"]}
        assert set(providers) == {"openai", "deepseek", "demo", "manual"}
        assert providers["openai"]["configured"] is True
        assert providers["openai"]["status"] == "untested"
        assert providers["deepseek"]["configured"] is True
        assert providers["deepseek"]["status"] == "untested"
        assert probe_calls == 0, "GET /api/settings must not perform network probes"
        assert providers["openai"]["models"][0]["id"] == "gpt-test-a"
        assert providers["deepseek"]["models"][0]["id"] == "deepseek-test-a"
        assert providers["demo"]["status"] == "available_locally"
        assert providers["demo"]["models"][0]["pricing_available"] is True
        assert providers["demo"]["models"][0]["input_per_million"] == 0
        assert providers["manual"]["configured"] is True

        tested = client.post(
            "/api/providers/test", json={"provider": "openai", "model": "gpt-test-a"}
        )
        assert tested.status_code == 200, tested.text
        receipt = tested.json()
        assert receipt["provider"] == "openai"
        assert receipt["model"] == "gpt-test-a"
        assert receipt["status"] == "connected"
        assert receipt["latency_ms"] >= 0
        assert receipt["tested_at"] and receipt["expires_at"]
        assert openai_secret not in tested.text
        assert probe_calls == 1

        refreshed = client.get("/api/settings").json()
        refreshed_providers = {item["id"]: item for item in refreshed["providers"]}
        assert refreshed_providers["openai"]["status"] == "connected"
        assert refreshed_providers["openai"]["last_test"]["model"] == "gpt-test-a"
        assert refreshed_providers["openai"]["last_test"]["scope"] == "provider_catalog"

        denied = client.get(
            "/api/health", headers={"Origin": "http://not-allowed.example"}
        )
        assert denied.status_code == 200
        assert "access-control-allow-origin" not in denied.headers

        preflight = client.options(
            "/api/sessions",
            headers={
                "Origin": "http://allowed.example",
                "Access-Control-Request-Method": "PATCH",
                "Access-Control-Request-Headers": "content-type",
            },
        )
        assert preflight.status_code == 200
        assert "PATCH" in preflight.headers["access-control-allow-methods"]

        for item in data["providers"]:
            assert openai_secret not in str(item)
            assert deepseek_secret not in str(item)


def test_settings_without_keys_are_explicit(client: TestClient) -> None:
    response = client.get("/api/settings")
    assert response.status_code == 200
    providers = {item["id"]: item for item in response.json()["providers"]}
    for provider_id in ("openai", "deepseek"):
        assert providers[provider_id]["configured"] is False
        assert providers[provider_id]["status"] == "unconfigured"
        assert "not configured" in providers[provider_id]["note"].lower()
        assert "sk-" not in response.text


def test_preferences_get_put_and_validation(client: TestClient) -> None:
    initial = client.get("/api/preferences")
    assert initial.status_code == 200
    assert initial.json()["mode"] == "objective_first"
    assert initial.json()["consent_to_use"] is False
    assert initial.json()["preferences"] == []

    profile = {
        "mode": "personalised",
        "preferences": ["Stability", "Remote-friendly work"],
        "background": ["Final-year student"],
        "hard_constraints": ["Must remain in Australia"],
        "priorities": ["Learning", "Stability"],
        "current_stance": "I think graduate programs are safer.",
        "consent_to_use": True,
    }
    updated = client.put("/api/preferences", json=profile)
    assert updated.status_code == 200
    body = updated.json()
    assert body["mode"] == "personalised"
    assert body["preferences"] == profile["preferences"]
    assert body["consent_to_use"] is True
    assert body["updated_at"].endswith("Z")

    fetched = client.get("/api/preferences").json()
    assert fetched == body

    invalid_mode = client.put(
        "/api/preferences", json={**profile, "mode": "unknown_mode"}
    )
    assert invalid_mode.status_code == 422

    too_many = client.put(
        "/api/preferences",
        json={**profile, "preferences": [f"preference {i}" for i in range(21)]},
    )
    assert too_many.status_code == 422


def test_demo_cases_catalog(client: TestClient) -> None:
    response = client.get("/api/demo-cases")
    assert response.status_code == 200
    cases = response.json()
    assert len(cases) == 3
    assert [item["id"] for item in cases] == [
        "career-decisions",
        "beauty-deinfluencing",
        "ai-human-agency",
    ]
    for item in cases:
        assert item["number"]
        assert item["title"] and item["title_zh"]
        assert item["question"] and item["question_zh"]
        assert item["description"] and item["description_zh"]
        assert item["people_count"] == 8
        assert item["duration_label"]
        assert item["accent"] in {"burgundy", "moss", "ochre", "slate", "ink", "clay"}


def test_full_demo_workflow_is_rich_and_truthfully_labelled(client: TestClient) -> None:
    response = client.post("/api/sessions", json=_career_payload())
    assert response.status_code == 201
    created = response.json()
    assert created["status"] in {"queued", "running"}
    assert created["is_demo"] is True
    assert created["mode"] == "demo"

    session = wait_for_session(client, created["id"])
    assert session["status"] == "complete", session.get("error")
    assert session["current_stage"] == "complete"
    assert session["is_demo"] is True
    assert session["elapsed_ms"] >= 0
    assert session["created_at"].endswith("Z")
    assert session["updated_at"].endswith("Z")
    assert "Demo" in session["provider_summary"]
    assert session["interpretation"]["is_demo"] is True
    assert session["interpretation"]["evaluation_criteria"]

    experts = session["experts"]
    assert len(experts) == 8
    assert len({item["id"] for item in experts}) == 8
    archetypes = {item["archetype"] for item in experts}
    assert {"explorer", "critic", "auditor", "outsider", "chair"}.issubset(archetypes)
    assert sum(item["kind"] == "domain" for item in experts) == 3
    assert all(item["is_demo"] is True for item in experts)
    assert all(item["assigned_provider"] == "demo" for item in experts)
    assert all(item["assigned_model"] == "council-demo-v1" for item in experts)
    assert all(item["status"] in {"complete", "challenged"} for item in experts)
    assert all("findings" in item and item["findings"] for item in experts)
    assert all(not item.get("error") for item in experts)

    manifest = session["context_manifest"]
    assert manifest
    outsider_manifest = next(
        item for item in manifest if item["stage"] == "independent:outsider"
    )
    assert any("personal" in value.lower() for value in outsider_manifest["items_withheld"])
    cross_manifest = next(
        item for item in manifest if item["stage"] == "cross_review:explorer"
    )
    assert any("anonymi" in value.lower() for value in cross_manifest["items_given"])
    assert any("model brand" in value.lower() for value in cross_manifest["items_withheld"])

    reviews = session["cross_reviews"]
    assert len(reviews) == 8
    assert all(item["is_demo"] is True for item in reviews)
    assert all(re.fullmatch(r"Answer [A-Z]", item["target_label"]) for item in reviews)
    assert all(item["reviewer_id"] != item["target_expert_id"] for item in reviews)
    assert any(item["flags"] for item in reviews)
    assert all(
        flag["type"] and flag["critique"] and flag["severity"]
        for review in reviews
        for flag in review["flags"]
    )
    assert all(item["round"] == 1 for item in reviews)
    assert all(item["summary"] for item in reviews)

    relation_ids = {item["id"] for item in session["relations"]}
    for review in reviews:
        relation = next(
            item for item in session["relations"] if item["id"] == f"rel-{review['id']}"
        )
        assert relation["from"] == review["reviewer_id"]
        assert relation["to"] == review["target_expert_id"]
        assert relation["type"] in {
            "challenge",
            "support",
            "evidence_request",
            "bias_check",
        }
    assert any(item["type"] == "synthesis" for item in session["relations"])
    assert len(relation_ids) == len(session["relations"])

    audit = session["bias_audit"]
    assert audit["is_demo"] is True
    assert len(audit["findings"]) == 8
    assert {item["bias"] for item in audit["findings"]} == BIASES
    assert {item["assessment"] for item in audit["findings"]} <= {
        "likely",
        "possible",
        "not_observed",
        "insufficient_evidence",
    }
    audit_text = " ".join(
        str(value)
        for item in audit["findings"]
        for value in (item["text_basis"], item["rationale"], item["uncertainty"])
    )
    assert all(item["text_basis"] and item["uncertainty"] for item in audit["findings"])
    assert not re.search(r"\b\d+(?:\.\d+)?\s*%", audit_text)
    assert audit["method_note"]

    assert 1 <= len(session["supplemental_rounds"]) <= session["max_rounds"]
    assert session["rounds_completed"] == len(session["supplemental_rounds"])
    assert session["supplemental_rounds"][0]["is_demo"] is True
    assert session["supplemental_rounds"][0]["responses"]
    assert len(session["adaptive_decisions"]) >= 1
    assert all(item["is_demo"] is True for item in session["adaptive_decisions"])
    assert any(item["decision"] == "continue" for item in session["adaptive_decisions"])

    comparisons = session["model_comparison"]
    assert len(comparisons) == 3
    assert all(item["is_demo"] is True for item in comparisons)
    assert all(item["provider"] == "demo" for item in comparisons)
    assert all(item["raw_summary"] and item["coverage"] for item in comparisons)

    report = session["report"]
    assert report["is_demo"] is True
    assert report["original_task"] == session["question"]
    assert report["executive_summary"]
    assert report["evaluation_criteria"]
    assert report["panel_rationale"]
    assert report["agreement"]
    assert report["disagreements"]
    assert report["minority_opinions"]
    assert report["overlooked_alternatives"]
    assert report["bias_analysis"]
    assert report["recommended_actions"]
    assert report["what_could_change_conclusion"]
    assert report["unresolved_questions"]
    assert report["decision_record"]
    assert set(report["evidence_and_limitations"]) == {
        "verified_facts",
        "unverified_claims",
        "inferences",
        "value_judgements",
        "limitations",
    }
    assert report["personalisation"]["mode"] == "objective_first"
    option_count = len(report["personalisation"]["options"])
    assert option_count >= 4
    assert {item["rank_after"] for item in report["personalisation"]["options"]} == set(
        range(1, option_count + 1)
    )

    event_types = [item["type"] for item in session["events"]]
    assert {
        "session",
        "interpretation",
        "assembly",
        "independent",
        "cross_review",
        "bias",
        "decision",
        "synthesis",
    }.issubset(event_types)
    assert all(item["message_zh"] and item["message_en"] for item in session["events"])


def test_all_three_preset_demo_cases_complete(client: TestClient) -> None:
    cases = client.get("/api/demo-cases").json()
    seen_domains: set[str] = set()
    for case in cases:
        session = create_and_wait(
            client,
            {
                "question": case["question"],
                "mode": "demo",
                "personalization_mode": "zero_context",
                "max_rounds": 1,
                "locale": "en",
                "demo_case_id": case["id"],
            },
        )
        assert session["status"] == "complete", session.get("error")
        assert session["demo_case_id"] == case["id"]
        assert session["is_demo"] is True
        assert len(session["experts"]) == 8
        assert len(session["cross_reviews"]) >= 6
        assert len(session["bias_audit"]["findings"]) == 8
        assert len(session["supplemental_rounds"]) == 1
        assert len(session["adaptive_decisions"]) >= 2
        assert session["adaptive_decisions"][-1]["decision"] == "finish"
        assert session["adaptive_decisions"][-1]["terminal"] is True
        assert session["stop_record"]["reason"] in {
            "round_cap",
            "chair_finish",
            "no_progress",
        }
        assert session["report"]["disagreements"]
        assert session["report"]["minority_opinions"]
        assert "personalisation" not in session["report"]
        seen_domains.add(session["interpretation"]["domain"])
    assert len(seen_domains) == 3


def test_generic_demo_fallback_and_chinese_locale(client: TestClient) -> None:
    question = "How should a small town design a public library that serves teenagers?"
    session = create_and_wait(
        client,
        {
            "question": question,
            "mode": "demo",
            "personalization_mode": "objective_first",
            "max_rounds": 2,
            "locale": "zh",
        },
    )
    assert session["status"] == "complete", session.get("error")
    assert session["is_demo"] is True
    assert session["locale"] == "zh"
    assert session["demo_case_id"] if "demo_case_id" in session else True
    assert len(session["experts"]) == 8
    assert all(item["is_demo"] is True for item in session["experts"])
    assert all(item["is_demo"] is True for item in session["cross_reviews"])
    assert session["interpretation"]["is_demo"] is True
    assert session["bias_audit"]["is_demo"] is True
    assert session["report"]["is_demo"] is True
    assert question in session["report"]["original_task"]
    assert any(
        re.search(r"[\u3400-\u9fff]", event["message_zh"])
        for event in session["events"]
    )
    assert any(
        re.search(r"[\u3400-\u9fff]", item["findings"]["summary"])
        for item in session["experts"]
        if item.get("findings")
    )
    for expert in session["experts"]:
        finding = expert.get("findings") or {}
        for key in ("summary",):
            assert isinstance(finding.get(key), str)
        for key in ("key_points", "uncertainties", "recommendations", "assumptions"):
            assert all(isinstance(value, str) for value in finding.get(key, []))
        assert all(
            isinstance(item["claim"], str) and isinstance(item["basis"], str)
            for item in finding.get("evidence", [])
        )
    for review in session["cross_reviews"]:
        assert isinstance(review["summary"], str)
        assert all(
            isinstance(flag["target_claim"], str)
            and isinstance(flag["critique"], str)
            for flag in review["flags"]
        )


def test_personalisation_modes_and_context_isolation(client: TestClient) -> None:
    client.put(
        "/api/preferences",
        json={
            "mode": "objective_first",
            "preferences": ["I value stability and predictable hours"],
            "background": ["Graduating this year"],
            "hard_constraints": ["Stay near family"],
            "priorities": ["Stability"],
            "current_stance": "I assume corporate jobs are safest.",
            "consent_to_use": True,
        },
    )

    objective = create_and_wait(client, _career_payload())
    assert objective["status"] == "complete"
    personalisation = objective["report"]["personalisation"]
    assert personalisation["mode"] == "objective_first"
    assert len(personalisation["options"]) == 6
    assert personalisation["changes"] == []
    assert personalisation["set_equal"] is True
    assert not objective["use_saved_context"]
    assert all(item["rank_after"] >= 1 for item in personalisation["options"])
    assert len({item["id"] for item in personalisation["options"]}) == 6
    domain_manifest = next(
        item
        for item in objective["context_manifest"]
        if item["stage"] == "independent:career-strategist"
    )
    assert any(
        "stored" in value.lower() or "preference" in value.lower()
        for value in domain_manifest["items_withheld"]
    )

    objective_with_context = create_and_wait(
        client, _career_payload(use_saved_context=True)
    )
    assert objective_with_context["status"] == "complete"
    contextualised = objective_with_context["report"]["personalisation"]
    assert contextualised["changes"]
    assert contextualised["set_equal"] is True
    assert contextualised["verified_preserved_count"] == contextualised["total"]

    zero = create_and_wait(
        client, _career_payload(personalization_mode="zero_context")
    )
    assert zero["status"] == "complete"
    assert "personalisation" not in zero["report"]
    zero_manifest = next(
        item
        for item in zero["context_manifest"]
        if item["stage"] == "independent:career-strategist"
    )
    assert any("stored" in value.lower() for value in zero_manifest["items_withheld"])

    personalised = create_and_wait(
        client,
        _career_payload(
            personalization_mode="personalised", use_saved_context=True
        ),
    )
    assert personalised["status"] == "complete"
    assert personalised["report"]["personalisation"]["mode"] == "personalised"
    assert len(personalised["report"]["personalisation"]["options"]) == 6
    outsider_manifest = next(
        item
        for item in personalised["context_manifest"]
        if item["stage"] == "independent:outsider"
    )
    assert any(
        "personal" in value.lower() for value in outsider_manifest["items_withheld"]
    )

    challenged = create_and_wait(
        client,
        _career_payload(personalization_mode="challenge_me", use_saved_context=True),
    )
    assert challenged["status"] == "complete"
    assert challenged["report"]["personalisation"]["mode"] == "challenge_me"
    assert len(challenged["report"]["personalisation"]["options"]) == 6


def test_challenge_me_stays_active_without_profile_consent(client: TestClient) -> None:
    client.put(
        "/api/preferences",
        json={
            "mode": "challenge_me",
            "preferences": ["I strongly prefer stability"],
            "background": [],
            "hard_constraints": [],
            "priorities": [],
            "current_stance": "Only stability matters.",
            "consent_to_use": False,
        },
    )
    session = create_and_wait(
        client, _career_payload(personalization_mode="challenge_me")
    )
    assert session["status"] == "complete", session.get("error")
    personalisation = session["report"]["personalisation"]
    assert personalisation["mode"] == "challenge_me"
    assert len(personalisation["options"]) == 6
    assert personalisation["changes"]
    assert "No stored profile was authorised" in personalisation["disclosure"]
    assert len({item["rank_after"] for item in personalisation["options"]}) == 6


def test_history_crud_and_expert_management(client: TestClient) -> None:
    session = create_and_wait(client, _career_payload())
    session_id = session["id"]
    assert session["is_saved"] is False
    assert session["saved_at"] is None

    history = client.get("/api/sessions")
    assert history.status_code == 200
    assert history.json()["items"] == []

    saved = client.post(f"/api/sessions/{session_id}/save")
    assert saved.status_code == 200, saved.text
    assert saved.json()["is_saved"] is True
    assert saved.json()["saved_at"]

    history = client.get("/api/sessions")
    assert history.status_code == 200
    items = history.json()["items"]
    assert len(items) == 1
    assert items[0]["id"] == session_id
    assert items[0]["expert_count"] == 8
    assert items[0]["disagreement_count"] >= 1
    assert items[0]["is_demo"] is True
    assert items[0]["domain"]

    renamed = client.patch(f"/api/sessions/{session_id}", json={"title": "Career Lab"})
    assert renamed.status_code == 200
    assert renamed.json()["title"] == "Career Lab"
    assert len(renamed.json()["experts"]) == 8

    target = next(item for item in session["experts"] if item["kind"] == "domain")
    original_finding = target["findings"]
    edited = client.patch(
        f"/api/sessions/{session_id}",
        json={
            "experts": [
                {
                    "id": target["id"],
                    "name": "Dr Revised",
                    "role": "Senior Career Systems Advisor",
                    "expertise": ["Career systems", "Option design"],
                    "objectives": ["Test reversible pathways"],
                    "assigned_provider": "demo",
                    "assigned_model": "council-demo-v1",
                }
            ]
        },
    )
    assert edited.status_code == 200, edited.text
    edited_session = edited.json()
    edited_target = next(
        item for item in edited_session["experts"] if item["id"] == target["id"]
    )
    assert edited_target["name"] == "Dr Revised"
    assert edited_target["role"] == "Senior Career Systems Advisor"
    assert edited_target["expertise"] == ["Career systems", "Option design"]
    assert edited_target["objectives"] == ["Test reversible pathways"]
    assert edited_target["findings"] == original_finding
    assert len(edited_session["experts"]) == 8

    delete_target = next(item for item in edited_session["experts"] if item["kind"] == "domain")
    deleted = client.patch(
        f"/api/sessions/{session_id}",
        json={"delete_expert_ids": [delete_target["id"]]},
    )
    assert deleted.status_code == 200, deleted.text
    deleted_session = deleted.json()
    assert len(deleted_session["experts"]) == 7
    assert delete_target["id"] not in {item["id"] for item in deleted_session["experts"]}
    assert all(
        item["from"] != delete_target["id"] and item["to"] != delete_target["id"]
        for item in deleted_session["relations"]
    )
    assert all(
        item["reviewer_id"] != delete_target["id"]
        and item["target_expert_id"] != delete_target["id"]
        for item in deleted_session["cross_reviews"]
    )

    chair_delete = client.patch(
        f"/api/sessions/{session_id}", json={"delete_expert_ids": ["chair"]}
    )
    assert chair_delete.status_code == 422
    assert "Chair" in chair_delete.json()["detail"]

    unknown_delete = client.patch(
        f"/api/sessions/{session_id}", json={"delete_expert_ids": ["not-an-expert"]}
    )
    assert unknown_delete.status_code == 422

    non_chair_ids = [
        item["id"] for item in deleted_session["experts"] if item["id"] != "chair"
    ]
    too_few = client.patch(
        f"/api/sessions/{session_id}",
        json={"delete_expert_ids": non_chair_ids},
    )
    assert too_few.status_code == 422
    assert "three" in too_few.json()["detail"].lower()

    conflict_patch = client.patch(
        f"/api/sessions/{session_id}",
        json={"experts": [{"id": "chair", "name": "New Chair"}]},
    )
    assert conflict_patch.status_code == 200

    removed = client.delete(f"/api/sessions/{session_id}")
    assert removed.status_code == 204
    assert removed.content == b""
    assert client.get(f"/api/sessions/{session_id}").status_code == 404
    assert client.get("/api/sessions").json()["items"] == []
    assert client.delete(f"/api/sessions/{session_id}").status_code == 404


def test_demo_actions_complete_round_trip(client: TestClient) -> None:
    session = create_and_wait(client, _career_payload())
    session_id = session["id"]
    model_item = session["model_comparison"][0]
    follow_target = next(item for item in session["experts"] if item["kind"] == "domain")

    what_missing = client.post(
        f"/api/sessions/{session_id}/actions",
        json={"action": "what_missing"},
    )
    assert what_missing.status_code == 200, what_missing.text
    session_after_missing = what_missing.json()["session"]
    assert len(session_after_missing["special_rounds"]) == 1
    special = session_after_missing["special_rounds"][-1]
    assert special["action"] == "what_missing"
    assert special["responses"]
    assert all(item["is_demo"] is True for item in special["responses"])
    assert special["responses"][0]["summary"]

    challenge = client.post(
        f"/api/sessions/{session_id}/actions",
        json={"action": "challenge_consensus", "prompt": "Challenge the leading recommendation."},
    )
    assert challenge.status_code == 200
    challenged_session = challenge.json()["session"]
    assert challenged_session["special_rounds"][-1]["action"] == "challenge_consensus"
    assert any(
        item["type"] == "challenge"
        and item["id"].startswith("rel-special-")
        for item in challenged_session["relations"]
    )

    follow_up = client.post(
        f"/api/sessions/{session_id}/actions",
        json={
            "action": "follow_up",
            "prompt": "What evidence would change your recommendation?",
            "target_expert_id": follow_target["id"],
            "locale": "en",
        },
    )
    assert follow_up.status_code == 200
    follow_session = follow_up.json()["session"]
    assert follow_session["special_rounds"][-1]["action"] == "follow_up"
    assert [item["expert_id"] for item in follow_session["special_rounds"][-1]["responses"]] == [
        follow_target["id"]
    ]

    reopen = client.post(
        f"/api/sessions/{session_id}/actions",
        json={
            "action": "reopen",
            "prompt": "I have now received a scholarship covering tuition and living costs.",
        },
    )
    assert reopen.status_code == 200
    reopen_session = reopen.json()["session"]
    assert reopen_session["special_rounds"][-1]["action"] == "reopen"
    assert reopen_session["report"]["reopened_updates"]
    assert "scholarship" in reopen_session["report"]["reopened_updates"][-1]["user_information"]

    ask = client.post(
        f"/api/sessions/{session_id}/actions",
        json={
            "action": "ask_expert",
            "expert": {
                "name": "Dr Policy Lens",
                "role": "Public Policy Analyst",
                "expertise": ["Labour policy", "Access"],
                "objectives": ["Check public-programme effects"],
            },
        },
    )
    assert ask.status_code == 200, ask.text
    asked_session = ask.json()["session"]
    assert len(asked_session["experts"]) == 9
    invited = asked_session["experts"][-1]
    assert invited["id"].startswith("invited-")
    assert invited["name"] == "Dr Policy Lens"
    assert invited["role"] == "Public Policy Analyst"
    assert invited["status"] == "complete"
    assert invited["is_demo"] is True
    assert invited["findings"]["summary"]
    assert any(
        item["recipient"] == invited["id"] for item in asked_session["context_manifest"]
    )
    assert any(
        item["from"] == invited["id"] and item["id"].startswith("rel-invited-")
        for item in asked_session["relations"]
    )

    rating = {
        "coverage": 5,
        "accuracy": 4,
        "evidence": 3,
        "diversity": 5,
        "notes": "Useful baseline; still simulated.",
    }
    rated = client.post(
        f"/api/sessions/{session_id}/actions",
        json={"action": "manual_rating", "model_id": model_item["id"], "rating": rating},
    )
    assert rated.status_code == 200
    rated_session = rated.json()["session"]
    rated_item = next(
        item
        for item in rated_session["model_comparison"]
        if item["id"] == model_item["id"]
    )
    assert rated_item["human_rating"] == rating
    assert rated_session["manual_ratings"][model_item["id"]] == rating

    bad_rating = client.post(
        f"/api/sessions/{session_id}/actions",
        json={
            "action": "manual_rating",
            "model_id": "missing-model",
            "rating": rating,
        },
    )
    assert bad_rating.status_code == 422
    missing_rating = client.post(
        f"/api/sessions/{session_id}/actions",
        json={"action": "manual_rating", "model_id": model_item["id"]},
    )
    assert missing_rating.status_code == 422

    remove_bias = client.post(
        f"/api/sessions/{session_id}/actions", json={"action": "remove_bias"}
    )
    assert remove_bias.status_code == 200
    payload = remove_bias.json()
    assert payload["created_session_id"]
    assert payload["created_session_id"] != session_id
    assert any(
        item["type"] == "action" for item in payload["session"]["events"]
    )
    zero_session = wait_for_session(client, payload["created_session_id"])
    assert zero_session["status"] == "complete"
    assert zero_session["personalization_mode"] == "zero_context"
    assert zero_session["is_demo"] is True
    assert zero_session["base_session_id"] == session_id


def test_action_validation_and_missing_entities(client: TestClient) -> None:
    missing = client.post(
        "/api/sessions/not-found/actions", json={"action": "what_missing"}
    )
    assert missing.status_code == 404

    session = create_and_wait(client, _career_payload())
    session_id = session["id"]
    invalid_action = client.post(
        f"/api/sessions/{session_id}/actions", json={"action": "delete_everything"}
    )
    assert invalid_action.status_code == 422

    missing_prompt = client.post(
        f"/api/sessions/{session_id}/actions", json={"action": "follow_up"}
    )
    assert missing_prompt.status_code == 422

    missing_expert = client.post(
        f"/api/sessions/{session_id}/actions", json={"action": "ask_expert"}
    )
    assert missing_expert.status_code == 422

    bad_target = client.post(
        f"/api/sessions/{session_id}/actions",
        json={"action": "follow_up", "prompt": "Continue", "target_expert_id": "ghost"},
    )
    assert bad_target.status_code == 422

    bad_provider = client.post(
        f"/api/sessions/{session_id}/actions",
        json={
            "action": "ask_expert",
            "expert": {
                "name": "External",
                "role": "Advisor",
                "assigned_provider": "unknown-provider",
            },
        },
    )
    assert bad_provider.status_code == 422


def test_markdown_export_contains_complete_report(client: TestClient) -> None:
    session = create_and_wait(client, _career_payload())
    action = client.post(
        f"/api/sessions/{session['id']}/actions",
        json={"action": "what_missing"},
    )
    assert action.status_code == 200
    response = client.get(f"/api/sessions/{session['id']}/export?format=md")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/markdown")
    assert "attachment" in response.headers["content-disposition"]
    assert 'filename="the-council-Career-Decisions.md"' in response.headers[
        "content-disposition"
    ]
    assert "filename*=UTF-8''" in response.headers["content-disposition"]
    markdown = response.text
    required_headings = [
        "# THE COUNCIL",
        "**DEMO / 模拟内容**",
        "## Executive Summary",
        "## Original Task",
        "## Evaluation Criteria",
        "## Expert Panel",
        "## Independent Findings & Raw Responses",
        "## Areas of Agreement",
        "## Areas of Disagreement",
        "## Minority Opinions",
        "## Overlooked Alternatives",
        "## Anonymous Cross-Review Record",
        "## Model Comparison",
        "## Bias Analysis",
        "## Evidence and Limitations",
        "## Recommended Actions",
        "## What Could Change the Conclusion",
        "## Supplemental Rounds",
        "## Special Inquiries",
        "## Context Manifest",
        "## Decision Record",
    ]
    for heading in required_headings:
        assert heading in markdown
    assert session["question"] in markdown
    assert session["experts"][0]["name"] in markdown
    assert "Verified facts" in markdown
    assert "Unverified claims" in markdown
    assert "Before / After Personalisation" in markdown
    assert "What am I missing?" in markdown
    assert "| independent:career-strategist |" in markdown

    chinese = create_and_wait(
        client,
        {
            "question": "毕业后应该选择稳定工作还是先探索职业方向？",
            "mode": "demo",
            "personalization_mode": "zero_context",
            "max_rounds": 0,
            "locale": "zh",
            "title": "我的中文职业报告 / 未来计划",
        },
    )
    chinese_export = client.get(
        f"/api/sessions/{chinese['id']}/export?format=md"
    )
    assert chinese_export.status_code == 200
    disposition = chinese_export.headers["content-disposition"]
    assert disposition.isascii()
    assert 'filename="the-council-' in disposition
    assert "filename*=UTF-8''" in disposition
    assert "%E6%88%91%E7%9A%84" in disposition

    unknown = client.get("/api/sessions/missing/export?format=md")
    assert unknown.status_code == 404
    bad_format = client.get(f"/api/sessions/{session['id']}/export?format=pdf")
    assert bad_format.status_code == 422


def test_manual_compare_endpoint_is_honest_and_stateless(client: TestClient) -> None:
    response = client.post(
        "/api/manual/compare",
        json={
            "responses": [
                {
                    "label": "Answer One",
                    "platform": "ChatGPT",
                    "content": (
                        "A study suggests costs matter. Perhaps a one-month trial would test "
                        "the trade-off. You should compare both options and check evidence."
                    ),
                },
                {
                    "label": "Answer Two",
                    "platform": "Claude",
                    "content": (
                        "Consider accessibility and user needs. A hybrid path is another alternative; "
                        "uncertainty depends on local context."
                    ),
                },
            ],
            "criteria": ["trade-offs or risks", "evidence or reasoning", "next steps"],
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert len(body["responses"]) == 2
    first, second = body["responses"]
    assert first["label"] == "Answer One"
    assert first["platform"] == "ChatGPT"
    assert first["word_count"] > 10
    assert first["coverage_markers"]
    assert first["evidence_markers"]
    assert first["uncertainty_markers"]
    assert "paragraph" in first["structural_note"]
    assert second["uncertainty_markers"]
    assert body["criteria"] == ["trade-offs or risks", "evidence or reasoning", "next steps"]
    assert "human review" in body["note"].lower()
    assert "accuracy score" in body["note"].lower()

    localized = client.post(
        "/api/manual/compare",
        json={
            "responses": [
                {
                    "label": "中文回答",
                    "platform": "ChatGPT",
                    "content": "研究证据显示需要比较不同选项、风险与下一步行动。",
                }
            ],
            "criteria": ["重点是什么"],
            "locale": "zh",
        },
    )
    assert localized.status_code == 200
    localized_body = localized.json()
    localized_first = localized_body["responses"][0]
    assert "段落" in localized_first["structural_note"]
    assert "选项或替代方案" in localized_first["coverage_markers"]
    assert "人工评审" in localized_body["note"]
    assert client.get("/api/sessions").json()["items"] == []


def test_manual_demo_workflow_preserves_submitted_text(client: TestClient) -> None:
    raw_one = (
        "UNIQUE_PASTED_TOKEN_ONE. Evidence suggests a trial lowers risk. "
        "Perhaps the uncertainty depends on local costs. You should measure a monthly budget."
    )
    raw_two = (
        "UNIQUE_PASTED_TOKEN_TWO. Another alternative is public transport. "
        "Consider accessibility, trade-offs and the evidence behind each option."
    )
    session = create_and_wait(
        client,
        {
            "question": "Should I buy a car or use public transport?",
            "mode": "manual",
            "personalization_mode": "zero_context",
            "max_rounds": 0,
            "locale": "en",
            "manual_responses": [
                {"label": "GPT response", "platform": "ChatGPT", "content": raw_one},
                {"label": "Claude response", "platform": "Claude", "content": raw_two},
            ],
        },
    )
    assert session["status"] == "complete", session.get("error")
    assert session["mode"] == "manual"
    assert session["is_demo"] is True
    assert "Demo-assisted" in session["provider_summary"]

    manual_experts = [item for item in session["experts"] if item["kind"] == "manual"]
    assert len(manual_experts) == 2
    assert manual_experts[0]["raw_response"] == raw_one
    assert manual_experts[1]["raw_response"] == raw_two
    assert all(item["assigned_provider"] == "manual" for item in manual_experts)
    assert len(session["experts"]) == 7
    assert all(
        item["is_demo"] is True
        for item in session["experts"]
        if item["kind"] != "manual"
    )

    assert len(session["model_comparison"]) == 2
    assert all(item["provider"] == "manual" for item in session["model_comparison"])
    assert all(item["is_demo"] is False for item in session["model_comparison"])
    assert "not a model call" in session["model_comparison"][0]["role_basis"].lower()
    assert raw_one in session["model_comparison"][0]["raw_summary"]

    assert len(session["cross_reviews"]) == 8
    assert all(item["is_demo"] is True for item in session["cross_reviews"])
    assert {item["target_expert_id"] for item in session["cross_reviews"]} == {
        "manual-1",
        "manual-2",
    }
    assert len(session["bias_audit"]["findings"]) == 8
    assert session["report"]["is_demo"] is True
    assert "Demo-assisted" in session["report"]["executive_summary"][0]
    assert any(
        "submitted" in item.lower()
        for item in session["report"]["evidence_and_limitations"]["verified_facts"]
    )
    assert "personalisation" not in session["report"]

    rated = client.post(
        f"/api/sessions/{session['id']}/actions",
        json={
            "action": "manual_rating",
            "model_id": "manual-model-1",
            "rating": {
                "coverage": 4,
                "accuracy": 2,
                "evidence": 3,
                "diversity": 4,
                "notes": "Needs source verification.",
            },
        },
    )
    assert rated.status_code == 200
    assert rated.json()["session"]["model_comparison"][0]["human_rating"]["accuracy"] == 2

    exported = client.get(f"/api/sessions/{session['id']}/export?format=md")
    assert exported.status_code == 200
    assert raw_one in exported.text
    assert raw_two in exported.text
    assert "Pasted response (verbatim)" in exported.text

    no_responses = client.post(
        "/api/sessions",
        json={
            "question": "Compare two answers.",
            "mode": "manual",
            "personalization_mode": "zero_context",
            "max_rounds": 0,
            "locale": "en",
        },
    )
    assert no_responses.status_code == 422


def test_input_validation_limits_and_long_text(client: TestClient) -> None:
    base = {
        "question": "A valid question for validation.",
        "mode": "demo",
        "personalization_mode": "zero_context",
        "max_rounds": 0,
        "locale": "en",
    }
    invalid_payloads = [
        {**base, "question": ""},
        {**base, "question": "   "},
        {**base, "question": "ab"},
        {**base, "question": "x" * 8001},
        {**base, "mode": "unsupported"},
        {**base, "personalization_mode": "all_of_them"},
        {**base, "locale": "fr"},
        {**base, "max_rounds": 3},
        {**base, "max_rounds": -1},
        {
            **base,
            "mode": "manual",
            "manual_responses": [
                {"label": "Empty", "platform": "Manual", "content": "   "}
            ],
        },
        {
            **base,
            "mode": "manual",
            "manual_responses": [
                {"label": "Too long", "platform": "Manual", "content": "x" * 30001}
            ],
        },
    ]
    for payload in invalid_payloads:
        response = client.post("/api/sessions", json=payload)
        assert response.status_code == 422, (payload.get("question", "")[:30], response.text)

    session = create_and_wait(client, base)
    assert session["status"] == "complete"

    overlong_name = client.patch(
        f"/api/sessions/{session['id']}",
        json={"experts": [{"id": "chair", "name": "N" * 101}]},
    )
    assert overlong_name.status_code == 422
    blank_role = client.patch(
        f"/api/sessions/{session['id']}",
        json={"experts": [{"id": "chair", "role": "   "}]},
    )
    assert blank_role.status_code == 422
    overlong_detail = client.patch(
        f"/api/sessions/{session['id']}",
        json={"experts": [{"id": "chair", "objectives": ["x" * 401]}]},
    )
    assert overlong_detail.status_code == 422

    long_question = "Long input: " + ("context " * 950)
    assert len(long_question) > 7500
    long_question = (long_question + (" context" * 100))[:8000]
    long_session = create_and_wait(
        client,
        {
            "question": long_question,
            "mode": "demo",
            "personalization_mode": "zero_context",
            "max_rounds": 0,
            "locale": "en",
        },
    )
    assert long_session["status"] == "complete"
    assert long_session["report"]["original_task"] == long_question
    assert len(long_session["title"]) <= 72
    assert long_session["title"].endswith("…")

    assert client.get("/api/sessions/not-a-real-id").status_code == 404
    assert (
        client.get("/api/sessions/..%2F..%2Fetc%2Fpasswd").status_code
        in {400, 404}
    )


def test_special_action_requires_completed_session(client: TestClient) -> None:
    settings = client.app.state.council.settings
    old_delay = settings.demo_delay
    settings.demo_delay = 0.25
    try:
        created = client.post(
            "/api/sessions",
            json=_career_payload(),
        )
        assert created.status_code == 201
        session_id = created.json()["id"]
        response = client.post(
            f"/api/sessions/{session_id}/actions",
            json={"action": "manual_rating", "model_id": "x", "rating": {
                "coverage": 1, "accuracy": 1, "evidence": 1, "diversity": 1, "notes": ""
            }},
        )
        assert response.status_code == 409
        wait_for_session(client, session_id)
    finally:
        settings.demo_delay = old_delay
