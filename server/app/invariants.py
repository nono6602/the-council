from __future__ import annotations

import copy
import re
from difflib import SequenceMatcher
from typing import Any

from .normalizers import normalize_evidence_item, string_list, text
from .normalizers import TRUSTED_ANCHOR_SOURCE_TYPES


def normalize_match(value: str) -> str:
    return re.sub(r"[^\w\u3400-\u9fff]+", "", value.casefold(), flags=re.UNICODE)


def target_text_for(expert: dict[str, Any]) -> str:
    finding = expert.get("findings") or {}
    parts: list[Any] = [
        finding.get("summary", ""),
        finding.get("key_points", []),
        finding.get("evidence", []),
        finding.get("uncertainties", []),
        finding.get("recommendations", []),
        finding.get("assumptions", []),
        expert.get("raw_response", ""),
    ]
    flattened: list[str] = []

    def visit(value: Any) -> None:
        if isinstance(value, str):
            if value.strip():
                flattened.append(value)
        elif isinstance(value, list):
            for item in value:
                visit(item)
        elif isinstance(value, dict):
            for key, item in value.items():
                if key in {
                    "id",
                    "source_label",
                    "anchor",
                    "expert_id",
                    "reviewer_id",
                }:
                    continue
                visit(item)

    visit(parts)
    return " ".join(flattened)


def annotate_cross_review_anchors(session: dict[str, Any]) -> None:
    by_id = {expert["id"]: expert for expert in session.get("experts", [])}
    for review in session.get("cross_reviews", []):
        target = by_id.get(review.get("target_expert_id"))
        target_text = normalize_match(target_text_for(target)) if target else ""
        for flag in review.get("flags", []):
            claim = text(flag.get("target_claim"))
            claim_normalized = normalize_match(claim)
            if not claim:
                flag["anchor_valid"] = False
                flag["anchor_status"] = "missing_target_claim"
            elif target_text:
                valid = bool(
                    len(claim_normalized) >= 4
                    and claim_normalized in target_text
                )
                flag["anchor_valid"] = valid
                flag["anchor_status"] = (
                    "matched" if valid else "unverified_target_claim"
                )
            else:
                flag["anchor_valid"] = True
                flag["anchor_status"] = "target_text_unavailable"


def _flag_is_valid(flag: dict[str, Any]) -> bool:
    return flag.get("anchor_valid") is not False


def _minority_signature(entry: dict[str, Any]) -> str:
    return normalize_match(
        " ".join(
            [
                text(entry.get("title")),
                text(entry.get("position")),
                text(entry.get("why_retained")),
            ]
        )
    )


def _existing_minority_has_review(
    minority: list[dict[str, Any]], review: dict[str, Any], reviewer_id: str
) -> bool:
    review_id = text(review.get("id"))
    review_text = normalize_match(
        " ".join(
            [
                text(review.get("summary")),
                *[
                    text(flag.get("critique"))
                    for flag in review.get("flags", [])
                    if _flag_is_valid(flag)
                ],
            ]
        )
    )
    for entry in minority:
        anchor = entry.get("anchor") or {}
        if anchor.get("source_id") == review_id:
            return True
        entry_text = _minority_signature(entry)
        if reviewer_id in (entry.get("expert_ids") or []):
            # A different reasoned minority view by the same reviewer must not
            # suppress a separate material cross-review challenge.
            claim_normalized = normalize_match(
                " ".join(
                    [
                        text(flag.get("target_claim"))
                        for flag in review.get("flags", [])
                        if _flag_is_valid(flag)
                    ]
                )
            )
            if review_text and len(review_text) >= 24:
                if entry_text == review_text or review_text[:120] in entry_text:
                    return True
            if claim_normalized and len(claim_normalized) >= 8:
                if claim_normalized in entry_text:
                    return True
    return False


