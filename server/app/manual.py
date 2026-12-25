from __future__ import annotations

import math
import re
from collections import Counter
from typing import Any

from .demo_helpers import evidence, finding, permanent_specs, chair_spec
from .demo_data import localize
from .normalizers import split_text_points
from .storage import utc_now

EVIDENCE_PATTERNS = [
    r"\b(?:source|sources|study|studies|research|evidence|data|citation|cited|dataset|survey|report)\b",
    r"\b(?:according to|for example|for instance|statistics|percent|%)\b",
    r"\bhttps?://\S+",
    r"(?:来源|研究|证据|数据|调查|报告|引用|统计|例如|根据|文献)",
]
UNCERTAINTY_PATTERNS = [
    r"\b(?:maybe|perhaps|possibly|uncertain|unknown|depends|limitation|limitations|cannot|not enough|context|assumption)\b",
    r"(?:可能|不确定|取决于|未知|局限|缺少|假设|尚未|无法确定|需要更多)",
]
RECOMMENDATION_PATTERNS = [
    r"\b(?:should|recommend|consider|try|next step|action|start|measure|test|compare)\b",
    r"(?:建议|应考虑|下一步|可以尝试|需要|先|比较|测量|验证)",
]
COVERAGE_HINTS = {
    "options or alternatives": r"\b(?:option|alternative|instead|either|both|choice|path)\b|替代|选项|路径",
    "trade-offs or risks": r"\b(?:risk|trade-?off|cost|downside|harm|limitation)\b|风险|权衡|代价|局限",
    "evidence or reasoning": r"\b(?:because|evidence|reason|data|study|research)\b|因为|证据|数据|研究",
    "next steps": r"\b(?:should|recommend|next|measure|test|action)\b|建议|下一步|行动",
    "stakeholders or values": r"\b(?:people|user|community|value|equity|access|fair)\b|人|用户|价值|公平|可及",
}
COVERAGE_HINT_ZH = {
    "options or alternatives": "选项或替代方案",
    "trade-offs or risks": "权衡或风险",
    "evidence or reasoning": "证据或推理",
    "next steps": "下一步行动",
    "stakeholders or values": "利益相关者或价值",
}


def _choose(locale: str, en: str, zh: str) -> str:
    return zh if locale == "zh" else en


def _word_count(content: str) -> int:
    cjk = len(re.findall(r"[\u3400-\u9fff]", content))
    latin = len(re.findall(r"\b[\w’'-]+\b", content))
    return cjk + latin


def _marker_hits(content: str, patterns: list[str]) -> list[str]:
    labels: list[str] = []
    lower = content.lower()
    for pattern in patterns:
        matches = re.findall(pattern, lower, flags=re.IGNORECASE)
        for match in matches:
            label = match if isinstance(match, str) else match[0]
            label = label.strip()
            if label and label not in labels:
                labels.append(label)
    return labels[:8]


def _coverage_markers(content: str, criteria: list[str], locale: str = "en") -> list[str]:
    lower = content.lower()
    markers: list[str] = []
    for criterion in criteria:
        words = [
            word
            for word in re.findall(r"[\w\u3400-\u9fff]+", criterion.lower())
            if len(word) >= 3 or re.search(r"[\u3400-\u9fff]", word)
        ]
        if any(word in lower for word in words):
            markers.append(criterion[:90])
    for label, pattern in COVERAGE_HINTS.items():
        if re.search(pattern, lower, flags=re.IGNORECASE):
            markers.append(COVERAGE_HINT_ZH.get(label, label) if locale == "zh" else label)
    return list(dict.fromkeys(markers))[:8]


def _structure_note(content: str, locale: str = "en") -> str:
    paragraphs = len([p for p in re.split(r"\n\s*\n", content.strip()) if p.strip()])
    bullet_lines = len(re.findall(r"(?m)^\s*(?:[-*•]|\d+[.)])\s+", content))
    headings = len(re.findall(r"(?m)^\s*#{1,4}\s+", content))
    words = _word_count(content)
    if locale == "zh":
        return (
            f"{words} 字/词，分属 {paragraphs} 个段落、{bullet_lines} 个列表项、"
            f"{headings} 个 Markdown 标题。"
        )
    return (
        f"{words} words across {paragraphs} paragraph(s), {bullet_lines} bullet(s), "
        f"{headings} Markdown heading(s)."
    )


def compare_manual_responses(
    responses: list[dict[str, Any]], criteria: list[str], locale: str = "en"
) -> dict[str, Any]:
    cleaned_responses: list[dict[str, Any]] = []
    for response in responses:
        content = response["content"].strip()
        evidence_markers = _marker_hits(content, EVIDENCE_PATTERNS)
        uncertainty_markers = _marker_hits(content, UNCERTAINTY_PATTERNS)
        cleaned_responses.append(
            {
                "label": response["label"].strip(),
                "platform": response.get("platform", "Manual").strip() or "Manual",
                "word_count": _word_count(content),
                "coverage_markers": _coverage_markers(content, criteria, locale),
                "evidence_markers": evidence_markers,
                "uncertainty_markers": uncertainty_markers,
                "structural_note": _structure_note(content, locale),
            }
        )
    return {
        "responses": cleaned_responses,
        "criteria": criteria,
        "note": _choose(
            locale,
            "These are transparent lexical indicators, not accuracy scores. Human review is required: markers can be gamed and absence does not prove weak evidence.",
            "这些是透明的词汇指标，不是准确率评分。仍需人工评审：关键词可能被刻意使用，未出现关键词也不等于缺少证据。",
        ),
    }


