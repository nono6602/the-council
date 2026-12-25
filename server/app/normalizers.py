from __future__ import annotations

import copy
import hashlib
import json
import re
from datetime import UTC, datetime
from typing import Any

from .providers import JSONParseError

EVIDENCE_TYPES = {
    "verified_fact",
    "unverified_claim",
    "inference",
    "value_judgement",
}
VERIFICATION_STATUS = {"verified", "unverified", "not_applicable"}
FLAG_TYPES = {
    "missing_alternatives",
    "unsupported_claims",
    "logical_inconsistency",
    "contradiction",
    "weak_evidence",
    "incorrect_assumption",
    "excessive_agreement",
    "over_personalisation",
}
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
BIAS_ASSESSMENTS = {
    "likely",
    "possible",
    "not_observed",
    "insufficient_evidence",
}
TRUSTED_ANCHOR_SOURCE_TYPES = {
    "user_input",
    "system_record",
    "retrieval",
    "manual_input",
}


def text(value: Any, fallback: str = "") -> str:
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, list):
        return "; ".join(text(item) for item in value if text(item))
    return fallback


def string_list(value: Any, *, fallback: list[str] | None = None, limit: int = 12) -> list[str]:
    if isinstance(value, str):
        items = [value.strip()]
    elif isinstance(value, list):
        items = [text(item) for item in value]
    else:
        items = []
    cleaned = [item for item in items if item]
    return cleaned[:limit] or list(fallback or [])