def enforce_minority_rule(
    report: dict[str, Any],
    session: dict[str, Any],
    allowed_author_ids: set[str],
) -> dict[str, Any]:
    """Keep only successful non-Chair authors and preserve material dissent."""

    locale = session.get("locale", "en")
    by_id = {expert["id"]: expert for expert in session.get("experts", [])}
    for item in report.get("agreement", []):
        if isinstance(item, dict):
            item["expert_ids"] = [
                expert_id
                for expert_id in string_list(item.get("expert_ids"), limit=12)
                if expert_id in allowed_author_ids
            ]
    for item in report.get("disagreements", []):
        if not isinstance(item, dict):
            continue
        for position in item.get("positions", []):
            if isinstance(position, dict):
                position["expert_ids"] = [
                    expert_id
                    for expert_id in string_list(position.get("expert_ids"), limit=12)
                    if expert_id in allowed_author_ids
                ]
    for item in report.get("overlooked_alternatives", []):
        if isinstance(item, dict):
            item["proposed_by"] = [
                expert_id
                for expert_id in string_list(item.get("proposed_by"), limit=12)
                if expert_id in allowed_author_ids
            ]
    raw_minority = report.get("minority_opinions")
    minority: list[dict[str, Any]] = []
    if isinstance(raw_minority, list):
        for entry in raw_minority:
            if not isinstance(entry, dict):
                continue
            authors = [
                expert_id
                for expert_id in string_list(entry.get("expert_ids"), limit=12)
                if expert_id in allowed_author_ids
            ]
            position = text(entry.get("position"))
            if not authors or not position:
                continue
            normalized_entry = {
                **entry,
                "expert_ids": authors,
                "title": text(entry.get("title")) or (
                    "少数派观点" if locale == "zh" else "Reasoned minority view"
                ),
                "position": position,
                "why_retained": text(entry.get("why_retained"))
                or (
                    "保留此观点，因为它来自成功完成评估的非主席角色且有明确文本依据。"
                    if locale == "zh"
                    else "Retained because it comes from a successful non-Chair role and has an explicit textual basis."
                ),
            }
            if not isinstance(normalized_entry.get("anchor"), dict):
                author = by_id.get(authors[0], {})
                evidence = (author.get("findings") or {}).get("evidence") or []
                anchor = next(
                    (
                        item.get("anchor")
                        for item in evidence
                        if isinstance(item, dict) and isinstance(item.get("anchor"), dict)
                    ),
                    {
                        "source_type": "expert_finding",
                        "source_id": authors[0],
                        "locator": "independent finding",
                    },
                )
                normalized_entry["anchor"] = anchor
            minority.append(normalized_entry)

    # Material cross-review challenges are never erased by majority synthesis.
    for review in session.get("cross_reviews", []):
        if not isinstance(review, dict):
            continue
        reviewer_id = review.get("reviewer_id")
        if reviewer_id not in allowed_author_ids:
            continue
        flags = [flag for flag in review.get("flags", []) if isinstance(flag, dict)]
        valid_flags = [flag for flag in flags if _flag_is_valid(flag)]
        material_flags = [
            flag for flag in valid_flags if flag.get("severity") == "material"
        ]
        challenge = review.get("stance") == "challenge" or bool(material_flags)
        if not challenge:
            continue
        # If every material flag had an unverified target claim and the stance was
        # not explicitly challenger, do not elevate it as a grounded minority.
        if flags and not valid_flags and review.get("stance") != "challenge":
            continue
        if _existing_minority_has_review(minority, review, reviewer_id):
            continue
        flag_text = " ".join(
            text(flag.get("critique"))
            for flag in (material_flags or valid_flags)[:2]
            if text(flag.get("critique"))
        )
        position = text(review.get("summary"))
        if flag_text:
            position = f"{position} — {flag_text}".strip()
        if not position:
            continue
        anchor_source = material_flags[0] if material_flags else {}
        minority.append(
            {
                "title": (
                    f"材料性质询：{text(review.get('target_label')) or '匿名回答'}"
                    if locale == "zh"
                    else f"Material challenge to {text(review.get('target_label')) or 'an anonymous answer'}"
                ),
                "expert_ids": [reviewer_id],
                "position": position,
                "why_retained": (
                    "程序化保留：交叉评审记录了材料性质询，不能因多数意见而删除。"
                    if locale == "zh"
                    else "Retained programmatically because a material cross-review challenge cannot be erased by a majority position."
                ),
                "anchor": {
                    "source_type": "cross_review",
                    "source_id": text(review.get("id")),
                    "locator": (
                        f"target:{text(review.get('target_label'))};"
                        f"flag:{text(anchor_source.get('type')) or 'stance'}"
                    ),
                },
                "provenance": "programmatic_material_challenge",
            }
        )

    # Preserve challenged experts' strongest grounded counterexample/evidence.
    counterexample_terms = {
        "counter",
        "however",
        "alternative",
        "trade-off",
        "tradeoff",
        "risk",
        "反例",
        "然而",
        "替代",
        "风险",
        "权衡",
    }
    represented_authors = {
        author
        for entry in minority
        for author in entry.get("expert_ids", [])
    }
    for expert_id in sorted(allowed_author_ids):
        if expert_id in represented_authors:
            continue
        expert = by_id.get(expert_id, {})
        if expert.get("status") != "challenged":
            continue
        evidence_items = (expert.get("findings") or {}).get("evidence") or []
        chosen: dict[str, Any] | None = None
        for item in evidence_items:
            if not isinstance(item, dict):
                continue
            claim = text(item.get("claim"))
            if not claim or item.get("type") == "verified_fact":
                continue
            searchable = f"{claim} {text(item.get('basis'))}".lower()
            if any(term in searchable for term in counterexample_terms):
                chosen = item
                break
        if not chosen:
            continue
        claim = text(chosen.get("claim"))
        basis = text(chosen.get("basis"))
        position = f"{claim} — {basis}".strip(" —")
        if not position:
            continue
        minority.append(
            {
                "title": (
                    "未解决反例与独立证据"
                    if locale == "zh"
                    else "Unresolved counterexample and independent evidence"
                ),
                "expert_ids": [expert_id],
                "position": position,
                "why_retained": (
                    "来自成功完成评估并被质询的角色；没有在综合阶段被多数投票覆盖。"
                    if locale == "zh"
                    else "Originates from a successful challenged role and was not overridden by majority voting."
                ),
                "anchor": chosen.get("anchor")
                or {
                    "source_type": "expert_finding",
                    "source_id": expert_id,
                    "locator": text(chosen.get("id")) or "evidence item",
                },
                "provenance": "programmatic_grounded_evidence",
            }
        )
        represented_authors.add(expert_id)
        if len(minority) >= 8:
            break

    report["minority_opinions"] = minority
    return report