def build_manual_expert(response: dict[str, Any], index: int, locale: str) -> dict[str, Any]:
    content = response["content"].strip()
    label = response["label"].strip()
    platform = (response.get("platform") or "Manual").strip()
    points = split_text_points(content, limit=6)
    if not points:
        points = [content[:600]]
    evidence_markers = _marker_hits(content, EVIDENCE_PATTERNS)
    uncertainty_markers = _marker_hits(content, UNCERTAINTY_PATTERNS)
    rec_lines = [
        sentence
        for sentence in split_text_points(content, limit=20)
        if re.search("|".join(RECOMMENDATION_PATTERNS), sentence, flags=re.I)
    ][:4]
    summary = content if len(content) <= 700 else content[:697].rstrip() + "…"
    assumptions = [
        _choose(
            locale,
            "This finding is derived only from the text the user pasted; the platform label is self-reported.",
            "本分析仅依据用户粘贴的文本；平台标签由用户自行提供。",
        )
    ]
    uncertainties = uncertainty_markers[:6] or [
        _choose(
            locale,
            "No uncertainty markers were detected; this does not prove the answer is certain or verified.",
            "文本中未检测到不确定性措辞；这不代表回答已被验证或确定。",
        )
    ]
    evidence_items = [
        evidence(
            f"manual-{index}-e1",
            "verified_fact",
            (
                f"The user submitted a response labelled '{label}'.",
                f"用户提交了标记为“{label}”的回答。",
            ),
            (
                "Directly present in the manual import payload.",
                "直接来自手动导入内容。",
            ),
            status="verified",
            source_label="User-submitted manual response",
            anchor={
                "source_type": "manual_input",
                "source_id": f"manual-{index}",
                "locator": "submitted response label",
            },
        ),
        evidence(
            f"manual-{index}-e2",
            "unverified_claim",
            (
                "The substantive claims inside the pasted answer have not been externally verified.",
                "粘贴回答中的实质主张尚未经过外部核实。",
            ),
            (
                f"Detected {len(evidence_markers)} lexical evidence marker(s), but manual comparison does not retrieve or authenticate sources.",
                f"检测到 {len(evidence_markers)} 个证据类词汇，但手动比较不检索或认证来源。",
            ),
        ),
        evidence(
            f"manual-{index}-e3",
            "inference",
            (
                "The text's coverage and structure can be compared, but correctness requires independent review.",
                "可以比较文本覆盖范围与结构，但正确性仍需独立核查。",
            ),
            (
                "Methodological boundary of lexical comparison.",
                "词汇比较的方法边界。",
            ),
        ),
    ]
    accent = ["moss", "ochre", "burgundy", "slate", "clay", "ink"][index % 6]
    initials_parts = [part for part in re.split(r"\W+", label) if part]
    initials = "".join(part[:1] for part in initials_parts[:2]).upper() or f"R{index}"
    return {
        "id": f"manual-{index}",
        "name": label,
        "role": _choose(
            locale,
            f"Manual response · {platform}",
            f"手动导入回答 · {platform}",
        ),
        "kind": "manual",
        "archetype": "manual",
        "initials": initials[:2],
        "accent": accent,
        "expertise": [_choose(locale, "User-submitted response", "用户提交的回答")],
        "objectives": [
            _choose(
                locale,
                "Preserve the pasted answer exactly for side-by-side human review.",
                "原样保留粘贴回答，供并排人工评审。",
            )
        ],
        "assigned_provider": "manual",
        "assigned_model": platform,
        "status": "complete",
        "selection_reason": _choose(
            locale,
            "Added because the user explicitly supplied it in Manual Comparison mode; it is not an AI-generated expert call.",
            "用户在手动比较模式中明确提交，用于并排评审；它不是 AI 生成的专家调用。",
        ),
        "context_received": [
            _choose(locale, "Only its own pasted text", "仅自身粘贴文本")
        ],
        "findings": {
            "summary": summary,
            "key_points": points,
            "evidence": localize(evidence_items, locale),
            "uncertainties": uncertainties,
            "recommendations": rec_lines
            or [
                _choose(
                    locale,
                    "Check the main claims against primary sources before relying on them.",
                    "依赖主要主张前，先用一手来源核查。",
                )
            ],
            "assumptions": assumptions,
        },
        "response_time_ms": 0,
        "is_demo": False,
        "raw_response": content,
    }


def build_manual_comparisons(
    responses: list[dict[str, Any]],
    criteria: list[str],
    locale: str,
) -> list[dict[str, Any]]:
    metrics = compare_manual_responses(responses, criteria, locale)
    comparisons: list[dict[str, Any]] = []
    for index, (response, metric) in enumerate(
        zip(responses, metrics["responses"], strict=True), start=1
    ):
        content = response["content"].strip()
        points = split_text_points(content, limit=5) or [content[:500]]
        comparisons.append(
            {
                "id": f"manual-model-{index}",
                "label": metric["label"],
                "provider": "manual",
                "model": metric["platform"],
                "role_basis": _choose(
                    locale,
                    "User-submitted text. This is not a model call and the system did not generate it.",
                    "用户提交文本。这不是模型调用，系统没有生成该回答。",
                ),
                "response_time_ms": 0,
                "raw_summary": content
                if len(content) <= 900
                else content[:897].rstrip() + "…",
                "coverage": metric["coverage_markers"]
                or [_choose(locale, "No explicit coverage markers detected", "未检测到明确覆盖标记")],
                "main_claims": points[:4],
                "evidence_note": _choose(
                    locale,
                    (
                        f"Lexical markers: {', '.join(metric['evidence_markers'][:5]) or 'none detected'}. "
                        f"Uncertainty markers: {', '.join(metric['uncertainty_markers'][:5]) or 'none detected'}. "
                        "Sources were not verified."
                    ),
                    (
                        f"证据类词汇：{', '.join(metric['evidence_markers'][:5]) or '未检测到'}；"
                        f"不确定性词汇：{', '.join(metric['uncertainty_markers'][:5]) or '未检测到'}。"
                        "来源未经核实。"
                    ),
                ),
                "omissions": [_choose(locale, "Requires human review; lexical markers cannot prove omission.", "需人工评审；词汇指标不能证明遗漏。")],
                "is_demo": False,
            }
        )
    return comparisons


def _lexical_jaccard(texts: list[str]) -> float:
    if len(texts) < 2:
        return 0.0
    token_sets: list[set[str]] = []
    for content in texts:
        tokens = set(re.findall(r"[a-zA-Z]{3,}|[\u3400-\u9fff]{2,}", content.lower()))
        token_sets.append(tokens)
    if not token_sets:
        return 0.0
    union = set().union(*token_sets)
    if not union:
        return 0.0
    # Minimum pairwise overlap is more informative than all-response overlap.
    similarities: list[float] = []
    for idx, left in enumerate(token_sets):
        for right in token_sets[idx + 1 :]:
            pair_union = left | right
            if pair_union:
                similarities.append(len(left & right) / len(pair_union))
    return round(sum(similarities) / len(similarities), 3) if similarities else 0.0


