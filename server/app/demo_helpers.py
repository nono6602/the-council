from __future__ import annotations

from typing import Any

from .storage import utc_now

Pair = tuple[str, str]


def t(en: str, zh: str) -> dict[str, str]:
    return {"en": en, "zh": zh}


def texts(*pairs: Pair) -> list[dict[str, str]]:
    return [t(en, zh) for en, zh in pairs]


def evidence(
    item_id: str,
    kind: str,
    claim: Pair,
    basis: Pair,
    *,
    status: str = "unverified",
    source_label: str | None = None,
    note: Pair | None = None,
    anchor: dict[str, str] | None = None,
) -> dict[str, Any]:
    prompt_anchored = bool(
        source_label
        and (
            "prompt" in source_label.lower()
            or "用户" in source_label
            or "question" in source_label.lower()
        )
    )
    resolved_anchor = anchor or (
        {
            "source_type": "user_input",
            "source_id": "current_prompt",
            "locator": source_label or "question",
        }
        if prompt_anchored
        else {
            "source_type": "demo_simulation",
            "source_id": item_id,
            "locator": "Handcrafted Demo preset; not externally retrieved or independently verified.",
        }
    )
    item: dict[str, Any] = {
        "id": item_id,
        "type": kind,
        "claim": t(*claim),
        "basis": t(*basis),
        "verification_status": status,
        "anchor": resolved_anchor,
        "simulated": not prompt_anchored,
    }
    if source_label:
        item["source_label"] = source_label
    if note:
        item["note"] = t(*note)
    return item


def finding(
    summary: Pair,
    key_points: list[Pair],
    evidence_items: list[dict[str, Any]],
    uncertainties: list[Pair],
    recommendations: list[Pair],
    assumptions: list[Pair],
) -> dict[str, Any]:
    return {
        "summary": t(*summary),
        "key_points": [t(*item) for item in key_points],
        "evidence": evidence_items,
        "uncertainties": [t(*item) for item in uncertainties],
        "recommendations": [t(*item) for item in recommendations],
        "assumptions": [t(*item) for item in assumptions],
    }


def flag(
    flag_type: str,
    claim: Pair,
    critique: Pair,
    severity: str = "moderate",
) -> dict[str, Any]:
    return {
        "type": flag_type,
        "target_claim": t(*claim),
        "critique": t(*critique),
        "severity": severity,
    }


def cross_review(
    review_id: str,
    reviewer_id: str,
    reviewer_name: str,
    target_id: str,
    target_label: str,
    stance: str,
    summary: Pair,
    flags: list[dict[str, Any]],
    round_number: int = 1,
) -> dict[str, Any]:
    return {
        "id": review_id,
        "reviewer_id": reviewer_id,
        "reviewer_name": reviewer_name,
        "target_expert_id": target_id,
        "target_label": target_label,
        "stance": stance,
        "summary": t(*summary),
        "flags": flags,
        "round": round_number,
        "is_demo": True,
    }


def bias_finding(
    bias: str,
    label: Pair,
    assessment: str,
    basis: Pair,
    rationale: Pair,
    uncertainty: Pair,
) -> dict[str, Any]:
    return {
        "bias": bias,
        "label": t(*label),
        "assessment": assessment,
        "text_basis": t(*basis),
        "rationale": t(*rationale),
        "uncertainty": t(*uncertainty),
    }


BIAS_LABELS: dict[str, Pair] = {
    "sycophancy": ("Sycophancy", "迎合倾向"),
    "confirmation_bias": ("Confirmation bias", "确认偏误"),
    "anchoring_bias": ("Anchoring bias", "锚定效应"),
    "over_personalisation": ("Over-personalisation", "过度个性化"),
    "premature_closure": ("Premature closure", "过早收敛"),
    "groupthink": ("Groupthink", "群体思维"),
    "automation_bias": ("Automation bias", "自动化偏误"),
    "false_consensus": ("False consensus", "虚假共识"),
}


def make_bias_audit(
    rows: dict[str, tuple[str, Pair, Pair, Pair]], case_note: Pair
) -> dict[str, Any]:
    findings: list[dict[str, Any]] = []
    for key in BIAS_LABELS:
        assessment, basis, rationale, uncertainty = rows[key]
        findings.append(
            bias_finding(
                key,
                BIAS_LABELS[key],
                assessment,
                basis,
                rationale,
                uncertainty,
            )
        )
    return {
        "summary": t(
            "The audit uses qualitative evidence from the answers and cross-reviews. "
            "It reports clues and uncertainty, not pseudo-precise bias percentages.",
            "本次审查依据回答文本与交叉评审给出定性判断；只报告线索与不确定性，不制造看似精确的偏见百分比。",
        ),
        "findings": findings,
        "method_note": t(
            "Each assessment names the text it relies on. 'Possible' means a pattern "
            "is visible but not established; 'insufficient evidence' is used when the "
            "workflow cannot observe the claimed behaviour.",
            "每项判断均注明对应文本依据。“可能存在”表示看到模式但尚不能确认；"
            "流程无法观察的行为会明确标为“证据不足”。",
        ),
        "is_demo": True,
        "case_note": t(*case_note),
    }