def build_claim_anchors(session: dict[str, Any]) -> list[dict[str, Any]]:
    locale = session.get("locale", "en")
    system_claims = [
        (
            "The user supplied the current task.",
            "用户提供了当前任务。",
            "user_input",
            "current_prompt",
            "question",
        ),
        (
            "No external retrieval was performed in this run.",
            "本次运行未执行外部检索。",
            "system_record",
            "run_configuration",
            "orchestrator has no retrieval tool",
        ),
    ]
    if session.get("mode") == "manual":
        system_claims.extend(
            [
                (
                    "This workflow did not generate the manual responses.",
                    "本流程没有生成这些手动回答。",
                    "system_record",
                    "manual_workflow",
                    "manual responses are fixed user submissions",
                ),
                (
                    "The Demo-assisted workflow did not retrieve or verify external sources.",
                    "该 Demo 辅助流程未检索或验证外部来源。",
                    "system_record",
                    "manual_workflow",
                    "manual comparison does not retrieve sources",
                ),
            ]
        )
    records: list[dict[str, Any]] = [
        {
            "layer": "verified_fact",
            "verification_status": "verified",
            "claim": claim_zh if locale == "zh" else claim_en,
            "basis": "Server-generated record of the run configuration.",
            "expert_id": None,
            "evidence_id": f"system-{source_id}-{index}",
            "anchor": {
                "source_type": source_type,
                "source_id": source_id,
                "locator": locator,
            },
            "self_reported": False,
        }
        for index, (
            claim_en,
            claim_zh,
            source_type,
            source_id,
            locator,
        ) in enumerate(system_claims, start=1)
    ]
    for expert in session.get("experts", []):
        if expert.get("archetype") == "chair" or expert.get("status") == "error":
            continue
        for item in (expert.get("findings") or {}).get("evidence", []):
            if not isinstance(item, dict):
                continue
            records.append(
                {
                    "layer": item.get("type", "unverified_claim"),
                    "verification_status": item.get("verification_status", "unverified"),
                    "claim": text(item.get("claim")),
                    "basis": text(item.get("basis")),
                    "expert_id": expert.get("id"),
                    "evidence_id": item.get("id"),
                    "anchor": item.get("anchor"),
                    "self_reported": bool(item.get("self_reported")),
                }
            )
    for round_item in session.get("supplemental_rounds", []):
        for response in round_item.get("responses", []):
            for item in response.get("evidence", []):
                if not isinstance(item, dict):
                    continue
                records.append(
                    {
                        "layer": item.get("type", "unverified_claim"),
                        "verification_status": item.get(
                            "verification_status", "unverified"
                        ),
                        "claim": text(item.get("claim")),
                        "basis": text(item.get("basis")),
                        "expert_id": response.get("expert_id"),
                        "evidence_id": item.get("id"),
                        "anchor": item.get("anchor"),
                        "self_reported": bool(item.get("self_reported")),
                    }
                )
    return records


