from __future__ import annotations

from typing import Any


def _clean(value: Any) -> str:
    if value is None:
        return ""
    return str(value).replace("\r", "").strip()


def _bullets(items: list[Any]) -> list[str]:
    lines: list[str] = []
    for item in items or []:
        cleaned = _clean(item)
        if cleaned:
            lines.append(f"- {cleaned}")
    return lines or ["- None recorded."]


def _anchor_line(anchor: Any) -> str:
    if not isinstance(anchor, dict):
        return "not anchored"
    parts = [
        _clean(anchor.get("source_type")) or "unknown_source",
        _clean(anchor.get("source_id")) or "unknown_id",
    ]
    locator = _clean(anchor.get("locator"))
    label = "/".join(parts)
    return f"{label} @ {locator}" if locator else label


def _provider_pair(provider: Any, model: Any) -> str:
    provider_text = _clean(provider) or "unknown"
    model_text = _clean(model) or "unknown"
    return f"{provider_text} / {model_text}"


def render_markdown(session: dict[str, Any]) -> str:
    report = session.get("report") or {}
    interpretation = session.get("interpretation") or {}
    locale = session.get("locale", "zh")
    zh = locale == "zh"
    lines: list[str] = []
    lines.append(f"# THE COUNCIL — {_clean(session.get('title'))}")
    lines.append("")
    if session.get("is_demo"):
        lines.append(
            "> **DEMO / 模拟内容** — "
            + (
                "部分或全部专家、评审与综合内容为模拟，不是真实外部模型调用。"
                if zh
                else "Some or all expert, review and synthesis content is simulated, not a real external model call."
            )
        )
        lines.append("")
    lines.extend(
        [
            f"- **Session ID:** `{session.get('id')}`",
            f"- **Status:** {session.get('status')}",
            f"- **Mode:** {session.get('mode')}",
            f"- **Personalisation:** {session.get('personalization_mode')}",
            f"- **Saved context authorised for this run:** {str(bool(session.get('use_saved_context'))).lower()}",
            f"- **Provider summary:** {_clean(session.get('provider_summary'))}",
            f"- **Created:** {session.get('created_at')}",
            f"- **Elapsed:** {session.get('elapsed_ms', 0)} ms",
            f"- **Supplemental rounds:** {session.get('rounds_completed', 0)} / {session.get('max_rounds', 0)}",
            "",
        ]
    )
    budget = session.get("budget") or {}
    if budget:
        limits = budget.get("limits") or {}
        used = budget.get("used") or {}
        lines.extend(
            [
                "## Budget & Stop Record / 预算与终止记录",
                "",
                f"- **LLM calls:** {used.get('llm_calls', 0)} / {limits.get('max_llm_calls', '—')}",
                f"- **Tokens:** {used.get('total_tokens', 0)} / {limits.get('max_total_tokens', '—')}",
                f"- **Estimated cost (USD):** {used.get('estimated_cost_usd', 0)} / {limits.get('max_estimated_cost_usd', '—')}",
                f"- **Wall time (seconds):** {used.get('wall_seconds', 0)} / {limits.get('max_wall_seconds', '—')}",
                f"- **Budget exhausted:** {str(bool(budget.get('exhausted'))).lower()}",
                f"- **Cost data complete:** {str(bool(budget.get('cost_data_complete', True))).lower()}",
                "",
            ]
        )
        stop = session.get("stop_record")
        if isinstance(stop, dict):
            lines.extend(
                [
                    f"- **Stop reason:** `{_clean(stop.get('reason'))}`",
                    f"- **Stopped in round:** {stop.get('round', 0)}",
                    f"- **Duplicate adaptive requests:** {stop.get('duplicate_requests', 0)}",
                    f"- **Evidence gain:** {stop.get('evidence_gain', 0)}",
                    f"- **Terminated at:** {_clean(stop.get('terminated_at'))}",
                    "",
                ]
            )
    if session.get("degraded"):
        lines.append(
            f"> **DEGRADED / 降级记录:** {_clean(session.get('degraded_reason') or session.get('error'))}"
        )
        lines.append("")
    if not report or session.get("status") not in {"complete", "partial"}:
        lines.append("## No completed report")
        lines.append("")
        lines.append(
            _clean(session.get("error"))
            or "The evaluation has not reached a terminal complete or partial report."
        )
        stop = session.get("stop_record")
        if isinstance(stop, dict):
            lines.append("")
            lines.append(
                f"**Stop reason:** `{_clean(stop.get('reason'))}` · "
                f"**Round:** {stop.get('round', 0)} · "
                f"**Evidence gain:** {stop.get('evidence_gain', 0)}"
            )
        return "\n".join(lines) + "\n"

    lines.append("## Executive Summary / 执行摘要")
    lines.append("")
    for paragraph in report.get("executive_summary", []):
        lines.append(_clean(paragraph))
        lines.append("")
    lines.append("## Original Task / 原始问题")
    lines.append("")
    lines.append(f"> {_clean(report.get('original_task') or session.get('question'))}")
    lines.append("")
    lines.append("## Evaluation Criteria / 评价标准")
    lines.append("")
    lines.extend(_bullets(report.get("evaluation_criteria", [])))
    lines.append("")
    lines.append("## Expert Panel / 专家团队")
    lines.append("")
    lines.append(_clean(report.get("panel_rationale")))
    lines.append("")
    lines.append("| Role | Name | Requested Model | Actual / Fallback | Status | Demo? |")
    lines.append("|---|---|---|---|---|---|")
    for expert in session.get("experts", []):
        requested = _provider_pair(
            expert.get("requested_provider") or expert.get("assigned_provider"),
            expert.get("requested_model") or expert.get("assigned_model"),
        )
        actual = _provider_pair(
            expert.get("assigned_provider"), expert.get("assigned_model")
        )
        if expert.get("fallback_from"):
            actual += f" (fallback from {_clean(expert.get('fallback_from'))})"
        lines.append(
            "| "
            + " | ".join(
                _clean(value).replace("|", "\\|")
                for value in (
                    expert.get("role"),
                    expert.get("name"),
                    requested,
                    actual,
                    expert.get("status"),
                    "yes" if expert.get("is_demo") else "no",
                )
            )
            + " |"
        )
    lines.append("")
    lines.append("## Independent Findings & Raw Responses / 独立发现与原始回答")
    lines.append("")
    for expert in session.get("experts", []):
        if expert.get("archetype") == "chair":
            continue
        lines.append(f"### {_clean(expert.get('name'))} — {_clean(expert.get('role'))}")
        lines.append("")
        lines.append(
            f"*Provider:* `{expert.get('assigned_provider')}` / `{expert.get('assigned_model')}` · "
            f"*Requested:* `{_provider_pair(expert.get('requested_provider') or expert.get('assigned_provider'), expert.get('requested_model') or expert.get('assigned_model'))}` · "
            + (
                f"*Fallback from:* `{_clean(expert.get('fallback_from'))}` · "
                if expert.get("fallback_from")
                else ""
            )
            +
            f"*Status:* `{expert.get('status')}` · *Demo:* `{str(bool(expert.get('is_demo'))).lower()}`"
        )
        lines.append("")
        if expert.get("error"):
            lines.append(f"**Call error:** {_clean(expert['error'])}")
            lines.append("")
        raw = expert.get("raw_response")
        if raw:
            lines.append("**Pasted response (verbatim):**")
            lines.append("")
            lines.append(raw)
            lines.append("")
        finding = expert.get("findings") or {}
        if finding.get("summary"):
            lines.append(_clean(finding["summary"]))
            lines.append("")
        if finding.get("key_points"):
            lines.append("**Key points**")
            lines.extend(_bullets(finding["key_points"]))
            lines.append("")
        if finding.get("evidence"):
            lines.append("**Evidence register**")
            lines.append("")
            for item in finding["evidence"]:
                status = item.get("verification_status", "unverified")
                lines.append(
                    f"- `{item.get('type', 'unverified_claim')}` / `{status}` — "
                    f"{_clean(item.get('claim'))}  \n  *Basis:* {_clean(item.get('basis'))}"
                    + (
                        f"  \n  *Source label:* {_clean(item.get('source_label'))}"
                        if item.get("source_label")
                        else ""
                    )
                    + f"  \n  *Anchor:* {_anchor_line(item.get('anchor'))}"
                    + (
                        "  \n  *Self-reported verification was downgraded because no trusted source anchor was present.*"
                        if item.get("self_reported")
                        else ""
                    )
                )
            lines.append("")
        if finding.get("uncertainties"):
            lines.append("**Uncertainties**")
            lines.extend(_bullets(finding["uncertainties"]))
            lines.append("")
        if finding.get("recommendations"):
            lines.append("**Recommendations**")
            lines.extend(_bullets(finding["recommendations"]))
            lines.append("")
        if finding.get("assumptions"):
            lines.append("**Assumptions**")
            lines.extend(_bullets(finding["assumptions"]))
            lines.append("")

    lines.append("## Areas of Agreement / 共识区域")
    lines.append("")
    for item in report.get("agreement", []):
        lines.append(f"### {_clean(item.get('title'))}")
        lines.append("")
        lines.append(_clean(item.get("description")))
        lines.append("")
        if item.get("expert_ids"):
            lines.append("Roles: " + ", ".join(f"`{value}`" for value in item["expert_ids"]))
            lines.append("")
    lines.append("## Areas of Disagreement / 分歧区域")
    lines.append("")
    for item in report.get("disagreements", []):
        lines.append(f"### {_clean(item.get('title'))}")
        lines.append("")
        lines.append(f"**Why it matters:** {_clean(item.get('why_it_matters'))}")
        lines.append("")
        for position in item.get("positions", []):
            lines.append(
                f"- **{_clean(position.get('label'))}** "
                f"({', '.join(position.get('expert_ids', []))}): "
                f"{_clean(position.get('claim'))} *Basis:* {_clean(position.get('basis'))}"
            )
        lines.append("")
        lines.append(f"**Could resolve by:** {_clean(item.get('could_resolve_by'))}")
        lines.append("")
    lines.append("## Minority Opinions / 少数派观点")
    lines.append("")
    for item in report.get("minority_opinions", []):
        lines.append(f"### {_clean(item.get('title'))}")
        lines.append("")
        lines.append(_clean(item.get("position")))
        lines.append("")
        lines.append(f"**Why retained:** {_clean(item.get('why_retained'))}")
        lines.append("")
    lines.append("## Overlooked Alternatives / 被忽略的替代方案")
    lines.append("")
    for item in report.get("overlooked_alternatives", []):
        lines.append(
            f"- **{_clean(item.get('title'))}** — {_clean(item.get('description'))} "
            f"({', '.join(item.get('proposed_by', []))})"
        )
    lines.append("")
    lines.append("## Anonymous Cross-Review Record / 匿名交叉评审记录")
    lines.append("")
    for review in session.get("cross_reviews", []):
        lines.append(
            f"- `{review.get('reviewer_name')}` reviewed `{review.get('target_label')}` "
            f"with stance `{review.get('stance')}`: {_clean(review.get('summary'))}"
        )
        for flag_item in review.get("flags", []):
            lines.append(
                f"  - `{flag_item.get('type')}` ({flag_item.get('severity')}): "
                f"{_clean(flag_item.get('critique'))}"
            )
    lines.append("")
    if session.get("model_comparison"):
        lines.append("## Model Comparison / 模型比较")
        lines.append("")
        for item in session["model_comparison"]:
            lines.append(
                f"### {_clean(item.get('label'))}"
            )
            lines.append("")
            requested = _provider_pair(
                item.get("requested_provider") or item.get("provider"),
                item.get("requested_model") or item.get("model"),
            )
            actual = _provider_pair(item.get("provider"), item.get("model"))
            lines.append(
                f"*Status:* `{_clean(item.get('status') or 'unknown')}` · "
                f"*Requested:* `{requested}` · "
                f"*Actual:* `{actual}` · "
                + (
                    f"*Fallback from:* `{_clean(item.get('fallback_from'))}` · "
                    if item.get("fallback_from")
                    else ""
                )
                +
                f"*Response time:* {item.get('response_time_ms', 0)} ms · "
                f"*Demo:* `{str(bool(item.get('is_demo'))).lower()}`"
            )
            lines.append("")
            if item.get("error"):
                lines.append(f"**Failure:** {_clean(item.get('error'))}")
                lines.append("")
            if item.get("errors"):
                lines.extend(_bullets(item.get("errors", [])))
                lines.append("")
            lines.append(_clean(item.get("role_basis")))
            lines.append("")
            lines.append(_clean(item.get("raw_summary")))
            lines.append("")
            lines.append("**Coverage**")
            lines.extend(_bullets(item.get("coverage", [])))
            lines.append("")
            lines.append("**Main claims**")
            lines.extend(_bullets(item.get("main_claims", [])))
            lines.append("")
            lines.append(f"**Evidence note:** {_clean(item.get('evidence_note'))}")
            lines.append("")
            lines.append("**Omissions**")
            lines.extend(_bullets(item.get("omissions", [])))
            lines.append("")
            rating = item.get("human_rating")
            if rating:
                lines.append(
                    "**Human rating:** "
                    f"coverage {rating.get('coverage')} / 5 · "
                    f"accuracy {rating.get('accuracy')} / 5 · "
                    f"evidence {rating.get('evidence')} / 5 · "
                    f"diversity {rating.get('diversity')} / 5"
                )
                if rating.get("notes"):
                    lines.append(f"\n{_clean(rating.get('notes'))}")
                lines.append("")
    calls = session.get("model_calls") or []
    if calls:
        lines.append("## Model Call Ledger / 模型调用账本")
        lines.append("")
        lines.append(
            "| Stage | Requested | Actual | Status | Attempts | Fallback from | Latency (ms) | Tokens | Cost (USD) | Error |"
        )
        lines.append("|---|---|---|---|---:|---|---:|---:|---:|---|")
        for call in calls:
            usage = call.get("usage") or {}
            tokens = usage.get("total_tokens")
            if tokens is None:
                tokens = int(usage.get("prompt_tokens", 0) or 0) + int(
                    usage.get("completion_tokens", 0) or 0
                )
            cells = [
                _clean(call.get("stage")),
                _provider_pair(
                    call.get("requested_provider"), call.get("requested_model")
                ),
                _provider_pair(
                    call.get("actual_provider"), call.get("actual_model")
                ),
                _clean(call.get("status")),
                str(call.get("attempts", 1)),
                _clean(call.get("fallback_from")) or "—",
                str(call.get("latency_ms", 0)),
                str(tokens),
                (
                    str(call.get("estimated_cost"))
                    if call.get("estimated_cost") is not None
                    else "unknown"
                ),
                _clean(call.get("error")) or "—",
            ]
            lines.append(
                "| "
                + " | ".join(cell.replace("|", "\\|") for cell in cells)
                + " |"
            )
        lines.append("")
    lines.append("## Bias Analysis / 偏见分析")
    lines.append("")
    lines.extend(_bullets(report.get("bias_analysis", [])))
    lines.append("")
    audit = session.get("bias_audit") or {}
    if audit.get("findings"):
        lines.append("| Bias | Assessment | Text basis | Uncertainty |")
        lines.append("|---|---|---|---|")
        for item in audit["findings"]:
            lines.append(
                "| "
                + " | ".join(
                    _clean(item.get(key, "")).replace("|", "\\|")
                    for key in ("label", "assessment", "text_basis", "uncertainty")
                )
                + " |"
            )
        lines.append("")
        if audit.get("method_note"):
            lines.append(f"*Method note:* {_clean(audit['method_note'])}")
            lines.append("")
    lines.append("## Evidence and Limitations / 证据与局限")
    lines.append("")
    evidence = report.get("evidence_and_limitations") or {}
    sections = [
        ("Verified facts", "verified_facts"),
        ("Unverified claims", "unverified_claims"),
        ("Inferences", "inferences"),
        ("Value judgements", "value_judgements"),
        ("Limitations", "limitations"),
    ]
    for label, key in sections:
        lines.append(f"### {label}")
        lines.extend(_bullets(evidence.get(key, [])))
        lines.append("")
    fact_anchors = report.get("fact_anchors") or []
    claim_anchors = report.get("claim_anchors") or []
    if fact_anchors or claim_anchors:
        lines.append("### Anchored claims")
        lines.append("")
        lines.append("| Layer | Status | Claim | Anchor | Self-reported? |")
        lines.append("|---|---|---|---|---|")
        for record in claim_anchors or fact_anchors:
            cells = [
                _clean(record.get("layer")),
                _clean(record.get("verification_status")),
                _clean(record.get("claim")),
                _anchor_line(record.get("anchor")),
                "yes" if record.get("self_reported") else "no",
            ]
            lines.append(
                "| "
                + " | ".join(cell.replace("|", "\\|") for cell in cells)
                + " |"
            )
        lines.append("")
    lines.append("## Recommended Actions / 建议行动")
    lines.append("")
    for action in report.get("recommended_actions", []):
        lines.append(
            f"- **[{_clean(action.get('priority')).upper()}] {_clean(action.get('title'))}** — "
            f"{_clean(action.get('description'))}  \n  *Trade-off:* {_clean(action.get('tradeoff'))}"
        )
    lines.append("")
    lines.append("## What Could Change the Conclusion / 什么会改变结论")
    lines.extend(_bullets(report.get("what_could_change_conclusion", [])))
    lines.append("")
    lines.append("## Unresolved Questions / 未解决问题")
    lines.extend(_bullets(report.get("unresolved_questions", [])))
    lines.append("")
    personalisation = report.get("personalisation")
    if personalisation:
        lines.append("## Before / After Personalisation / 个性化前后对照")
        lines.append("")
        frozen = session.get("objective_candidate_set") or {}
        if frozen:
            lines.append(
                f"*Frozen objective candidate set:* `{len(frozen.get('baseline_option_ids', []))}` "
                f"option(s), hash `{_clean(frozen.get('baseline_hash'))}`, frozen at "
                f"`{_clean(frozen.get('frozen_at'))}`, policy `{_clean(frozen.get('policy'))}`."
            )
            lines.append("")
        lines.append(
            f"*Programmatic verification:* "
            f"baseline hash `{_clean(personalisation.get('baseline_hash'))}` · "
            f"after hash `{_clean(personalisation.get('after_hash'))}` · "
            f"set equal `{str(bool(personalisation.get('set_equal'))).lower()}` · "
            f"verified preserved `{personalisation.get('verified_preserved_count', 0)}/"
            f"{personalisation.get('total', 0)}` · "
            f"restored omitted IDs `{', '.join(personalisation.get('restored_option_ids', [])) or 'none'}` · "
            f"removed unknown IDs `{', '.join(personalisation.get('removed_unknown_ids', [])) or 'none'}`."
        )
        lines.append("")
        lines.append(f"**Before:** {_clean(personalisation.get('before_label'))}")
        lines.append("")
        lines.append(f"**After:** {_clean(personalisation.get('after_label'))}")
        lines.append("")
        lines.append("| Option | Before | After | Summary |")
        lines.append("|---|---:|---:|---|")
        for option in personalisation.get("options", []):
            lines.append(
                f"| {_clean(option.get('label')).replace('|', '/')} | "
                f"{option.get('rank_before')} | {option.get('rank_after')} | "
                f"{_clean(option.get('summary')).replace('|', '/')} |"
            )
        lines.append("")
        for change in personalisation.get("changes", []):
            lines.append(
                f"- `{change.get('option_id')}`: {change.get('from_rank')} → {change.get('to_rank')} — "
                f"{_clean(change.get('reason'))}"
            )
        lines.extend(["", f"**Disclosure:** {_clean(personalisation.get('disclosure'))}", ""])
    revealed = (
        report.get("identity_reveal")
        or session.get("identity_reveal")
    )
    if isinstance(revealed, dict) and session.get("status") in {"complete", "partial"}:
        mapping = revealed.get("mapping") or {}
        lines.append("## Identity Reveal / 匿名答案解盲映射")
        lines.append("")
        lines.append(f"*Revealed at:* {_clean(revealed.get('revealed_at'))}")
        lines.append("")
        lines.append(f"*Reason:* {_clean(revealed.get('reason'))}")
        lines.append("")
        if mapping:
            lines.append("| Anonymous alias | Expert | Role | Requested / Actual model | Fallback from |")
            lines.append("|---|---|---|---|---|")
            for alias, row in mapping.items():
                cells = [
                    _clean(alias),
                    _clean(row.get("expert_name")),
                    _clean(row.get("role")),
                    _provider_pair(row.get("provider"), row.get("model")),
                    _clean(row.get("fallback_from")) or "—",
                ]
                lines.append(
                    "| "
                    + " | ".join(cell.replace("|", "\\|") for cell in cells)
                    + " |"
                )
            lines.append("")
    elif session.get("status") in {"complete", "partial"}:
        lines.append("## Identity Reveal / 匿名答案解盲映射")
        lines.append("")
        lines.append("No private identity mapping was recorded for this session.")
        lines.append("")
    lines.append("## Supplemental Rounds / 补充评估")
    if session.get("supplemental_rounds"):
        for round_item in session["supplemental_rounds"]:
            lines.append(f"### Supplemental round {round_item.get('round')}")
            lines.append(_clean(round_item.get("trigger")))
            lines.append("")
            for response in round_item.get("responses", []):
                lines.append(f"- **{_clean(response.get('expert_name'))}:** {_clean(response.get('summary'))}")
                for point in response.get("key_points", []):
                    lines.append(f"  - {_clean(point)}")
            lines.append("")
    else:
        lines.extend(["No supplemental round was executed.", ""])
    if session.get("special_rounds"):
        lines.append("## Special Inquiries / 特别评估与追问")
        lines.append("")
        for round_item in session["special_rounds"]:
            lines.append(f"### {_clean(round_item.get('title'))}")
            lines.append("")
            lines.append(
                f"*Action:* `{_clean(round_item.get('action'))}` · "
                f"*Created:* {_clean(round_item.get('created_at'))} · "
                f"*Demo:* `{str(bool(round_item.get('responses') and round_item['responses'][0].get('is_demo'))).lower()}`"
            )
            lines.append("")
            lines.append(f"**Prompt:** {_clean(round_item.get('prompt')) or '—'}")
            lines.append("")
            for response in round_item.get("responses", []):
                lines.append(
                    f"#### {_clean(response.get('expert_name'))} — {_clean(response.get('role'))}"
                )
                lines.append("")
                lines.append(_clean(response.get("summary")))
                lines.append("")
                if response.get("points"):
                    lines.extend(_bullets(response["points"]))
                    lines.append("")
                if response.get("uncertainties"):
                    lines.append("**Uncertainties**")
                    lines.extend(_bullets(response["uncertainties"]))
                    lines.append("")
    if session.get("context_manifest"):
        lines.append("## Context Manifest / 上下文清单")
        lines.append("")
        lines.append("| Stage | Recipient | Given | Withheld | Reason |")
        lines.append("|---|---|---|---|---|")
        for manifest in session["context_manifest"]:
            cells = [
                _clean(manifest.get("stage")),
                _clean(manifest.get("recipient")),
                "; ".join(_clean(value) for value in manifest.get("items_given", [])),
                "; ".join(
                    _clean(value) for value in manifest.get("items_withheld", [])
                ),
                _clean(manifest.get("reason")),
            ]
            lines.append(
                "| "
                + " | ".join(cell.replace("|", "\\|").replace("\n", " ") for cell in cells)
                + " |"
            )
        lines.append("")
    lines.append("## Decision Record / 决策记录")
    lines.extend(_bullets(report.get("decision_record", [])))
    lines.append("")
    lines.append("---")
    lines.append(
        "Generated locally by THE COUNCIL. Evidence labels and uncertainty are part of the record; "
        "do not treat a fluent answer as verified fact."
    )
    return "\n".join(lines).strip() + "\n"