def require_object(value: Any, label: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise JSONParseError(f"Model output for {label} was not a JSON object")
    return value


def utc_now() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def normalize_anchor(raw: Any) -> dict[str, str] | None:
    if not isinstance(raw, dict):
        return None
    source_type = text(raw.get("source_type")).lower()
    source_id = text(raw.get("source_id"))
    locator = text(raw.get("locator"))
    if not source_type or not source_id or not locator:
        return None
    return {
        "source_type": source_type,
        "source_id": source_id[:240],
        "locator": locator[:500],
    }


def _anchor_is_trusted(
    anchor: dict[str, str] | None,
    trusted_sources: set[tuple[str, str]] | None,
) -> bool:
    if not anchor or anchor["source_type"] not in TRUSTED_ANCHOR_SOURCE_TYPES:
        return False
    pair = (anchor["source_type"], anchor["source_id"])
    return bool(trusted_sources and pair in trusted_sources)


def _normalize_match_text(value: str) -> str:
    return re.sub(r"[^\w\u3400-\u9fff]+", "", value.casefold(), flags=re.UNICODE)


def normalize_interpretation(raw: Any) -> dict[str, Any]:
    data = require_object(raw, "task interpretation")
    complexity = text(data.get("complexity"), "medium").lower()
    if complexity not in {"low", "medium", "high"}:
        complexity = "medium"
    criteria = string_list(data.get("evaluation_criteria"), limit=8)
    summary = text(data.get("summary"))
    goals = string_list(data.get("goals"), limit=6)
    if not summary or not (criteria or goals):
        raise JSONParseError(
            "Task interpretation omitted substantive summary/goals/evaluation criteria."
        )
    return {
        "summary": summary,
        "task_type": text(data.get("task_type")) or "General evaluation",
        "domain": text(data.get("domain")) or "Interdisciplinary analysis",
        "complexity": complexity,
        "goals": goals,
        "explicit_requirements": string_list(data.get("explicit_requirements"), limit=8),
        "hard_constraints": string_list(data.get("hard_constraints"), limit=8),
        "soft_preferences": string_list(data.get("soft_preferences"), limit=8),
        "hidden_assumptions": string_list(data.get("hidden_assumptions"), limit=8),
        "missing_information": string_list(data.get("missing_information"), limit=8),
        "evaluation_criteria": criteria,
        "is_demo": False,
    }


def normalize_evidence_item(
    item: Any,
    prefix: str,
    index: int,
    trusted_sources: set[tuple[str, str]] | None = None,
) -> dict[str, Any]:
    if not isinstance(item, dict):
        return {
            "id": f"{prefix}-{index}",
            "type": "unverified_claim",
            "claim": text(item, "Unspecified claim"),
            "basis": "No explicit basis was returned; treat as unverified.",
            "verification_status": "unverified",
            "anchor": None,
            "self_reported": True,
        }
    kind = text(item.get("type"), "unverified_claim")
    if kind not in EVIDENCE_TYPES:
        kind = "unverified_claim"
    status = text(item.get("verification_status"), "unverified")
    if status not in VERIFICATION_STATUS:
        status = "unverified"
    raw_anchor = normalize_anchor(item.get("anchor"))
    trusted_anchor = _anchor_is_trusted(raw_anchor, trusted_sources)
    if kind == "verified_fact":
        # A free-text source_label can never establish verification. Only a
        # server-recognised anchor (user input, system record or real retrieval)
        # may retain verified_fact status.
        if not trusted_anchor:
            kind = "unverified_claim"
            status = "unverified"
        elif status != "verified":
            status = "verified"
    if kind == "value_judgement":
        status = "not_applicable"
    elif kind == "inference":
        status = "not_applicable"
    elif kind == "unverified_claim":
        status = "unverified"
    normalized: dict[str, Any] = {
        "id": text(item.get("id"), f"{prefix}-{index}"),
        "type": kind,
        "claim": text(item.get("claim"), "Unspecified claim"),
        "basis": text(
            item.get("basis"),
            "No source was supplied; this remains an unsupported claim.",
        ),
        "verification_status": status,
        "anchor": raw_anchor if trusted_anchor else None,
    }
    if kind == "unverified_claim" and (
        text(item.get("type")).lower() == "verified_fact"
        or text(item.get("verification_status")).lower() == "verified"
    ):
        normalized["self_reported"] = True
        normalized["anchor_rejected"] = True
    if raw_anchor and not trusted_anchor:
        normalized["rejected_anchor"] = raw_anchor
    if item.get("source_label"):
        normalized["source_label"] = text(item["source_label"])
    if item.get("note"):
        normalized["note"] = text(item["note"])
    return normalized


def normalize_finding(
    raw: Any,
    prefix: str,
    trusted_sources: set[tuple[str, str]] | None = None,
) -> dict[str, Any]:
    data = require_object(raw, "expert finding")
    summary = text(data.get("summary"))
    key_points = string_list(data.get("key_points"), limit=8)
    evidence_raw = data.get("evidence") if isinstance(data.get("evidence"), list) else []
    if not summary or (not key_points and not evidence_raw):
        raise JSONParseError(
            "Expert finding omitted substantive summary/key points/evidence."
        )
    return {
        "summary": summary,
        "key_points": key_points,
        "evidence": [
            normalize_evidence_item(
                item, f"{prefix}-ev", idx + 1, trusted_sources=trusted_sources
            )
            for idx, item in enumerate(evidence_raw[:8])
        ],
        "uncertainties": string_list(data.get("uncertainties"), limit=8),
        "recommendations": string_list(data.get("recommendations"), limit=8),
        "assumptions": string_list(data.get("assumptions"), limit=8),
    }


def normalize_cross_reviews(
    raw: Any,
    reviewer: dict[str, Any],
    label_map: dict[str, dict[str, Any]],
    round_number: int,
    review_id_prefix: str,
) -> list[dict[str, Any]]:
    data = require_object(raw, "cross review")
    rows = data.get("reviews")
    if not isinstance(rows, list):
        raise JSONParseError("Cross-review output did not include a reviews list.")
    results: list[dict[str, Any]] = []
    used_labels: set[str] = set()
    for idx, row in enumerate(rows):
        if not isinstance(row, dict):
            continue
        label = text(row.get("label"))
        target = label_map.get(label)
        if not target or label in used_labels:
            continue
        used_labels.add(label)
        stance = text(row.get("stance"), "qualified_support")
        if stance not in {"support", "qualified_support", "challenge"}:
            stance = "qualified_support"
        summary = text(row.get("summary"))
        if not summary:
            continue
        flags: list[dict[str, Any]] = []
        target_text = _normalize_match_text(text(target.get("target_text")))
        raw_flags = row.get("flags")
        if isinstance(raw_flags, list):
            for flag_item in raw_flags[:8]:
                if not isinstance(flag_item, dict):
                    continue
                flag_type = text(flag_item.get("type"), "weak_evidence")
                if flag_type not in FLAG_TYPES:
                    flag_type = "weak_evidence"
                severity = text(flag_item.get("severity"), "moderate")
                if severity not in {"material", "moderate", "minor"}:
                    severity = "moderate"
                target_claim = text(flag_item.get("target_claim"))
                critique = text(flag_item.get("critique"))
                if not critique:
                    continue
                claim_normalized = _normalize_match_text(target_claim)
                if not target_claim:
                    anchor_valid = False
                    anchor_status = "missing_target_claim"
                elif target_text:
                    anchor_valid = bool(
                        claim_normalized
                        and len(claim_normalized) >= 4
                        and claim_normalized in target_text
                    )
                    anchor_status = "matched" if anchor_valid else "unverified_target_claim"
                else:
                    anchor_valid = True
                    anchor_status = "target_text_unavailable"
                flags.append(
                    {
                        "type": flag_type,
                        "target_claim": target_claim,
                        "critique": critique,
                        "severity": severity,
                        "anchor_valid": anchor_valid,
                        "anchor_status": anchor_status,
                    }
                )
        results.append(
            {
                "id": f"{review_id_prefix}-{idx + 1}",
                "reviewer_id": reviewer["id"],
                "reviewer_name": reviewer["name"],
                "target_expert_id": target["target_expert_id"],
                "target_label": label,
                "reviewer_archetype": text(reviewer.get("archetype")),
                "stance": stance,
                "summary": summary,
                "flags": flags,
                "round": round_number,
                "is_demo": False,
            }
        )
    if not results:
        raise JSONParseError(
            "Cross-review output contained no substantive valid review."
        )
    return results


def bias_label(bias: str) -> str:
    return bias.replace("_", " ").title()


def normalize_bias_audit(raw: Any) -> dict[str, Any]:
    data = require_object(raw, "bias audit")
    raw_findings = data.get("findings")
    by_bias: dict[str, dict[str, Any]] = {}
    if isinstance(raw_findings, list):
        for item in raw_findings:
            if not isinstance(item, dict):
                continue
            bias = text(item.get("bias"))
            if bias in BIASES:
                by_bias[bias] = item
    findings: list[dict[str, Any]] = []
    for bias in BIASES:
        item = by_bias.get(bias)
        if not isinstance(item, dict):
            raise JSONParseError(f"Bias audit omitted required bias '{bias}'.")
        assessment = text(item.get("assessment"), "insufficient_evidence")
        if assessment not in BIAS_ASSESSMENTS:
            assessment = "insufficient_evidence"
        text_basis = text(item.get("text_basis"))
        rationale = text(item.get("rationale"))
        uncertainty = text(item.get("uncertainty"))
        if not text_basis or not rationale or not uncertainty:
            raise JSONParseError(
                f"Bias audit for '{bias}' lacked textual basis, rationale or uncertainty."
            )
        findings.append(
            {
                "bias": bias,
                "label": bias_label(bias),
                "assessment": assessment,
                "text_basis": text_basis,
                "rationale": rationale,
                "uncertainty": uncertainty,
            }
        )
    summary = text(data.get("summary"))
    if not summary:
        raise JSONParseError("Bias audit omitted its substantive summary.")
    return {
        "summary": summary,
        "findings": findings,
        "method_note": text(
            data.get("method_note"),
            "Qualitative text-based review only; no numeric bias percentages are inferred.",
        ),
        "is_demo": False,
    }


def unavailable_bias_audit(error: str) -> dict[str, Any]:
    return {
        "summary": (
            "The auditor model call failed, so no bias was judged present or absent. "
            "All eight checks are explicitly marked as insufficient evidence."
        ),
        "findings": [
            {
                "bias": bias,
                "label": bias_label(bias),
                "assessment": "insufficient_evidence",
                "text_basis": "No automated auditor judgment was returned because the provider call failed.",
                "rationale": "A failed audit is not evidence that a bias is absent.",
                "uncertainty": error[:240],
            }
            for bias in BIASES
        ],
        "method_note": (
            "Fail-closed audit: provider failure is surfaced and never replaced with fabricated bias conclusions."
        ),
        "is_demo": False,
        "audit_error": error[:240],
    }


def normalize_adaptive(raw: Any, expert_ids: set[str]) -> dict[str, Any]:
    data = require_object(raw, "adaptive decision")
    decision = text(data.get("decision"), "finish")
    if decision not in {"continue", "request_followup", "add_expert", "ask_user", "finish"}:
        decision = "finish"
    rationale = text(data.get("rationale"))
    if not rationale:
        raise JSONParseError("Adaptive decision omitted its rationale.")
    requests: list[dict[str, Any]] = []
    raw_requests = data.get("requests")
    if isinstance(raw_requests, list):
        for item in raw_requests[:2]:
            if not isinstance(item, dict):
                continue
            target = text(item.get("target_expert_id"))
            if target and target not in expert_ids:
                target = ""
            prompt = text(item.get("prompt"))
            if not prompt:
                continue
            requests.append(
                {
                    "target_expert_id": target or None,
                    "prompt": prompt,
                    "reason": text(item.get("reason")),
                }
            )
    result: dict[str, Any] = {
        "decision": decision,
        "rationale": rationale,
        "requests": requests,
        "questions_for_user": string_list(data.get("questions_for_user"), limit=5),
        "is_demo": False,
    }
    new_expert = data.get("new_expert")
    if isinstance(new_expert, dict) and new_expert.get("name") and new_expert.get("role"):
        result["new_expert"] = {
            "name": text(new_expert.get("name"))[:100],
            "role": text(new_expert.get("role"))[:140],
            "expertise": string_list(new_expert.get("expertise"), limit=8),
            "objectives": string_list(new_expert.get("objectives"), limit=8),
            "selection_reason": text(
                new_expert.get("selection_reason"),
                "Added by the Chair after identifying a material gap.",
            ),
        }
    if decision in {"continue", "request_followup"} and not requests:
        raise JSONParseError(
            "Adaptive decision requested continued work without any executable request."
        )
    if decision == "add_expert":
        if not result.get("new_expert"):
            raise JSONParseError(
                "Adaptive decision selected add_expert without a substantive new_expert."
            )
        if not requests:
            raise JSONParseError(
                "Adaptive decision selected add_expert without a supplemental request."
            )
    return result


def normalize_supplement_response(
    raw: Any,
    prefix: str,
    trusted_sources: set[tuple[str, str]] | None = None,
) -> dict[str, Any]:
    data = require_object(raw, "supplemental response")
    summary = text(data.get("summary"))
    key_points = string_list(data.get("key_points"), limit=8)
    revisions = string_list(data.get("revisions"), limit=8)
    evidence_raw = data.get("evidence") if isinstance(data.get("evidence"), list) else []
    if not summary or not (key_points or revisions or evidence_raw):
        raise JSONParseError(
            "Supplemental response omitted substantive summary/key points/revisions/evidence."
        )
    return {
        "summary": summary,
        "key_points": key_points,
        "revisions": revisions,
        "evidence": [
            normalize_evidence_item(
                item, f"{prefix}-ev", index + 1, trusted_sources=trusted_sources
            )
            for index, item in enumerate(evidence_raw[:8])
        ],
        "uncertainties": string_list(data.get("uncertainties"), limit=8),
    }


def normalize_model_probe(raw: Any, prefix: str) -> dict[str, Any]:
    data = require_object(raw, "model probe")
    summary = text(data.get("raw_summary"))
    coverage = string_list(data.get("coverage"), limit=10)
    claims = string_list(data.get("main_claims"), limit=8)
    evidence_raw = data.get("evidence") if isinstance(data.get("evidence"), list) else []
    if not summary or not (coverage or claims or evidence_raw):
        raise JSONParseError(
            "Model probe omitted substantive baseline summary/coverage/claims."
        )
    return {
        "raw_summary": summary,
        "coverage": coverage,
        "main_claims": claims,
        "evidence": [
            normalize_evidence_item(item, f"{prefix}-ev", index + 1)
            for index, item in enumerate(evidence_raw[:8])
        ],
        "omissions": string_list(data.get("omissions"), limit=8),
        "uncertainties": string_list(data.get("uncertainties"), limit=8),
    }


def _valid_ids(value: Any, allowed: set[str]) -> list[str]:
    return [item for item in string_list(value, limit=12) if item in allowed]


def normalize_report(
    raw: Any,
    question: str,
    expert_ids: set[str],
    is_demo: bool = False,
) -> dict[str, Any]:
    data = require_object(raw, "final synthesis")
    executive_summary = string_list(data.get("executive_summary"), limit=8)
    evaluation_criteria = string_list(data.get("evaluation_criteria"), limit=10)
    if not executive_summary:
        raise JSONParseError("Final synthesis omitted a substantive executive summary.")
    agreement: list[dict[str, Any]] = []
    for item in data.get("agreement", []) if isinstance(data.get("agreement"), list) else []:
        if isinstance(item, dict):
            agreement.append(
                {
                    "title": text(item.get("title"), "Point of agreement"),
                    "description": text(item.get("description")),
                    "expert_ids": _valid_ids(item.get("expert_ids"), expert_ids),
                }
            )
    disagreements: list[dict[str, Any]] = []
    for item in (
        data.get("disagreements", [])
        if isinstance(data.get("disagreements"), list)
        else []
    ):
        if not isinstance(item, dict):
            continue
        positions: list[dict[str, Any]] = []
        raw_positions = item.get("positions")
        if isinstance(raw_positions, list):
            for position in raw_positions[:5]:
                if isinstance(position, dict):
                    positions.append(
                        {
                            "label": text(position.get("label"), "Position"),
                            "expert_ids": _valid_ids(position.get("expert_ids"), expert_ids),
                            "claim": text(position.get("claim")),
                            "basis": text(position.get("basis")),
                        }
                    )
        disagreements.append(
            {
                "title": text(item.get("title"), "Unresolved disagreement"),
                "why_it_matters": text(item.get("why_it_matters")),
                "positions": positions,
                "could_resolve_by": text(item.get("could_resolve_by")),
            }
        )
    minority: list[dict[str, Any]] = []
    for item in (
        data.get("minority_opinions", [])
        if isinstance(data.get("minority_opinions"), list)
        else []
    ):
        if isinstance(item, dict):
            minority.append(
                {
                    "title": text(item.get("title"), "Minority view"),
                    "expert_ids": _valid_ids(item.get("expert_ids"), expert_ids),
                    "position": text(item.get("position")),
                    "why_retained": text(item.get("why_retained")),
                }
            )
    alternatives: list[dict[str, Any]] = []
    for item in (
        data.get("overlooked_alternatives", [])
        if isinstance(data.get("overlooked_alternatives"), list)
        else []
    ):
        if isinstance(item, dict):
            alternatives.append(
                {
                    "title": text(item.get("title"), "Alternative"),
                    "description": text(item.get("description")),
                    "proposed_by": _valid_ids(item.get("proposed_by"), expert_ids),
                }
            )
    limitations_raw = data.get("evidence_and_limitations")
    limitations = limitations_raw if isinstance(limitations_raw, dict) else {}
    actions: list[dict[str, Any]] = []
    for item in (
        data.get("recommended_actions", [])
        if isinstance(data.get("recommended_actions"), list)
        else []
    ):
        if isinstance(item, dict):
            priority = text(item.get("priority"), "next")
            if priority not in {"now", "next", "explore"}:
                priority = "next"
            actions.append(
                {
                    "title": text(item.get("title"), "Recommended action"),
                    "description": text(item.get("description")),
                    "priority": priority,
                    "tradeoff": text(item.get("tradeoff")),
                }
            )
    evidence_layers = {
        "verified_facts": string_list(limitations.get("verified_facts"), limit=12),
        "unverified_claims": string_list(limitations.get("unverified_claims"), limit=12),
        "inferences": string_list(limitations.get("inferences"), limit=12),
        "value_judgements": string_list(
            limitations.get("value_judgements"), limit=12
        ),
        "limitations": string_list(limitations.get("limitations"), limit=12),
    }
    if not isinstance(limitations_raw, dict) or not any(evidence_layers.values()):
        raise JSONParseError(
            "Final synthesis omitted the evidence and limitations layer."
        )
    if not any(
        (
            evaluation_criteria,
            agreement,
            disagreements,
            minority,
            alternatives,
            actions,
        )
    ):
        raise JSONParseError(
            "Final synthesis lacked substantive criteria, disagreements or actions."
        )
    return {
        "id": "report",
        "generated_at": "",
        "is_demo": is_demo,
        "executive_summary": executive_summary,
        "original_task": question,
        "evaluation_criteria": evaluation_criteria,
        "panel_rationale": text(data.get("panel_rationale")),
        "agreement": agreement,
        "disagreements": disagreements,
        "minority_opinions": minority,
        "overlooked_alternatives": alternatives,
        "bias_analysis": string_list(data.get("bias_analysis"), limit=12),
        "evidence_and_limitations": evidence_layers,
        "recommended_actions": actions,
        "what_could_change_conclusion": string_list(
            data.get("what_could_change_conclusion"), limit=10
        ),
        "unresolved_questions": string_list(data.get("unresolved_questions"), limit=10),
        "decision_record": string_list(data.get("decision_record"), limit=12),
    }


def _positive_int(value: Any) -> int | None:
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        return None
    return parsed if parsed >= 1 else None


def normalize_baseline_options(
    options: list[dict[str, Any]] | None,
) -> list[dict[str, Any]]:
    rows: list[tuple[float, int, dict[str, Any]]] = []
    used_ids: set[str] = set()
    for index, raw in enumerate(options or [], start=1):
        if not isinstance(raw, dict):
            continue
        raw_id = text(raw.get("id"))
        option_id = raw_id or f"option-{index}"
        if option_id in used_ids:
            suffix = index
            while f"option-{suffix}" in used_ids:
                suffix += 1
            option_id = f"option-{suffix}"
        used_ids.add(option_id)
        rank_raw = _positive_int(raw.get("rank_before")) or index
        normalized = {
            "id": option_id,
            "label": text(raw.get("label")) or f"Option {index}",
            "rank_before": rank_raw,
            "rank_after": rank_raw,
            "summary": text(raw.get("summary")) or text(raw.get("description")),
            "preference_fit": string_list(raw.get("preference_fit"), limit=6),
            "tradeoffs": string_list(
                raw.get("tradeoffs") or [raw.get("tradeoff", "")], limit=6
            ),
            "expert_support": string_list(raw.get("expert_support"), limit=8),
            "preserved_reason": text(raw.get("preserved_reason")),
        }
        rows.append((float(rank_raw), index, normalized))
    rows.sort(key=lambda item: (item[0], item[1]))
    baseline: list[dict[str, Any]] = []
    for rank, (_raw_rank, _index, option) in enumerate(rows, start=1):
        option["rank_before"] = rank
        option["rank_after"] = rank
        baseline.append(option)
    return baseline


def _candidate_identity(option: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": text(option.get("id")),
        "label": text(option.get("label")),
        "summary": text(option.get("summary")),
        "tradeoffs": string_list(option.get("tradeoffs"), limit=6),
    }


def candidate_set_hash(options: list[dict[str, Any]]) -> str:
    identities = sorted(
        (_candidate_identity(option) for option in options),
        key=lambda item: item["id"],
    )
    payload = json.dumps(
        identities,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def freeze_candidate_set(
    options: list[dict[str, Any]],
    mode: str = "objective_first",
    *,
    frozen_at: str | None = None,
) -> dict[str, Any]:
    baseline = copy.deepcopy(normalize_baseline_options(options))
    return {
        "frozen_at": frozen_at or utc_now(),
        "mode": mode,
        "policy": "ranking_only_never_add_remove_merge_replace",
        "baseline_options": baseline,
        "baseline_option_ids": [item["id"] for item in baseline],
        "baseline_hash": candidate_set_hash(baseline),
        "total": len(baseline),
    }


def _baseline_from_argument(
    fallback_options: list[dict[str, Any]] | dict[str, Any],
) -> list[dict[str, Any]]:
    if isinstance(fallback_options, dict):
        raw = fallback_options.get("baseline_options")
        if isinstance(raw, list):
            return normalize_baseline_options(raw)
    if isinstance(fallback_options, list):
        return normalize_baseline_options(fallback_options)
    raise JSONParseError("Missing frozen baseline candidate set.")


def _personalisation_invariants(
    baseline: list[dict[str, Any]],
    after_options: list[dict[str, Any]],
    *,
    restored_ids: list[str],
    removed_unknown_ids: list[str],
    duplicate_ids: list[str],
) -> dict[str, Any]:
    baseline_ids = [item["id"] for item in baseline]
    after_ids = [item["id"] for item in after_options]
    baseline_hash = candidate_set_hash(baseline)
    after_hash = candidate_set_hash(after_options)
    return {
        "baseline_option_ids": baseline_ids,
        "after_option_ids": after_ids,
        "set_equal": set(baseline_ids) == set(after_ids),
        "restored_option_ids": restored_ids,
        "removed_unknown_ids": removed_unknown_ids,
        "baseline_hash": baseline_hash,
        "after_hash": after_hash,
        "verified_preserved_count": len(set(after_ids) & set(baseline_ids)),
        "total": len(baseline_ids),
        "removed_duplicate_ids": duplicate_ids,
    }


def normalize_personalisation(
    raw: Any,
    mode: str,
    allowed_experts: set[str],
    fallback_options: list[dict[str, Any]] | dict[str, Any],
    *,
    context_note: str = "",
) -> dict[str, Any]:
    """Normalize a ranking against an immutable baseline candidate set.

    Model supplied option sets are treated only as ordering hints. Baseline
    identities, labels, summaries and trade-offs are always authoritative.
    """

    data = require_object(raw, "personalisation ranking")
    raw_options = data.get("options")
    if not isinstance(raw_options, list) or not raw_options:
        raise JSONParseError(
            "Personalisation ranking returned no option entries; repair or fallback is required."
        )

    baseline = _baseline_from_argument(fallback_options)
    if not baseline:
        raise JSONParseError("No frozen objective candidates exist to rank.")
    baseline_by_id = {item["id"]: item for item in baseline}
    baseline_by_label = {_normalize_match_text(item["label"]): item["id"] for item in baseline}

    matched_by_id: set[str] = set()
    matched_by_label: dict[str, tuple[int, int]] = {}
    rank_hint: dict[str, int] = {}
    raw_index_hint: dict[str, int] = {}
    raw_by_id: dict[str, dict[str, Any]] = {}
    unknown_ids: list[str] = []
    duplicate_ids: list[str] = []
    seen_raw_ids: set[str] = set()

    for raw_index, item in enumerate(raw_options[:64]):
        if not isinstance(item, dict):
            continue
        raw_id = text(item.get("id"))
        if raw_id and raw_id in seen_raw_ids:
            if raw_id not in duplicate_ids:
                duplicate_ids.append(raw_id)
            continue
        if raw_id:
            seen_raw_ids.add(raw_id)
        target_id: str | None = None
        if raw_id in baseline_by_id:
            target_id = raw_id
        else:
            if raw_id:
                unknown_ids.append(raw_id)
            normalized_label = _normalize_match_text(text(item.get("label")))
            label_match = baseline_by_label.get(normalized_label)
            if label_match:
                target_id = label_match
        if target_id is None:
            continue
        if target_id in matched_by_id:
            duplicate_key = raw_id or target_id
            if duplicate_key not in duplicate_ids:
                duplicate_ids.append(duplicate_key)
            continue
        matched_by_id.add(target_id)
        matched_by_label[target_id] = (raw_index, len(matched_by_label))
        raw_by_id[target_id] = item
        parsed_rank = _positive_int(item.get("rank_after"))
        if parsed_rank is not None:
            current_rank = rank_hint.get(target_id)
            if current_rank is None or parsed_rank < current_rank:
                rank_hint[target_id] = parsed_rank
        raw_index_hint.setdefault(target_id, raw_index)

    restored_ids = [
        item["id"] for item in baseline if item["id"] not in matched_by_id
    ]
    unknown_ids = list(dict.fromkeys(unknown_ids))

    sortable: list[tuple[tuple[int, int, int, int], dict[str, Any]]] = []
    for baseline_index, item in enumerate(baseline):
        option_id = item["id"]
        if option_id in rank_hint:
            key = (
                0,
                rank_hint[option_id],
                raw_index_hint.get(option_id, 10_000),
                baseline_index,
            )
        elif option_id in raw_index_hint:
            key = (
                1,
                raw_index_hint[option_id],
                raw_index_hint[option_id],
                baseline_index,
            )
        else:
            key = (2, baseline_index, baseline_index, baseline_index)
        sortable.append((key, item))
    sortable.sort(key=lambda row: row[0])
    ordered_baseline = [row[1] for row in sortable]

    after_options: list[dict[str, Any]] = []
    for rank_after, baseline_item in enumerate(ordered_baseline, start=1):
        option_id = baseline_item["id"]
        raw_item = raw_by_id.get(option_id, {})
        output = copy.deepcopy(baseline_item)
        output["rank_before"] = baseline_item["rank_before"]
        output["rank_after"] = rank_after
        output["expert_support"] = _valid_ids(
            baseline_item.get("expert_support", []), allowed_experts
        )
        raw_fit = string_list(raw_item.get("preference_fit"), limit=6)
        if raw_fit:
            output["preference_fit"] = raw_fit
        if not output.get("preserved_reason"):
            output["preserved_reason"] = (
                "Retained unchanged because the frozen objective candidate set cannot be pruned."
            )
        after_options.append(output)

    changes: list[dict[str, Any]] = []
    for option in after_options:
        if option["rank_before"] == option["rank_after"]:
            continue
        option_id = option["id"]
        supplied_basis = " ".join(text(context_note).split())[:240]
        basis_text = (
            f" Authorised-context basis supplied to the ranking stage: {supplied_basis}."
            if supplied_basis
            else " No additional ranking rationale was supplied."
        )
        reason = (
            f"Programmatically recalculated from the returned order: rank "
            f"{option['rank_before']} -> {option['rank_after']}. The option identity and "
            f"frozen candidate set were unchanged.{basis_text}"
        )
        changes.append(
            {
                "option_id": option_id,
                "from_rank": option["rank_before"],
                "to_rank": option["rank_after"],
                "reason": reason,
            }
        )

    invariants = _personalisation_invariants(
        baseline,
        after_options,
        restored_ids=restored_ids,
        removed_unknown_ids=unknown_ids,
        duplicate_ids=duplicate_ids,
    )
    programmatic_note = (
        f"Programmatic candidate-set check: {invariants['verified_preserved_count']}/"
        f"{invariants['total']} frozen baseline options remain; "
        f"{len(restored_ids)} omitted option(s) restored; "
        f"{len(unknown_ids)} unknown id(s) removed."
    )
    # Model-supplied "preserved" claims are deliberately ignored. These strings
    # come from the server-side candidate-set check and cannot contradict it.
    preserved = [
        programmatic_note,
        "Every frozen baseline option remains visible; only the ranking order may change.",
    ]
    return {
        "mode": mode,
        "before_label": text(
            data.get("before_label"),
            "Objective order before applying personal context",
        ),
        "after_label": text(
            data.get("after_label"),
            "After personalisation",
        ),
        "options": after_options,
        "changes": changes,
        "preserved": preserved,
        "disclosure": text(
            data.get("disclosure"),
            "All frozen baseline options are retained. Personal context was applied only to ranking order.",
        ),
        **invariants,
    }


def fallback_personalisation(
    mode: str,
    options: list[dict[str, Any]] | dict[str, Any],
    disclosure: str,
    *,
    before_label: str = "Baseline objective order",
    after_label: str = "No valid personalized reorder — baseline preserved",
) -> dict[str, Any]:
    baseline = _baseline_from_argument(options)
    normalized = copy.deepcopy(baseline)
    for option in normalized:
        option["rank_after"] = option["rank_before"]
        if not option.get("preserved_reason"):
            option["preserved_reason"] = (
                "Retained unchanged because no valid personalised ranking was accepted."
            )
    invariants = _personalisation_invariants(
        baseline,
        normalized,
        restored_ids=[],
        removed_unknown_ids=[],
        duplicate_ids=[],
    )
    return {
        "mode": mode,
        "before_label": before_label,
        "after_label": after_label,
        "options": normalized,
        "changes": [],
        "preserved": [
            "Every frozen objective option remains visible; no preference-driven removal occurred.",
            (
                f"Programmatic candidate-set check: {invariants['verified_preserved_count']}/"
                f"{invariants['total']} baseline options preserved."
            ),
        ],
        "disclosure": disclosure,
        **invariants,
    }


def split_text_points(value: str, limit: int = 5) -> list[str]:
    pieces = re.split(r"(?<=[.!?。！？])\s+|\n+", value.strip())
    cleaned = [piece.strip(" -•\t") for piece in pieces if len(piece.strip()) >= 12]
    return cleaned[:limit]