def sanitize_session_evidence(session: dict[str, Any]) -> None:
    """Normalize stored evidence and reject ungrounded verified claims.

    This runs for both real and Demo sessions. It preserves already-normalized
    real evidence while curing older Demo fixtures whose free-text source labels
    could otherwise remain labelled as verified facts.
    """

    trusted: set[tuple[str, str]] = {
        ("user_input", "current_prompt"),
        ("system_record", "run_configuration"),
        ("system_record", "manual_workflow"),
        ("manual_input", "manual-responses"),
    }
    for expert in session.get("experts", []):
        if expert.get("kind") == "manual":
            trusted.add(("manual_input", str(expert.get("id"))))

    def clean_list(
        items: Any, prefix: str
    ) -> list[dict[str, Any]]:
        if not isinstance(items, list):
            return []
        cleaned: list[dict[str, Any]] = []
        for index, item in enumerate(items, start=1):
            normalized = normalize_evidence_item(
                item,
                prefix,
                index,
                trusted_sources=trusted,
            )
            if isinstance(item, dict):
                for key in (
                    "source_label",
                    "note",
                    "simulated",
                    "self_reported",
                    "anchor_rejected",
                    "rejected_anchor",
                ):
                    if key in item and key not in normalized:
                        normalized[key] = item[key]
            cleaned.append(normalized)
        return cleaned

    for expert in session.get("experts", []):
        finding = expert.get("findings")
        if isinstance(finding, dict) and isinstance(finding.get("evidence"), list):
            finding["evidence"] = clean_list(
                finding["evidence"], f"{expert.get('id', 'expert')}-sanitized"
            )
    for round_item in session.get("supplemental_rounds", []):
        if not isinstance(round_item, dict):
            continue
        for response in round_item.get("responses", []):
            if isinstance(response, dict) and isinstance(
                response.get("evidence"), list
            ):
                response["evidence"] = clean_list(
                    response["evidence"],
                    f"{response.get('expert_id', 'supplemental')}-sanitized",
                )


