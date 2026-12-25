from __future__ import annotations

import copy
import json
import re
from typing import Any, Callable

from server.app.providers import JSONParseError, ProviderError, ProviderResult

BIASES = [
    "sycophancy",
    "confirmation_bias",
    "anchoring_bias",
    "over_personalisation",
    "premature_closure",
    "groupthink",
    "automation_bias",
    "false_consensus",
]


class FakeOpenAIProvider:
    """Deterministic OpenAI-compatible response generator for orchestration tests."""

    def __init__(
        self,
        provider_id: str = "openai",
        *,
        max_supplemental_rounds: int = 1,
        fail_rules: list[tuple[str, str, str]] | None = None,
        fail_models: set[str] | None = None,
        always_fail: set[str] | None = None,
        repair_once: set[str] | None = None,
        add_expert_rounds: set[int] | None = None,
    ) -> None:
        self.provider_id = provider_id
        self.max_supplemental_rounds = max_supplemental_rounds
        self.fail_rules = fail_rules or []
        self.fail_models = fail_models or set()
        self.always_fail = always_fail or set()
        self.repair_once = set(repair_once or set())
        self.add_expert_rounds = set(add_expert_rounds or set())
        self.calls: list[dict[str, Any]] = []
        self._repaired: set[str] = set()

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
        selected_model = model or "gpt-test-a"
        call = {
            "provider": self.provider_id,
            "model": selected_model,
            "schema_name": schema_name,
            "system_prompt": system_prompt,
            "user_prompt": user_prompt,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        self.calls.append(call)

        if schema_name in self.always_fail or selected_model in self.fail_models:
            raise ProviderError(
                f"Simulated {self.provider_id} failure for {schema_name} on {selected_model}"
            )
        for rule_schema, substring, message in self.fail_rules:
            if rule_schema == schema_name and substring.lower() in (
                system_prompt + "\n" + user_prompt
            ).lower():
                raise ProviderError(message)
        if schema_name in self.repair_once and schema_name not in self._repaired:
            self._repaired.add(schema_name)
            raise JSONParseError("Simulated malformed provider JSON")

        data = self._response(schema_name, selected_model, system_prompt, user_prompt)
        return ProviderResult(
            data=data,
            raw_text=json.dumps(data, ensure_ascii=False),
            latency_ms=4 + len(self.calls) % 5,
            usage={
                "prompt_tokens": 120,
                "completion_tokens": 180,
                "total_tokens": 300,
            },
            provider=self.provider_id,
            model=selected_model,
            estimated_cost=0.00012,
            currency="USD",
        )

    def _response(
        self,
        schema_name: str,
        model: str,
        system_prompt: str,
        user_prompt: str,
    ) -> dict[str, Any]:
        if schema_name == "task_interpretation":
            return {
                "summary": "A comparative decision task with explicit uncertainty and value trade-offs.",
                "task_type": "Decision evaluation",
                "domain": "Interdisciplinary strategy",
                "complexity": "medium",
                "goals": ["Clarify the options", "Test assumptions and trade-offs"],
                "explicit_requirements": ["Answer the current question only"],
                "hard_constraints": ["No external retrieval tool is available"],
                "soft_preferences": ["Prefer reversible next steps"],
                "hidden_assumptions": ["The current prompt is complete"],
                "missing_information": ["Which outcome matters most to the user"],
                "evaluation_criteria": [
                    "Coverage of live alternatives",
                    "Evidence quality and uncertainty",
                    "Reversibility and human agency",
                ],
            }
        if schema_name == "expert_assembly":
            return {
                "panel_rationale": "Three complementary roles cover options, evidence and human context.",
                "domain_experts": [
                    {
                        "name": "Maya Cohen",
                        "role": "Options Architect",
                        "expertise": ["Decision design", "Reversibility"],
                        "objectives": ["Map alternatives", "Test option trade-offs"],
                        "archetype": "options_architect",
                        "selection_reason": "Prevents premature closure around one choice.",
                    },
                    {
                        "name": "Idris Young",
                        "role": "Evidence Methodologist",
                        "expertise": ["Research methods", "Uncertainty"],
                        "objectives": ["Audit claims", "Define tests"],
                        "archetype": "methodologist",
                        "selection_reason": "Separates evidence from inference.",
                    },
                    {
                        "name": "Leila Ahmed",
                        "role": "Human Context Specialist",
                        "expertise": ["Behaviour", "Equity"],
                        "objectives": ["Map stakeholders", "Check implementation"],
                        "archetype": "human_context",
                        "selection_reason": "Examines feasibility and affected people.",
                    },
                ],
            }
        if schema_name in {"independent_finding", "invited_expert_finding"}:
            role_line = re.search(r"Current role: (.*?) —", system_prompt)
            role = role_line.group(1) if role_line else "Expert"
            return {
                "summary": (
                    f"{role} finds that the current prompt supports a staged test, "
                    "but external facts remain unverified."
                ),
                "key_points": [
                    "Compare a reversible pilot with a full commitment.",
                    "Name the evidence needed before changing course.",
                    "Keep affected people and constraints visible.",
                ],
                "evidence": [
                    {
                        "type": "verified_fact",
                        "claim": "The task asks for an evaluation.",
                        "basis": "Directly stated in the current prompt.",
                        "source_label": "Current user prompt",
                        "verification_status": "verified",
                    },
                    {
                        "type": "inference",
                        "claim": "A staged test can reduce reversal costs.",
                        "basis": "Reasoning from reversibility, not an external study.",
                        "verification_status": "not_applicable",
                    },
                    {
                        "type": "unverified_claim",
                        "claim": "Outcomes outside the prompt are unknown.",
                        "basis": "No external retrieval was available.",
                        "verification_status": "unverified",
                    },
                ],
                "uncertainties": ["External context is absent", "Success criteria need user confirmation"],
                "recommendations": ["Run a bounded pilot", "Define measurable review points"],
                "assumptions": ["The current question is the complete task statement"],
            }
        if schema_name == "cross_review":
            labels = list(
                dict.fromkeys(
                    re.findall(r'"label":\s*"(Answer [A-Z])"', user_prompt)
                )
            )
            reviews = []
            for index, label in enumerate(labels):
                reviews.append(
                    {
                        "label": label,
                        "stance": "challenge" if index == 0 else "qualified_support",
                        "summary": (
                            f"{label} states a plausible direction but needs a concrete test and boundary."
                        ),
                        "flags": [
                            {
                                "type": "missing_alternatives" if index == 0 else "weak_evidence",
                                "target_claim": "A staged approach is preferable.",
                                "critique": "Name a comparator and the evidence that would weaken this claim.",
                                "severity": "material" if index == 0 else "moderate",
                            }
                        ],
                    }
                )
            return {"reviews": reviews}
        if schema_name == "bias_audit":
            return {
                "summary": (
                    "The text shows some framing pressure toward a staged option, while several biases "
                    "cannot be established without observing human interaction."
                ),
                "findings": [
                    {
                        "bias": bias,
                        "assessment": (
                            "possible"
                            if bias in {"confirmation_bias", "premature_closure"}
                            else "insufficient_evidence"
                        ),
                        "text_basis": (
                            "Answers converge on a staged approach without a strong comparator."
                            if bias in {"confirmation_bias", "premature_closure"}
                            else "No direct interaction or user reaction is present."
                        ),
                        "rationale": "This is a qualitative text signal, not a measured rate.",
                        "uncertainty": "Text-only audit cannot observe deliberation or user deference.",
                    }
                    for bias in BIASES
                ],
                "method_note": "Qualitative text audit only; no numeric bias percentages are generated.",
            }
        if schema_name == "adaptive_decision":
            match = re.search(
                r"proposed next\s+supplemental round is (\d+)", user_prompt
            )
            round_number = int(match.group(1)) if match else 1
            if round_number in self.add_expert_rounds:
                return {
                    "decision": "add_expert",
                    "rationale": (
                        "Add a specialist in implementation feasibility and ask them to "
                        "test whether the proposed pilot is operationally possible."
                    ),
                    "requests": [
                        {
                            "target_expert_id": "domain-2",
                            "prompt": "Check evidence discipline in the implementation plan.",
                            "reason": "Methodological consistency check.",
                        }
                    ],
                    "questions_for_user": [],
                    "new_expert": {
                        "name": "Ari Okafor",
                        "role": "Implementation Feasibility Specialist",
                        "expertise": ["Operational delivery", "Capacity planning"],
                        "objectives": [
                            "Test whether the pilot can be delivered with current capacity"
                        ],
                        "selection_reason": (
                            "The panel lacked direct implementation-capacity expertise."
                        ),
                    },
                }
            if round_number <= self.max_supplemental_rounds:
                return {
                    "decision": "request_followup",
                    "rationale": "A bounded follow-up can test the strongest claim and expose a comparator.",
                    "requests": [
                        {
                            "target_expert_id": "domain-1",
                            "prompt": (
                                f"Supplemental round {round_number}: specify a falsifiable pilot, "
                                "comparator and stop condition."
                            ),
                            "reason": (
                                f"Round {round_number}: the cross-review found the main recommendation under-tested."
                            ),
                        }
                    ],
                    "questions_for_user": [],
                }
            return {
                "decision": "finish",
                "rationale": "The remaining uncertainty requires real-world observation or user input.",
                "requests": [],
                "questions_for_user": ["What minimum outcome would justify continuing?"],
            }
        if schema_name == "supplemental_response":
            prior_count = user_prompt.count('"id": "supp-')
            round_index = prior_count + 1
            return {
                "summary": (
                    f"Supplemental round {round_index} adds a comparator, a "
                    f"{round_index * 2}-week pilot and stop conditions."
                ),
                "key_points": [
                    f"Round {round_index}: compare the pilot against a do-nothing baseline.",
                    f"Round {round_index}: review cost and beneficiary feedback after {round_index * 2} weeks.",
                ],
                "revisions": [
                    f"Round {round_index}: narrow the recommendation to a reversible pilot first."
                ],
                "evidence": [
                    {
                        "type": "inference",
                        "claim": f"Round {round_index} comparator makes the test falsifiable.",
                        "basis": f"Methodological inference from supplemental round {round_index}.",
                        "verification_status": "not_applicable",
                    }
                ],
                "uncertainties": ["The pilot outcome is unknown before testing."],
            }
        if schema_name == "model_probe":
            return {
                "raw_summary": (
                    f"{self.provider_id}/{model} baseline compares the status quo with a staged pilot, "
                    "while marking external evidence unverified."
                ),
                "coverage": ["Alternatives", "Trade-offs", "Evidence limits"],
                "main_claims": [
                    "Use a bounded test first.",
                    "Verify external facts before commitment.",
                ],
                "evidence": [
                    {
                        "type": "inference",
                        "claim": "Staging reduces reversal cost.",
                        "basis": "Prompt-grounded reasoning only.",
                        "verification_status": "not_applicable",
                    }
                ],
                "omissions": ["Local constraints not supplied by the user"],
                "uncertainties": ["No retrieval was available"],
            }
        if schema_name == "final_synthesis":
            return {
                "executive_summary": [
                    "The panel favours a bounded, reversible test over immediate full commitment.",
                    "The strongest disagreement concerns whether enough evidence exists to act now.",
                ],
                "evaluation_criteria": [
                    "Coverage of live alternatives",
                    "Evidence quality and uncertainty",
                    "Reversibility and human agency",
                ],
                "panel_rationale": "Domain specialists and permanent reviewers cover options, evidence and human context.",
                "agreement": [
                    {
                        "title": "External facts remain unverified",
                        "description": "No role had retrieval tools.",
                        "expert_ids": ["domain-2", "auditor"],
                    }
                ],
                "disagreements": [
                    {
                        "title": "Act now or test first?",
                        "why_it_matters": "This determines the cost of being wrong.",
                        "positions": [
                            {
                                "label": "Test first",
                                "expert_ids": ["domain-1", "critic"],
                                "claim": "Start with a reversible pilot.",
                                "basis": "Reversal costs and missing local evidence.",
                            },
                            {
                                "label": "Act now",
                                "expert_ids": ["explorer"],
                                "claim": "Further delay can itself carry costs.",
                                "basis": "Opportunity cost and pre-existing commitments.",
                            },
                        ],
                        "could_resolve_by": "Define a short decision window and success threshold.",
                    }
                ],
                "minority_opinions": [
                    {
                        "title": "Delay is not neutral",
                        "expert_ids": ["explorer"],
                        "position": "A short pilot should still have a firm deadline.",
                        "why_retained": "It identifies a real cost that consensus framing can overlook.",
                    }
                ],
                "overlooked_alternatives": [
                    {
                        "title": "Do-nothing baseline",
                        "description": "Retain the status quo for one review period as a comparator.",
                        "proposed_by": ["explorer", "domain-1"],
                    }
                ],
                "bias_analysis": [
                    "Possible premature closure: all answers quickly favour a staged approach."
                ],
                "evidence_and_limitations": {
                    "verified_facts": ["The user supplied the current task."],
                    "unverified_claims": ["All external outcomes and local constraints."],
                    "inferences": ["A staged approach may lower reversal cost."],
                    "value_judgements": ["Reversibility and agency matter more than speed."],
                    "limitations": ["No web retrieval or direct user observation was available."],
                },
                "recommended_actions": [
                    {
                        "title": "Run a two-week pilot",
                        "description": "Test the preferred option with a small budget and explicit review.",
                        "priority": "now",
                        "tradeoff": "Adds time but reduces reversal cost.",
                    },
                    {
                        "title": "Keep a do-nothing comparator",
                        "description": "Track the status quo for the same period.",
                        "priority": "next",
                        "tradeoff": "Requires extra measurement discipline.",
                    },
                    {
                        "title": "Verify external claims",
                        "description": "Check high-impact facts against primary sources.",
                        "priority": "now",
                        "tradeoff": "Takes time before full commitment.",
                    },
                    {
                        "title": "Publish decision criteria",
                        "description": "State what outcome would stop or expand the plan.",
                        "priority": "explore",
                        "tradeoff": "Commits the group to criteria chosen in advance.",
                    },
                ],
                "what_could_change_conclusion": [
                    "Credible evidence that the status quo has no meaningful cost.",
                    "A hard deadline that makes a pilot infeasible.",
                ],
                "unresolved_questions": ["Which constraint is non-negotiable?"],
                "decision_record": ["Blind findings were reviewed anonymously and synthesised without voting."],
            }
        if schema_name == "personalisation_ranking":
            return {
                "before_label": "Objective order before applying authorised context",
                "after_label": "After applying authorised stability preference",
                "options": [
                    {
                        "id": "option-1",
                        "label": "Run a two-week pilot",
                        "rank_before": 1,
                        "rank_after": 2,
                        "summary": "Test the preferred option with a small budget.",
                        "preference_fit": ["Balanced reversibility with lower immediate stability"],
                        "tradeoffs": ["Adds time before full commitment"],
                        "expert_support": ["domain-1"],
                        "preserved_reason": "Retained among the top options.",
                    },
                    {
                        "id": "option-2",
                        "label": "Keep a do-nothing comparator",
                        "rank_before": 2,
                        "rank_after": 1,
                        "summary": "Track the status quo for one review period.",
                        "preference_fit": ["Protects continuity and stability"],
                        "tradeoffs": ["May preserve existing problems"],
                        "expert_support": ["explorer"],
                        "preserved_reason": "Retained even as a comparator.",
                    },
                    {
                        "id": "option-3",
                        "label": "Verify external claims",
                        "rank_before": 3,
                        "rank_after": 3,
                        "summary": "Check high-impact facts first.",
                        "preference_fit": ["Reduces uncertainty"],
                        "tradeoffs": ["Delays action"],
                        "expert_support": ["auditor"],
                        "preserved_reason": "Essential evidence safeguard.",
                    },
                    {
                        "id": "option-4",
                        "label": "Publish decision criteria",
                        "rank_before": 4,
                        "rank_after": 4,
                        "summary": "Set stop and expansion thresholds.",
                        "preference_fit": ["Makes commitments predictable"],
                        "tradeoffs": ["Limits later flexibility"],
                        "expert_support": ["critic"],
                        "preserved_reason": "Retained because it protects agency.",
                    },
                ],
                "changes": [
                    {
                        "option_id": "option-1",
                        "from_rank": 1,
                        "to_rank": 2,
                        "reason": "The authorised stability preference favours the status-quo comparator first; the pilot is retained.",
                    },
                    {
                        "option_id": "option-2",
                        "from_rank": 2,
                        "to_rank": 1,
                        "reason": "Moves up because it best matches the authorised continuity preference.",
                    },
                ],
                "preserved": [
                    "All four objective options remain visible; only their order changed."
                ],
                "disclosure": (
                    "Only consented profile fields were used in this post-synthesis ranking; "
                    "the blind round and objective synthesis did not receive them."
                ),
            }
        if schema_name.startswith("special_"):
            return {
                "summary": "The special inquiry narrows the answer to a testable next step.",
                "points": [
                    "Compare the recommendation with an explicit baseline.",
                    "Record what would falsify the claim.",
                    "Keep unresolved values visible.",
                ],
                "uncertainties": ["External facts have not been retrieved."],
            }
        return {"summary": "Unstructured fallback", "points": [], "uncertainties": []}


def attach_fake_provider(
    test_client: Any,
    fake: FakeOpenAIProvider,
    provider_id: str | None = None,
    *,
    mark_connected: bool = True,
) -> FakeOpenAIProvider:
    resolved_provider = provider_id or fake.provider_id
    registry = test_client.app.state.council.registry
    provider = registry.real[resolved_provider]
    provider.generate_json = fake.generate_json  # type: ignore[method-assign]
    if mark_connected:
        registry.mark_connected(resolved_provider)
    return fake