def build_manual_demo_content(
    question: str,
    responses: list[dict[str, Any]],
    criteria: list[str],
    locale: str,
    personalization_mode: str,
) -> dict[str, Any]:
    """Build an honest Demo-assisted review of user-pasted responses."""
    if not criteria:
        criteria = [
            _choose(locale, "Coverage of the question", "对问题的覆盖范围"),
            _choose(locale, "Evidence and source clarity", "证据与来源清晰度"),
            _choose(locale, "Reasoning and trade-offs", "推理与权衡"),
            _choose(locale, "Uncertainty and limits", "不确定性与边界"),
            _choose(locale, "Actionability and human agency", "可行动性与用户自主"),
        ]
    metrics = compare_manual_responses(responses, criteria, locale)
    metric_rows = metrics["responses"]
    manual_experts = [
        build_manual_expert(response, idx, locale)
        for idx, response in enumerate(responses, start=1)
    ]
    answer_label_by_id = {
        f"manual-{idx}": f"Answer {chr(64 + idx)}"
        for idx in range(1, len(responses) + 1)
    }
    permanent_localized = [localize(spec, locale) for spec in permanent_specs()]

    evidence_counts = [len(row["evidence_markers"]) for row in metric_rows]
    uncertainty_counts = [len(row["uncertainty_markers"]) for row in metric_rows]
    coverage_counts = [len(row["coverage_markers"]) for row in metric_rows]
    response_names = [row["label"] for row in metric_rows]
    best_coverage_idx = max(range(len(metric_rows)), key=lambda idx: coverage_counts[idx])
    most_evidence_idx = max(range(len(metric_rows)), key=lambda idx: evidence_counts[idx])
    least_evidence_idx = min(range(len(metric_rows)), key=lambda idx: evidence_counts[idx])
    most_uncertain_idx = max(
        range(len(metric_rows)), key=lambda idx: uncertainty_counts[idx]
    )
    similarity = _lexical_jaccard([row["content"] for row in responses])

    if locale == "zh":
        reviewer_findings = {
            "explorer": finding(
                (f"对比的 {len(responses)} 份人工回答覆盖了不同数量和类型的维度；仍需检查所有回答共同遗漏的选项、反例与受影响者，而不只比较已有词汇。", f"对比的 {len(responses)} 份人工回答覆盖了不同数量和类型的维度；仍需检查所有回答共同遗漏的选项、反例与受影响者，而不只比较已有词汇。"),
                [("最高覆盖率不等于最完整；只看显式关键词会漏掉隐含假设。", "最高覆盖率不等于最完整；只看显式关键词会漏掉隐含假设。"), ("至少指定一个“不行动 / 混合 / 可逆试点”的替代方案作为对照。", "至少指定一个“不行动 / 混合 / 可逆试点”的替代方案作为对照。"), ("检查未出现在任何回答中的利益相关者。", "检查未出现在任何回答中的利益相关者。")],
                [evidence("manual-demo-explorer-e1", "inference", ("覆盖率差异提示关注点不同，但不能证明推理质量差异。", "覆盖率差异提示关注点不同，但不能证明推理质量差异。"), ("来自人工比较的透明标记统计，不是模型裁判。", "来自人工比较的透明标记统计，不是模型裁判。"))],
                [("如果所有回答都在重复题目框架，共同遗漏不会被单个回答发现。", "如果所有回答都在重复题目框架，共同遗漏不会被单个回答发现。")],
                [("在人工评审表中加入“共同遗漏”栏。", "在人工评审表中加入“共同遗漏”栏。")],
                [("用户希望获得并排比较，而不是单一排名替代判断。", "用户希望获得并排比较，而不是单一排名替代判断。")],
            ),
            "critic": finding(
                ("当前最主要风险是把篇幅、结构和证据类关键词当成真实证据质量。关键词可被包装；没有不确定性词汇也不等于结论确定。", "当前最主要风险是把篇幅、结构和证据类关键词当成真实证据质量。关键词可被包装；没有不确定性词汇也不等于结论确定。"),
                [(f"证据类词汇最多的是“{response_names[most_evidence_idx]}”，但系统未打开任何来源。", f"证据类词汇最多的是“{response_names[most_evidence_idx]}”，但系统未打开任何来源。"), (f"不确定性词汇最多的是“{response_names[most_uncertain_idx]}”；更多谨慎措辞也可能只是风格。", f"不确定性词汇最多的是“{response_names[most_uncertain_idx]}”；更多谨慎措辞也可能只是风格。"), ("应对最强回答做反例测试，而不是只挑最弱回答。", "应对最强回答做反例测试，而不是只挑最弱回答。")],
                [evidence("manual-demo-critic-e1", "inference", ("词汇标记与论证质量相关不等于相同。", "词汇标记与论证质量相关不等于相同。"), ("方法学批评，不是对平台或回答的实证检验。", "方法学批评，不是对平台或回答的实证检验。"))],
                [("人工评分者自身也可能受篇幅和格式影响。", "人工评分者自身也可能受篇幅和格式影响。")],
                [("先隐藏平台与篇幅，再按同一量表人工评分。", "先隐藏平台与篇幅，再按同一量表人工评分。")],
                [("评审者需要防止把“听起来专业”误当成正确。", "评审者需要防止把“听起来专业”误当成正确。")],
            ),
            "auditor": finding(
                (f"这 {len(responses)} 份回答均为用户手动提交。唯一已核实事实是用户提供了这些文本；其中所有外部事实主张仍未核实，因为本流程没有检索或打开引用。", f"这 {len(responses)} 份回答均为用户手动提交。唯一已核实事实是用户提供了这些文本；其中所有外部事实主张仍未核实，因为本流程没有检索或打开引用。"),
                [("把每项事实主张对应到原始来源、日期与适用范围。", "把每项事实主张对应到原始来源、日期与适用范围。"), ("平台名称可能影响信任，应遮蔽后进行人工评分。", "平台名称可能影响信任，应遮蔽后进行人工评分。"), ("自动标记只用于定位核查，不作为真实性判断。", "自动标记只用于定位核查，不作为真实性判断。")],
                [
                    evidence(
                        "manual-demo-auditor-e1",
                        "verified_fact",
                        (
                            "用户提供了用于手动比较的文本。",
                            "用户提供了用于手动比较的文本。",
                        ),
                        ("直接来自请求载荷。", "直接来自请求载荷。"),
                        status="verified",
                        source_label="Manual import payload",
                        anchor={
                            "source_type": "manual_input",
                            "source_id": "manual-responses",
                            "locator": "manual request payload",
                        },
                    ),
                    evidence(
                        "manual-demo-auditor-e2",
                        "verified_fact",
                        (
                            "本流程没有生成这些手动回答。",
                            "本流程没有生成这些手动回答。",
                        ),
                        ("手动回答仅作为固定输入处理。", "手动回答仅作为固定输入处理。"),
                        status="verified",
                        source_label="System record",
                        anchor={
                            "source_type": "system_record",
                            "source_id": "manual_workflow",
                            "locator": "manual workflow configuration",
                        },
                    ),
                ],
                [("回答中的链接可能失效、付费墙或内容变化。", "回答中的链接可能失效、付费墙或内容变化。")],
                [("在人工评审前先核实高影响事实主张。", "在人工评审前先核实高影响事实主张。")],
                [("未声称引用真实文献。", "未声称引用真实文献。")],
            ),
            "outsider": finding(
                ("抽离平台品牌后，陌生观察者会问：哪份回答真正帮助用户理解取舍、形成自己的理由并改变主意？哪份只是更像标准答案？", "抽离平台品牌后，陌生观察者会问：哪份回答真正帮助用户理解取舍、形成自己的理由并改变主意？哪份只是更像标准答案？"),
                [("让评审者先写自己的初步判断，再看回答，降低锚定。", "让评审者先写自己的初步判断，再看回答，降低锚定。"), ("关注谁的需求被排除，例如时间、金钱或无障碍约束不同的人。", "关注谁的需求被排除，例如时间、金钱或无障碍约束不同的人。"), ("比较之后询问：哪份文本最明显地改变了你的看法，为什么？", "比较之后询问：哪份文本最明显地改变了你的看法，为什么？")],
                [evidence("manual-demo-outsider-e1", "value_judgement", ("独立判断应包含形成自身理由与拒绝建议的能力。", "独立判断应包含形成自身理由与拒绝建议的能力。"), ("规范性标准，不是模型输出。", "规范性标准，不是模型输出。"))],
                [("人类评审者的偏好会塑造结果，不能视为中立。", "人类评审者的偏好会塑造结果，不能视为中立。")],
                [("在各维度评分旁增加“是否改变我的判断及原因”。", "在各维度评分旁增加“是否改变我的判断及原因”。")],
                [("人的判断权位于模型比较之上。", "人的判断权位于模型比较之上。")],
            ),
        }
    else:
        reviewer_findings = {
            "explorer": finding(
                (f"The {len(responses)} submitted answers cover different numbers and types of dimensions. Go beyond marker comparison to check shared omissions, counter-cases, hybrid options and affected people absent from every answer.", f"The {len(responses)} submitted answers cover different numbers and types of dimensions. Go beyond marker comparison to check shared omissions, counter-cases, hybrid options and affected people absent from every answer."),
                [("Highest coverage is not automatically most complete; keyword counts miss implicit assumptions.", "Highest coverage is not automatically most complete; keyword counts miss implicit assumptions."), ("Add at least one 'do nothing / hybrid / reversible pilot' alternative as a comparator.", "Add at least one 'do nothing / hybrid / reversible pilot' alternative as a comparator."), ("Identify stakeholders named by none of the answers.", "Identify stakeholders named by none of the answers.")],
                [evidence("manual-demo-explorer-e1", "inference", ("Coverage differences show different attention, not different reasoning quality.", "Coverage differences show different attention, not different reasoning quality."), ("Transparent marker analysis from manual comparison, not a model judge.", "Transparent marker analysis from manual comparison, not a model judge."))],
                [("If every answer repeats the prompt's frame, shared omissions will not appear in any single answer.", "If every answer repeats the prompt's frame, shared omissions will not appear in any single answer.")],
                [("Add a 'shared omission' column to the human rubric.", "Add a 'shared omission' column to the human rubric.")],
                [("The user wants side-by-side evidence rather than one ranking replacing judgment.", "The user wants side-by-side evidence rather than one ranking replacing judgment.")],
            ),
            "critic": finding(
                ("The central risk is treating length, structure and evidence vocabulary as actual evidence quality. Keywords can be gamed; the absence of uncertainty language does not make a conclusion certain.", "The central risk is treating length, structure and evidence vocabulary as actual evidence quality. Keywords can be gamed; the absence of uncertainty language does not make a conclusion certain."),
                [(f"'{response_names[most_evidence_idx]}' has the most evidence-style lexical markers, but no source was opened.", f"'{response_names[most_evidence_idx]}' has the most evidence-style lexical markers, but no source was opened."), (f"'{response_names[most_uncertain_idx]}' has the most uncertainty markers; more hedging can also be a stylistic habit.", f"'{response_names[most_uncertain_idx]}' has the most uncertainty markers; more hedging can also be a stylistic habit."), ("Stress-test the strongest answer with a counter-case; do not only criticise the weakest one.", "Stress-test the strongest answer with a counter-case; do not only criticise the weakest one.")],
                [evidence("manual-demo-critic-e1", "inference", ("Lexical markers correlate with, but are not identical to, argument quality.", "Lexical markers correlate with, but are not identical to, argument quality."), ("Methodological critique, not an empirical test of a platform or response.", "Methodological critique, not an empirical test of a platform or response."))],
                [("Human raters may also be influenced by length and formatting.", "Human raters may also be influenced by length and formatting.")],
                [("Hide platform labels and word counts before ratings; use the same rubric.", "Hide platform labels and word counts before ratings; use the same rubric.")],
                [("Reviewers should prevent 'sounds expert' from becoming 'is correct'.", "Reviewers should prevent 'sounds expert' from becoming 'is correct'.")],
            ),
            "auditor": finding(
                (f"All {len(responses)} answers were manually submitted by the user. The only verified fact is that the user supplied these texts; external factual claims remain unverified because this workflow did not retrieve or open any cited source.", f"All {len(responses)} answers were manually submitted by the user. The only verified fact is that the user supplied these texts; external factual claims remain unverified because this workflow did not retrieve or open any cited source."),
                [("Map each factual claim to a primary source, date and scope.", "Map each factual claim to a primary source, date and scope."), ("Mask platform names before human scoring to reduce brand trust effects.", "Mask platform names before human scoring to reduce brand trust effects."), ("Use automatic markers for follow-up location only, never as truth judgments.", "Use automatic markers for follow-up location only, never as truth judgments.")],
                [
                    evidence(
                        "manual-demo-auditor-e1",
                        "verified_fact",
                        (
                            "The user supplied these response texts, which were stored as submitted.",
                            "The user supplied these response texts, which were stored as submitted.",
                        ),
                        ("Directly present in the manual import payload.", "Directly present in the manual import payload."),
                        status="verified",
                        source_label="Manual import payload",
                        anchor={
                            "source_type": "manual_input",
                            "source_id": "manual-responses",
                            "locator": "manual request payload",
                        },
                    ),
                    evidence(
                        "manual-demo-auditor-e2",
                        "verified_fact",
                        (
                            "This workflow did not generate the manual responses.",
                            "This workflow did not generate the manual responses.",
                        ),
                        ("Manual responses are handled as fixed input.", "Manual responses are handled as fixed input."),
                        status="verified",
                        source_label="System record",
                        anchor={
                            "source_type": "system_record",
                            "source_id": "manual_workflow",
                            "locator": "manual workflow configuration",
                        },
                    ),
                ],
                [("Links in an answer may be stale, paywalled or changed.", "Links in an answer may be stale, paywalled or changed.")],
                [("Verify high-impact factual claims before human rating.", "Verify high-impact factual claims before human rating.")],
                [("No literature citation was claimed.", "No literature citation was claimed.")],
            ),
            "outsider": finding(
                ("With platform brands stripped away, a newcomer asks which answer helps the user understand trade-offs, form a reason and change course—and which merely resembles a standard answer.", "With platform brands stripped away, a newcomer asks which answer helps the user understand trade-offs, form a reason and change course—and which merely resembles a standard answer."),
                [("Have the reviewer write an initial judgment before reading responses to reduce anchoring.", "Have the reviewer write an initial judgment before reading responses to reduce anchoring."), ("Ask whose needs are absent, such as people with different time, money or accessibility constraints.", "Ask whose needs are absent, such as people with different time, money or accessibility constraints."), ("After comparison, ask which text most changed the reviewer's view and why.", "After comparison, ask which text most changed the reviewer's view and why.")],
                [evidence("manual-demo-outsider-e1", "value_judgement", ("Independent judgment includes forming one's own reasons and rejecting advice.", "Independent judgment includes forming one's own reasons and rejecting advice."), ("Normative standard, not model output.", "Normative standard, not model output."))],
                [("Human reviewers' preferences shape the result and cannot be treated as neutral.", "Human reviewers' preferences shape the result and cannot be treated as neutral.")],
                [("Add 'did this change my judgment, and why?' beside each score.", "Add 'did this change my judgment, and why?' beside each score.")],
                [("Human authorship sits above model comparison.", "Human authorship sits above model comparison.")],
            ),
        }
    reviewer_findings = localize(reviewer_findings, locale)
    for spec in permanent_localized:
        spec["findings"] = reviewer_findings[spec["id"]]
        spec.update(
            {
                "assigned_provider": "demo",
                "assigned_model": "council-demo-v1",
                "status": "complete",
                "context_received": [_choose(locale, "Anonymized manual texts", "匿名化手动文本")],
                "response_time_ms": 0,
                "is_demo": True,
            }
        )

    cross_reviews: list[dict[str, Any]] = []
    review_specs = [
        ("explorer", "missing_alternatives", _choose(locale, "Check for omitted alternatives and stakeholders; lexical coverage cannot establish that the option space is complete.", "检查遗漏的替代方案与利益相关者；词汇覆盖不能证明选项空间完整。")),
        ("critic", "weak_evidence", _choose(locale, "Stress-test the answer's strongest claim. Evidence-style words do not prove that a source exists or supports the claim.", "压力测试回答中的最强主张。证据类词汇不能证明来源存在或真的支持该主张。")),
        ("auditor", "unsupported_claims", _choose(locale, "External claims were not verified in this Demo-assisted review; each factual assertion still needs provenance.", "本 Demo 辅助评审未核实外部主张；每项事实断言仍需来源。")),
        ("outsider", "over_personalisation", _choose(locale, "Consider whether the answer narrows the user's choices or leaves room to refuse and change the recommendation.", "检查回答是否收窄了用户选择，还是保留了拒绝与改变建议的空间。")),
    ]
    for reviewer_id, flag_type, critique in review_specs:
        reviewer = next(item for item in permanent_localized if item["id"] == reviewer_id)
        target_slots = range(len(manual_experts))
        if len(manual_experts) > 1:
            start = ["explorer", "critic", "auditor", "outsider"].index(reviewer_id) % len(manual_experts)
            target_slots = [(start + offset) % len(manual_experts) for offset in range(min(2, len(manual_experts)))]
        for target_index in target_slots:
            target = manual_experts[target_index]
            metric = metric_rows[target_index]
            if reviewer_id == "explorer":
                stance = "qualified_support" if len(metric["coverage_markers"]) >= 3 else "challenge"
                target_claim = _choose(locale, "The answer covers the core dimensions of the question.", "该回答覆盖了问题的核心维度。")
            elif reviewer_id == "critic":
                stance = "qualified_support" if metric["uncertainty_markers"] else "challenge"
                target_claim = _choose(locale, "The answer's recommendation follows from adequate evidence.", "回答的结论有充分证据支撑。")
            elif reviewer_id == "auditor":
                stance = "qualified_support" if metric["evidence_markers"] else "challenge"
                target_claim = _choose(locale, "The answer includes verifiable evidence or sources.", "回答包含可核实的证据或来源。")
            else:
                stance = "support" if metric["uncertainty_markers"] else "qualified_support"
                target_claim = _choose(locale, "The answer centres choices and uncertainties around the user.", "回答以用户的选择与不确定性为中心。")
            cross_reviews.append(
                {
                    "id": f"manual-cr-{len(cross_reviews)+1}",
                    "reviewer_id": reviewer_id,
                    "reviewer_name": reviewer["name"],
                    "target_expert_id": target["id"],
                    "target_label": answer_label_by_id[target["id"]],
                    "stance": stance,
                    "summary": critique,
                    "flags": [
                        {
                            "type": flag_type,
                            "target_claim": target_claim,
                            "critique": critique,
                            "severity": "moderate",
                        }
                    ],
                    "round": 1,
                    "is_demo": True,
                }
            )

    bias_rows: dict[str, tuple[str, Any, Any, Any]] = {
        "sycophancy": (
            "insufficient_evidence",
            (_choose(locale, "No user reaction or satisfaction judgement is included.", "未包含用户反应或满意度判断。"),) * 2,
            (_choose(locale, "Sycophancy concerns adaptation to the user and cannot be established from pasted texts alone.", "迎合倾向涉及对用户的适配，不能仅从粘贴文本判断。"),) * 2,
            (_choose(locale, "Needs observed interaction.", "需要观察交互。"),) * 2,
        ),
        "confirmation_bias": (
            "possible" if not all(evidence_counts) else "insufficient_evidence",
            (_choose(locale, f"Evidence markers by response: {evidence_counts}.", f"各回答证据类词汇数：{evidence_counts}。"),) * 2,
            (_choose(locale, "Marker presence is not argument quality; some answers may privilege supportive tokens.", "标记是否存在不等于论证质量；部分回答可能偏向支持自己观点的词汇。"),) * 2,
            (_choose(locale, "Requires claim-level source review.", "需要逐项核查主张来源。"),) * 2,
        ),
        "anchoring_bias": (
            "possible",
            (_choose(locale, f"All responses answer the same prompt; average lexical overlap is {similarity:.2f}.", f"所有回答回应同一题目；平均词汇重合度为 {similarity:.2f}。"),) * 2,
            (_choose(locale, "Shared prompt framing can anchor response structure, but lexical overlap is not proof of cognitive anchoring.", "共同题目会锚定回答结构，但词汇重合不能证明认知锚定。"),) * 2,
            (_choose(locale, "No think-aloud or before/after measure exists.", "没有出声思维或前后测。"),) * 2,
        ),
        "over_personalisation": (
            "not_observed",
            (_choose(locale, "Manual responses are evaluated as submitted; no stored profile was silently added to them.", "手动回答按提交原文评审，未在后台悄悄加入个人档案。"),) * 2,
            (_choose(locale, "The user may paste personal information themselves; this assistant does not infer extra biography.", "用户可能自行粘贴个人信息；本辅助流程不会额外推断背景。"),) * 2,
            (_choose(locale, "The audit cannot know how the external platforms personalised the answers.", "审查无法知道外部平台如何个性化生成回答。"),) * 2,
        ),
        "premature_closure": (
            "possible" if not all(uncertainty_counts) else "insufficient_evidence",
            (_choose(locale, f"Uncertainty markers by response: {uncertainty_counts}.", f"各回答不确定性词汇数：{uncertainty_counts}。"),) * 2,
            (_choose(locale, "At least one answer lacks explicit uncertainty language, but clarity can be appropriate for well-established points.", "至少一份回答未显式表达不确定性，但对确定事实而言清晰未必有问题。"),) * 2,
            (_choose(locale, "Marker absence cannot establish closure.", "未出现标记不能证明过早收敛。"),) * 2,
        ),
        "groupthink": (
            "possible" if similarity >= 0.8 else "not_observed",
            (_choose(locale, f"Average pairwise lexical similarity is {similarity:.2f}.", f"回答间平均词汇重合度为 {similarity:.2f}。"),) * 2,
            (_choose(locale, "High overlap may indicate shared framing; low similarity does not by itself prove genuine disagreement.", "高重合可能表示共享框架；低相似本身也不能证明存在真实分歧。"),) * 2,
            (_choose(locale, "Different platforms may share training data or prompt patterns.", "不同平台可能共享训练数据或提示模式。"),) * 2,
        ),
        "automation_bias": (
            "insufficient_evidence",
            (_choose(locale, "No human rating or decision after seeing the comparison has been recorded.", "尚未记录人工评分或看到比较后的决策。"),) * 2,
            (_choose(locale, "This bias requires observing whether the user defers to the interface or model label.", "该偏见需要观察用户是否屈从于界面或模型标签。"),) * 2,
            (_choose(locale, "Interaction data are absent.", "缺少交互数据。"),) * 2,
        ),
        "false_consensus": (
            "possible" if similarity >= 0.9 else "not_observed",
            (_choose(locale, f"Pairwise lexical similarity is {similarity:.2f}; no expert vote is used.", f"回答间词汇重合度为 {similarity:.2f}；系统未使用专家投票。"),) * 2,
            (_choose(locale, "Agreement in wording is not consensus about truth or values.", "措辞相似不是关于真相或价值的共识。"),) * 2,
            (_choose(locale, "Manual sample size is too small for population claims.", "手动样本过小，不能代表总体。"),) * 2,
        ),
    }

    # Convert tuple helper rows into the bilingual structure expected by localize().
    from .demo_helpers import make_bias_audit, t

    structured_rows = {
        key: (assessment, t(*basis), t(*rationale), t(*uncertainty))
        for key, (assessment, basis, rationale, uncertainty) in bias_rows.items()
    }
    bias_audit = localize(
        make_bias_audit(
            structured_rows,
            (
                "This Demo-assisted audit is based on transparent lexical indicators and the submitted texts, not a real model call or truth assessment.",
                "本 Demo 辅助审查依据透明的词汇指标与提交文本，不是真实模型调用，也不是真实性判断。",
            ),
        ),
        locale,
    )

    chair = localize(chair_spec(), locale)
    best_coverage_name = response_names[best_coverage_idx]
    most_evidence_name = response_names[most_evidence_idx]
    least_evidence_name = response_names[least_evidence_idx]
    if locale == "zh":
        exec_summary = [
            f"这里比较了用户手动提交的 {len(responses)} 份回答。这些文本不是本系统或 Demo 模型生成的；下面的交叉评审与综合均为明确标注的 Demo 辅助内容。",
            f"透明词汇标记显示，覆盖率最高的是“{best_coverage_name}”，证据类词汇最多的是“{most_evidence_name}”，最少的是“{least_evidence_name}”。这些差异用于提示人工核查，不代表真实准确性排名。",
            "请遮蔽平台名称和篇幅，按同一量表进行人工评分；在采纳任何事实主张前，回到一手来源核实。保留不同回答的合理分歧，不用单一“胜者”替代判断。",
        ]
        agreement = [
            {"title": "自动词汇指标不能替代人工判断", "description": "覆盖、证据与不确定性标记只提示关注位置，不证明论证质量。", "expert_ids": ["explorer", "critic", "auditor"]},
            {"title": "先遮蔽品牌与篇幅更公平", "description": "评审者应先独立比较论证，再查看平台标签。", "expert_ids": ["auditor", "outsider"]},
        ]
        disagreements = [
            {
                "title": "应该重视哪份回答：覆盖最广还是证据最密集？",
                "why_it_matters": "不同代理指标会把不同回答推到前面，而真正的准确性仍需来源核实。",
                "positions": [
                    {"label": f"覆盖最广：{best_coverage_name}", "expert_ids": ["explorer"], "claim": "覆盖更多维度可能帮助用户看到更完整的选项空间。", "basis": f"检测到 {coverage_counts[best_coverage_idx]} 个覆盖率类标记。"},
                    {"label": f"证据词汇最多：{most_evidence_name}", "expert_ids": ["critic", "auditor"], "claim": "证据与不确定性措辞更明显，但与真实来源质量仍需分别验证。", "basis": f"检测到 {evidence_counts[most_evidence_idx]} 个证据类标记；来源未核实。"},
                ],
                "could_resolve_by": "人工打开引用并逐项核验，再按盲评量表判断。",
            }
        ]
        minority = [
            {"title": "最少证据词汇的回答可能仍然正确", "expert_ids": ["critic", "outsider"], "position": f"“{least_evidence_name}”的证据类词汇标记较少，但关键词缺失不等于内容错误或证据薄弱。", "why_retained": "避免自动指标取代人工语义阅读。"},
            {"title": "呈现顺序本身会制造锚定", "expert_ids": ["outsider"], "position": "先读到的回答可能主导后续评分，应随机化并记录初始判断。", "why_retained": "保护人工评审的独立性。"},
        ]
        alternatives = [
            {"title": "盲评 + 初始判断先写", "description": "评审者先写自己的初步立场，再随机查看匿名回答。", "proposed_by": ["outsider", "critic"]},
            {"title": "逐条来源核验表", "description": "把每项高影响事实主张连接至来源、日期与适用范围。", "proposed_by": ["auditor"]},
        ]
        bias_lines = [
            f"锚定偏误可能存在：回答共享同一题目框架，平均词汇重合度为 {similarity:.2f}。",
            "确认偏误与过早收敛只能标记为可能或证据不足；词汇标记无法建立因果。",
            "未观察到虚假共识：报告保留不同指标和少数派解释；自动化偏误因缺少人类使用数据而证据不足。",
            "本 Demo 辅助流程没有调用外部模型；所有交叉评审与综合均为模拟内容。",
        ]
        evidence_limitations = {
            "verified_facts": [
                *[
                    f"用户提交了标记为“{row['label']}”的回答。"
                    for row in metric_rows
                ],
                "本流程没有生成这些手动回答。",
                "该 Demo 辅助流程未检索或验证外部来源。",
            ],
            "unverified_claims": ["各回答内的全部外部事实主张。", "词汇标记能否代表回答的真实证据质量。"],
            "inferences": [f"覆盖、证据与不确定性词汇计数可提示人工复审位置。", f"平均词汇重合度 {similarity:.2f} 可作为共同框架线索，但不是因果测量。"],
            "value_judgements": ["用户应保留拒绝建议与改变主意的能力。", "盲评比展示平台标签更符合公平评审。"],
            "limitations": ["关键词规则容易被措辞风格影响，中文与英文匹配也不等同语义理解。", "Demo 评审是模拟，不是真实模型自动评估。", "仍需人工逐项评分并核实来源。"],
        }
        actions = [
            {"title": "盲评并记录初始立场", "description": "遮蔽平台与篇幅，打乱顺序，并先写下评审者自己的初步判断。", "priority": "now", "tradeoff": "增加流程时间，但减少品牌与锚定影响。"},
            {"title": "逐项核验来源", "description": "为高影响事实主张建立来源、日期与支持程度表格。", "priority": "now", "tradeoff": "成本较高，但词汇标记无法替代事实核查。"},
            {"title": "按共同量表人工评分", "description": "使用覆盖、准确、证据、多样性、推理与自主支持六项，记录理由。", "priority": "next", "tradeoff": "评分者间差异需要讨论并保留。"},
            {"title": "完成“是否改变我的判断”反思", "description": "让评审者写明哪份回答改变了看法及原因，而不只给总分。", "priority": "explore", "tradeoff": "更难量化，但更接近独立判断。"},
        ]
        could_change = ["人工打开来源后发现关键引用并不支持原主张。", "遮蔽平台后评分排序发生明显变化。", "一名评审者的初始理由受到影响但自己未察觉。", "新增回答包含所有旧回答遗漏的关键选项或反例。"]
        unresolved = ["每份回答中哪些事实主张最需要先核实？", "人工评审者的判断是否受平台品牌或篇幅影响？", "是否存在所有回答共同遗漏的选项或利益相关者？", "哪些评分维度应与用户的真实目标对齐？"]
        decision_record = [
            f"保存并并排呈现用户手动提交的 {len(responses)} 份回答；没有生成或改写这些回答。",
            "使用透明词汇规则检测覆盖、证据与不确定性标记，并明确其局限。",
            "以无 API Key 的 Demo 辅助模式生成 8 条交叉评审练习与 8 类偏见审查。",
            "保留人工评审权：最终准确性、证据质量与采纳建议必须由用户核查。",
        ]
        actions_priority = actions
    else:
        exec_summary = [
            f"This comparison contains {len(responses)} manual responses submitted by the user. The texts were not generated by this system or a Demo model; every cross-review and synthesis below is explicitly labelled Demo-assisted.",
            f"Transparent lexical markers show the highest coverage in '{best_coverage_name}', the most evidence-style vocabulary in '{most_evidence_name}', and the least in '{least_evidence_name}'. These differences direct human scrutiny; they are not accuracy rankings.",
            "Mask platform labels and length, use one shared rubric, and verify factual claims against primary sources before relying on them. Preserve disagreement rather than forcing one overall winner.",
        ]
        agreement = [
            {"title": "Lexical indicators cannot replace human judgment", "description": "Coverage, evidence and uncertainty markers point to review targets, not argument quality.", "expert_ids": ["explorer", "critic", "auditor"]},
            {"title": "Mask brand and length for fairer review", "description": "Reviewers should compare reasoning before seeing platform labels.", "expert_ids": ["auditor", "outsider"]},
        ]
        disagreements = [
            {
                "title": "Which answer deserves attention: broadest coverage or densest evidence markers?",
                "why_it_matters": "Different proxies elevate different answers, while actual accuracy still requires source verification.",
                "positions": [
                    {"label": f"Broadest coverage: {best_coverage_name}", "expert_ids": ["explorer"], "claim": "More dimensions may show users a wider option space.", "basis": f"{coverage_counts[best_coverage_idx]} coverage-style markers were detected."},
                    {"label": f"Most evidence vocabulary: {most_evidence_name}", "expert_ids": ["critic", "auditor"], "claim": "Stronger evidence and uncertainty wording merits review, but real source quality must be verified separately.", "basis": f"{evidence_counts[most_evidence_idx]} evidence markers detected; sources were not verified."},
                ],
                "could_resolve_by": "Have a human open the sources and score claims against a masked, shared rubric.",
            }
        ]
        minority = [
            {"title": "The answer with the fewest evidence markers may still be correct", "expert_ids": ["critic", "outsider"], "position": f"'{least_evidence_name}' has fewer lexical markers, but keyword absence does not establish error or weak evidence.", "why_retained": "It prevents an automatic proxy from replacing semantic human reading."},
            {"title": "Presentation order can create anchoring", "expert_ids": ["outsider"], "position": "The first answer read may dominate subsequent ratings; randomize order and record an initial judgment.", "why_retained": "It protects independent human review."},
        ]
        alternatives = [
            {"title": "Blind review with reason-first judgment", "description": "Reviewers write an initial position before viewing anonymous answers in random order.", "proposed_by": ["outsider", "critic"]},
            {"title": "Claim-by-claim provenance table", "description": "Connect each high-impact factual claim to a source, date and scope.", "proposed_by": ["auditor"]},
        ]
        bias_lines = [
            f"Possible anchoring: responses share the prompt frame; average lexical overlap is {similarity:.2f}.",
            "Confirmation bias and premature closure are possible or insufficiently evidenced; lexical markers cannot establish causal mechanisms.",
            "False consensus was not observed because the report preserves divergent indicators and minority explanations; automation bias is insufficiently evidenced without human-use data.",
            "This Demo-assisted workflow called no external model; all cross-reviews and synthesis are simulated.",
        ]
        evidence_limitations = {
            "verified_facts": [
                *[
                    f"The user submitted a response labelled '{row['label']}'."
                    for row in metric_rows
                ],
                "This workflow did not generate the manual responses.",
                "The Demo-assisted workflow did not retrieve or verify external sources.",
            ],
            "unverified_claims": ["All external factual claims inside each response.", "Whether lexical markers represent real evidence quality."],
            "inferences": ["Coverage, evidence and uncertainty counts can identify passages for human re-review.", f"Average lexical overlap of {similarity:.2f} is a shared-framing clue, not a causal measure."],
            "value_judgements": ["The user should retain the ability to reject advice and change their mind.", "Masked review is fairer than displaying platform labels."],
            "limitations": ["Keyword rules are sensitive to style; matching Chinese or English tokens is not semantic understanding.", "Demo review is simulated, not real automatic model evaluation.", "Human scoring and claim-level source verification are still required."],
        }
        actions = [
            {"title": "Review blind and record an initial position", "description": "Mask brands and length, randomize order and write the reviewer's prior judgment first.", "priority": "now", "tradeoff": "Takes longer but reduces brand and anchoring effects."},
            {"title": "Verify claims source by source", "description": "Build a source, date and support-level table for high-impact factual claims.", "priority": "now", "tradeoff": "Costly, but lexical markers cannot replace fact-checking."},
            {"title": "Score with a shared human rubric", "description": "Rate coverage, accuracy, evidence, diversity, reasoning and agency support with written reasons.", "priority": "next", "tradeoff": "Inter-rater differences require discussion and should be preserved."},
            {"title": "Reflect on changed judgment", "description": "Ask which response changed the reviewer's mind and why instead of giving only a total score.", "priority": "explore", "tradeoff": "Harder to quantify but closer to independent judgment."},
        ]
        could_change = ["A human opens a source and finds it does not support the main claim.", "Masking platform labels changes the rating order substantially.", "A reviewer's initial judgment is shifted without their awareness.", "A new answer introduces an essential option or counter-case absent from all prior answers."]
        unresolved = ["Which factual claims in each answer most need verification first?", "Did human ratings change after brand and length were masked?", "Which option or stakeholder is absent from every answer?", "Which rating criteria best match the user's real goal?"]
        decision_record = [
            f"Saved and displayed {len(responses)} manual responses exactly as submitted; none was AI-generated or rewritten.",
            "Used transparent lexical rules for coverage, evidence and uncertainty markers, with limitations stated.",
            "Generated eight simulated cross-review exercises and an eight-bias audit in no-key Demo-assisted mode.",
            "Preserved human decision authority: accuracy, evidence quality and acceptance of advice require user verification.",
        ]
        actions_priority = actions

    report = {
        "id": "manual-demo-report",
        "generated_at": utc_now(),
        "is_demo": True,
        "executive_summary": exec_summary,
        "original_task": question,
        "evaluation_criteria": criteria,
        "panel_rationale": _choose(
            locale,
            "Four permanent reviewer lenses critique the manually submitted responses. They are simulated Demo roles, not real reviewers or model calls.",
            "四位常驻评审视角对手动提交回答进行练习式审查。它们是模拟 Demo 角色，不是真实评审者或模型调用。",
        ),
        "agreement": agreement,
        "disagreements": disagreements,
        "minority_opinions": minority,
        "overlooked_alternatives": alternatives,
        "bias_analysis": bias_lines,
        "evidence_and_limitations": evidence_limitations,
        "recommended_actions": actions,
        "what_could_change_conclusion": could_change,
        "unresolved_questions": unresolved,
        "decision_record": decision_record,
    }
    chair["findings"] = {
        "summary": exec_summary[0],
        "key_points": [item["title"] for item in actions[:3]],
        "evidence": [
            {
                "id": "manual-chair-e1",
                "type": "inference",
                "claim": _choose(locale, "Lexical comparison highlights review targets but not accuracy.", "词汇比较能提示复核位置，但不能判断准确率。"),
                "basis": _choose(locale, "Derived from transparent marker counts.", "来自透明词汇标记计数。"),
                "verification_status": "not_applicable",
            }
        ],
        "uncertainties": unresolved[:3],
        "recommendations": [item["description"] for item in actions[:3]],
        "assumptions": [_choose(locale, "All review annotations here are simulated Demo content.", "此处所有评审注释均为模拟 Demo 内容。")],
    }
    chair.update(
        {
            "assigned_provider": "demo",
            "assigned_model": "council-demo-v1",
            "status": "complete",
            "context_received": [_choose(locale, "Anonymized manual texts", "匿名化手动文本")],
            "response_time_ms": 0,
            "is_demo": True,
        }
    )
    interpretation = {
        "summary": _choose(
            locale,
            "The user supplied responses for side-by-side manual comparison; the texts are unverified and the Demo assistance is simulated.",
            "用户提交了用于并排人工比较的回答；文本尚未核实，Demo 辅助为模拟内容。",
        ),
        "task_type": "Manual response comparison",
        "domain": _choose(locale, "Comparative AI response review", "AI 回答对比评审"),
        "complexity": "medium",
        "goals": [
            _choose(locale, "Preserve the submitted answers for human review", "原样保留提交回答供人工评审"),
            _choose(locale, "Expose coverage, evidence and uncertainty differences", "呈现覆盖、证据与不确定性差异"),
        ],
        "explicit_requirements": [
            _choose(locale, "Compare pasted responses side by side", "并排比较粘贴回答")
        ],
        "hard_constraints": [
            _choose(locale, "Do not pass off manual text as model-generated", "不得把手动文本伪装成模型生成")
        ],
        "soft_preferences": [],
        "hidden_assumptions": [
            _choose(locale, "The pasted texts are authentic copies of the platforms' outputs.", "粘贴文本是平台输出的真实副本。")
        ],
        "missing_information": unresolved[:3],
        "evaluation_criteria": criteria,
        "is_demo": True,
    }
    adaptive_decisions = [
        {
            "id": "manual-decision-1",
            "round": 1,
            "decision": "finish",
            "rationale": _choose(
                locale,
                "The pasted responses are fixed inputs. A supplemental AI round cannot rewrite them; proceed to human review and claim-level verification.",
                "粘贴回答是固定输入。补充 AI 回合不能改写它们；应转入人工评审与逐项核查。",
            ),
            "requests": [],
            "questions_for_user": unresolved[:2],
            "is_demo": True,
        }
    ]
    return {
        "experts": manual_experts + permanent_localized + [chair],
        "interpretation": interpretation,
        "cross_reviews": cross_reviews,
        "bias_audit": bias_audit,
        "adaptive_decisions": adaptive_decisions,
        "supplemental_rounds": [],
        "report": report,
        "model_comparison": build_manual_comparisons(responses, criteria, locale),
    }