def apply_report_epistemics(
    report: dict[str, Any],
    session: dict[str, Any],
    *,
    sanitize_verified: bool = True,
) -> dict[str, Any]:
    records = build_claim_anchors(session)
    layers = report.setdefault("evidence_and_limitations", {})
    for key in (
        "verified_facts",
        "unverified_claims",
        "inferences",
        "value_judgements",
        "limitations",
    ):
        layers.setdefault(key, [])
    if sanitize_verified:
        trusted_claims = [
            normalize_match(record["claim"])
            for record in records
            if record["layer"] == "verified_fact"
            and record["verification_status"] == "verified"
            and isinstance(record.get("anchor"), dict)
            and record["anchor"].get("source_type")
            in TRUSTED_ANCHOR_SOURCE_TYPES
            and record["claim"]
        ]
        kept: list[str] = []
        downgraded: list[str] = []
        for fact in layers["verified_facts"]:
            normalized = normalize_match(text(fact))
            grounded = bool(
                normalized
                and any(
                    normalized in claim
                    or claim in normalized
                    or SequenceMatcher(None, normalized, claim).ratio() >= 0.72
                    for claim in trusted_claims
                )
            )
            if grounded:
                kept.append(fact)
            else:
                downgraded.append(fact)
        layers["verified_facts"] = kept
        if downgraded:
            layers["unverified_claims"] = list(
                dict.fromkeys([*downgraded, *layers["unverified_claims"]])
            )
    anchored_records = [
        record
        for record in records
        if isinstance(record.get("anchor"), dict)
        and record["anchor"].get("source_type") in TRUSTED_ANCHOR_SOURCE_TYPES
    ]
    layers.pop("anchors", None)
    report["claim_anchors"] = anchored_records
    report["fact_anchors"] = [
        record
        for record in anchored_records
        if record.get("verification_status") == "verified"
    ]
    return report


def reveal_identity_map(session: dict[str, Any]) -> dict[str, dict[str, Any]]:
    private_map = session.get("_private_identity_map") or {}
    mapping: dict[str, dict[str, Any]] = {}
    if isinstance(private_map, dict):
        for alias, row in private_map.items():
            if not isinstance(row, dict):
                continue
            mapping[str(alias)] = {
                "expert_id": row.get("expert_id"),
                "expert_name": row.get("expert_name"),
                "role": row.get("role"),
                "provider": row.get("provider"),
                "model": row.get("model"),
                "fallback_from": row.get("fallback_from"),
            }
    return mapping


def strip_private_fields(value: Any) -> Any:
    if isinstance(value, dict):
        return {
            key: strip_private_fields(item)
            for key, item in value.items()
            if not str(key).startswith("_")
        }
    if isinstance(value, list):
        return [strip_private_fields(item) for item in value]
    return value


def sanitize_public_response_body(
    body: dict[str, Any], experts: list[dict[str, Any]]
) -> dict[str, Any]:
    """Remove known author/model identities from text shown to blind reviewers."""

    identity_terms: set[str] = set()
    model_terms: set[str] = set()
    for expert in experts:
        for key in ("name", "id"):
            value = text(expert.get(key))
            if value and (
                len(value) >= 3
                or any("\u3400" <= char <= "\u9fff" for char in value)
            ):
                identity_terms.add(value)
        for key in (
            "assigned_provider",
            "assigned_model",
            "requested_provider",
            "requested_model",
            "actual_provider",
            "actual_model",
        ):
            value = text(expert.get(key))
            if len(value) >= 3:
                model_terms.add(value)
        fallback = text(expert.get("fallback_from"))
        if fallback:
            model_terms.add(fallback)
            model_terms.update(part for part in re.split(r"[/:|\s]+", fallback) if len(part) >= 3)

    def mask_string(value: str) -> str:
        cleaned = value
        for term in sorted(model_terms, key=len, reverse=True):
            cleaned = re.sub(
                rf"(?<![A-Za-z0-9_]){re.escape(term)}(?![A-Za-z0-9_])",
                "[model identity hidden]",
                cleaned,
                flags=re.IGNORECASE,
            )
        for term in sorted(identity_terms, key=len, reverse=True):
            cleaned = re.sub(
                rf"(?<![A-Za-z0-9_]){re.escape(term)}(?![A-Za-z0-9_])",
                "[anonymous participant]",
                cleaned,
                flags=re.IGNORECASE,
            )
        return cleaned

    def visit(value: Any) -> Any:
        if isinstance(value, dict):
            return {key: visit(item) for key, item in value.items()}
        if isinstance(value, list):
            return [visit(item) for item in value]
        if isinstance(value, str):
            return mask_string(value)
        return value

    return visit(body)