def permanent_specs() -> list[dict[str, Any]]:
    return [
        {
            "id": "explorer",
            "name": "Noor Vale",
            "role": t("The Explorer", "探索者"),
            "kind": "permanent",
            "archetype": "explorer",
            "initials": "NV",
            "accent": "moss",
            "expertise": texts(
                ("Cross-domain alternatives", "跨领域替代方案"),
                ("Reframing and lateral search", "重新框定与横向探索"),
            ),
            "objectives": texts(
                ("Find overlooked options beyond the prompt's frame", "寻找问题框架之外被忽略的选项"),
                ("Propose tests that could falsify the emerging consensus", "提出能够证伪主流共识的检验"),
            ),
            "selection_reason": t(
                "Permanent reviewer who widens the option space before closure.",
                "常驻评审者，负责在结论收束前扩展可能性空间。",
            ),
        },
        {
            "id": "critic",
            "name": "Elias Voss",
            "role": t("The Critic", "质疑者"),
            "kind": "permanent",
            "archetype": "critic",
            "initials": "EV",
            "accent": "burgundy",
            "expertise": texts(
                ("Argument stress-testing", "论证压力测试"),
                ("Assumptions and counter-cases", "假设审查与反例"),
            ),
            "objectives": texts(
                ("Challenge the strongest claim rather than a straw man", "挑战最强论证而非稻草人"),
                ("Expose logical tension, weak links and missing counter-evidence", "揭示逻辑张力、薄弱环节与缺失的反证"),
            ),
            "selection_reason": t(
                "Permanent reviewer responsible for adversarial reasoning.",
                "常驻评审者，提供系统性的反方视角与对抗性论证。",
            ),
        },
        {
            "id": "auditor",
            "name": "Imani Park",
            "role": t("The Auditor", "证据审计员"),
            "kind": "permanent",
            "archetype": "auditor",
            "initials": "IP",
            "accent": "slate",
            "expertise": texts(
                ("Evidence quality and provenance", "证据质量与来源"),
                ("Claims, uncertainty and bias audit", "主张核验、不确定性与偏见审查"),
            ),
            "objectives": texts(
                ("Separate verified facts from claims, inferences and values", "区分已核实事实、未核实主张、推论与价值判断"),
                ("Flag unsupported claims and perform the eight-bias audit", "标记无依据主张并执行八类偏见审查"),
            ),
            "selection_reason": t(
                "Permanent reviewer who checks epistemic status and audits bias.",
                "常驻评审者，负责证据分层与组偏见审查。",
            ),
        },
        {
            "id": "outsider",
            "name": "Theo Arden",
            "role": t("The Outsider", "局外观察者"),
            "kind": "permanent",
            "archetype": "outsider",
            "initials": "TA",
            "accent": "clay",
            "expertise": texts(
                ("Naive-question reframing", "陌生视角重述"),
                ("Values and missing stakeholder lenses", "价值判断与利益相关者遗漏"),
            ),
            "objectives": texts(
                ("Analyse the task without the user's biography or prior conversation", "不读取用户背景与历史对话进行独立分析"),
                ("Notice what insiders may have normalised", "发现内部专家习以为常的盲点"),
            ),
            "selection_reason": t(
                "Permanent context-isolated reviewer who tests insiders' assumptions.",
                "常驻隔离评审者，用陌生观察者视角检验专家惯性。",
            ),
        },
    ]


def chair_spec() -> dict[str, Any]:
    return {
        "id": "chair",
        "name": "Sora Bell",
        "role": t("The Chair", "主席"),
        "kind": "permanent",
        "archetype": "chair",
        "initials": "SB",
        "accent": "ink",
        "expertise": texts(
            ("Deliberation design", "审议流程设计"),
            ("Synthesis and conflict mapping", "综合分析与冲突整理"),
        ),
        "objectives": texts(
            ("Preserve reasoned disagreement", "保留有依据的分歧"),
            ("Decide whether another round adds value", "判断补充评估是否真正增加价值"),
        ),
        "selection_reason": t(
            "Coordinates the panel, decides bounded follow-up and synthesises without majority voting.",
            "协调专家团队、决定有边界的补充评估，并在不诉诸多数投票的前提下综合报告。",
        ),
    }


def default_profile(locale: str) -> dict[str, Any]:
    return {
        "mode": "objective_first",
        "preferences": ["I prefer stability"] if locale == "en" else ["我更看重稳定性"],
        "background": [],
        "hard_constraints": [],
        "priorities": ["stability"] if locale == "en" else ["稳定性"],
        "current_stance": "",
        "consent_to_use": False,
        "updated_at": utc_now(),
    }