def public_session_view(session: dict[str, Any]) -> dict[str, Any]:
    view = strip_private_fields(copy.deepcopy(session))
    if view.get("status") in {"queued", "running", "failed"}:
        view.pop("identity_reveal", None)
        if isinstance(view.get("report"), dict):
            view["report"].pop("identity_reveal", None)
        for index, review in enumerate(view.get("cross_reviews", []), start=1):
            review["id"] = f"masked-review-{index}"
            review["reviewer_id"] = "anonymous-reviewer"
            review["reviewer_name"] = "Anonymous reviewer"
            review["target_expert_id"] = review.get("target_label")
            review["masked"] = True
        for index, relation in enumerate(view.get("relations", []), start=1):
            relation["id"] = f"masked-relation-{index}"
            for key in ("from", "to"):
                identifier = relation.get(key)
                if identifier == "chair":
                    continue
                relation[key] = "anonymous-participant"
            relation["masked"] = True
        hide_probe_identities = not view.get("is_demo") and session.get("mode") != "manual"
        for index, item in enumerate(view.get("model_comparison", []), start=1):
            if not hide_probe_identities:
                continue
            suffix = chr(64 + index) if index <= 26 else str(index)
            item["label"] = f"Model probe {suffix}"
            item["provider"] = "masked_until_reveal"
            item["model"] = "masked_until_reveal"
            item["requested_provider"] = None
            item["requested_model"] = None
            item["actual_provider"] = None
            item["actual_model"] = None
            item["expert_id"] = None
            item["expert_name"] = None
            item["role"] = None
            item["alias"] = None
            item["fallback_from"] = None
            if item.get("error"):
                item["error"] = "Provider call failed; identity details remain hidden until reveal."
            if item.get("errors"):
                item["errors"] = [
                    "Provider call failed; identity details remain hidden until reveal."
                    for _ in item["errors"]
                ]
            item["masked"] = True
        if hide_probe_identities:
            view["provider_summary"] = (
                "Real provider panel · model identities hidden until reveal"
            )
        for call in view.get("model_calls", []):
            if not isinstance(call, dict):
                continue
            call["requested_provider"] = "masked_until_reveal"
            call["requested_model"] = "masked_until_reveal"
            call["actual_provider"] = None
            call["actual_model"] = None
            call["fallback_from"] = None
            if call.get("error"):
                call["error"] = (
                    "Provider call failed; identity details remain hidden until reveal."
                )
            call["masked"] = True
        identity_tokens = _identity_tokens(session)
        if identity_tokens and not view.get("is_demo"):
            for key in ("error", "degraded_reason"):
                if isinstance(view.get(key), str) and view[key]:
                    view[key] = _redact_identity_text(view[key], identity_tokens)
            for event in view.get("events", []):
                if not isinstance(event, dict):
                    continue
                for key in ("message_zh", "message_en"):
                    if isinstance(event.get(key), str):
                        event[key] = _redact_identity_text(
                            event[key], identity_tokens
                        )
                if isinstance(event.get("meta"), dict):
                    event["meta"] = _mask_identity_values(
                        event["meta"], identity_tokens
                    )
            for index, expert in enumerate(view.get("experts", [])):
                if not isinstance(expert, dict):
                    continue
                assigned_provider = expert.get("assigned_provider")
                assigned_model = expert.get("assigned_model")
                is_manual_expert = (
                    expert.get("kind") == "manual"
                    or assigned_provider == "manual"
                )
                requested_provider = expert.get("requested_provider")
                requested_model = expert.get("requested_model")
                masked_expert = _mask_identity_values(expert, identity_tokens)
                masked_expert["assigned_provider"] = assigned_provider
                masked_expert["assigned_model"] = assigned_model
                if is_manual_expert:
                    masked_expert["requested_provider"] = requested_provider
                    masked_expert["requested_model"] = requested_model
                else:
                    masked_expert["requested_provider"] = "masked_until_reveal"
                    masked_expert["requested_model"] = "masked_until_reveal"
                    masked_expert["actual_provider"] = None
                    masked_expert["actual_model"] = None
                masked_expert["fallback_from"] = None
                for call in masked_expert.get("model_calls", []):
                    if not isinstance(call, dict):
                        continue
                    call["requested_provider"] = "masked_until_reveal"
                    call["requested_model"] = "masked_until_reveal"
                    call["actual_provider"] = None
                    call["actual_model"] = None
                    call["fallback_from"] = None
                    if call.get("error"):
                        call["error"] = (
                            "Provider call failed; identity details remain hidden until reveal."
                        )
                    call["masked"] = True
                view["experts"][index] = masked_expert
            for key in list(view):
                if key in {"question", "title", "experts"}:
                    continue
                view[key] = _mask_identity_values(view[key], identity_tokens)
    return view


def _identity_tokens(session: dict[str, Any]) -> list[str]:
    tokens: set[str] = set()
    reserved_non_model_values = {"manual", "demo"}

    def add(value: Any) -> None:
        if isinstance(value, str):
            cleaned = value.strip()
            if len(cleaned) >= 3 and cleaned.lower() not in reserved_non_model_values:
                tokens.add(cleaned)

    def is_manual_record(row: dict[str, Any]) -> bool:
        return any(
            str(row.get(key) or "").strip().lower() == "manual"
            for key in (
                "kind",
                "provider",
                "requested_provider",
                "assigned_provider",
                "actual_provider",
            )
        )

    for row in (session.get("_private_identity_map") or {}).values():
        if isinstance(row, dict) and not is_manual_record(row):
            for key in (
                "provider",
                "model",
                "requested_provider",
                "requested_model",
                "fallback_from",
            ):
                add(row.get(key))
    provider_summary = str(session.get("provider_summary") or "")
    for left, right in re.findall(
        r"([A-Za-z0-9_.-]+)\s*/\s*([A-Za-z0-9_.:-]+)", provider_summary
    ):
        add(left)
        add(right)
    for expert in session.get("experts", []):
        if isinstance(expert, dict) and not is_manual_record(expert):
            for key in (
                "assigned_provider",
                "assigned_model",
                "requested_provider",
                "requested_model",
                "actual_provider",
                "actual_model",
                "fallback_from",
            ):
                add(expert.get(key))
    for call in session.get("model_calls", []):
        if isinstance(call, dict) and not is_manual_record(call):
            for key in (
                "requested_provider",
                "requested_model",
                "actual_provider",
                "actual_model",
                "fallback_from",
            ):
                add(call.get(key))
    for item in session.get("model_comparison", []):
        if isinstance(item, dict) and not is_manual_record(item):
            for key in (
                "provider",
                "model",
                "requested_provider",
                "requested_model",
                "actual_provider",
                "actual_model",
            ):
                add(item.get(key))
    return sorted(tokens, key=len, reverse=True)


def _redact_identity_text(value: str, tokens: list[str]) -> str:
    redacted = value
    for token in tokens:
        redacted = re.sub(
            re.escape(token),
            "[identity hidden]",
            redacted,
            flags=re.IGNORECASE,
        )
    return redacted


def _mask_identity_values(value: Any, tokens: list[str]) -> Any:
    if isinstance(value, dict):
        return {
            key: _mask_identity_values(item, tokens)
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [_mask_identity_values(item, tokens) for item in value]
    if isinstance(value, str):
        return _redact_identity_text(value, tokens)
    return value
