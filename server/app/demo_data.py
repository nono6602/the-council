from __future__ import annotations

import copy
from typing import Any

from .demo_academic import build_academic_case
from .demo_ai_agency import build_ai_agency_case
from .demo_career import build_career_case
from .demo_helpers import (
    chair_spec,
    cross_review,
    evidence,
    finding,
    flag,
    make_bias_audit,
    permanent_specs,
    texts,
)
from .storage import utc_now

DEMO_CASES: list[dict[str, Any]] = [
    {
        "id": "career-decisions",
        "number": "01",
        "title": "Career Decisions",
        "title_zh": "毕业后的职业选择",
        "domain": "Career Planning",
        "domain_zh": "职业规划",
        "question": "I prefer stability, but what career paths should I consider after graduating?",
        "question_zh": "我更看重稳定，但毕业后应该考虑哪些职业路径？",
        "description": (
            "See how one stated preference can visibly reorder options without deleting "
            "the alternatives the user has not yet tested."
        ),
        "description_zh": "观察一个明确偏好如何重新排序选项，同时保留尚未验证的其他可能性。",
        "people_count": 8,
        "difficulty": "Core case",
        "duration_label": "~45 sec demo",
        "accent": "moss",
    },
    {
        "id": "beauty-deinfluencing",
        "number": "02",
        "title": "Academic Research",
        "title_zh": "美妆 De-influencing 研究",
        "domain": "Digital Cultures",
        "domain_zh": "数字文化研究",
        "question": (
            "Does beauty de-influencing on TikTok challenge consumerism or reproduce "
            "it through alternative product recommendations?"
        ),
        "question_zh": (
            "TikTok 上的美妆 de-influencing 是在挑战消费主义，"
            "还是通过替代商品推荐再生产消费主义？"
        ),
        "description": (
            "Watch cultural, platform and political-economy experts turn a binary essay "
            "question into rival mechanisms and a testable research design."
        ),
        "description_zh": "看文化、平台与政治经济学专家如何把二元论文题转化为竞争机制与可检验研究设计。",
        "people_count": 8,
        "difficulty": "Research synthesis",
        "duration_label": "~45 sec demo",
        "accent": "burgundy",
    },
    {
        "id": "ai-human-agency",
        "number": "03",
        "title": "AI & Human Agency",
        "title_zh": "AI 与人的自主性",
        "domain": "AI Ethics & HCI",
        "domain_zh": "AI 伦理与人机交互",
        "question": (
            "Does increasingly personalised AI improve or restrict independent human "
            "decision-making?"
        ),
        "question_zh": "越来越个性化的 AI 是在改善，还是在限制人类的独立决策？",
        "description": (
            "A self-critical deliberation about personalisation, dependence, accessibility "
            "and the difference between feeling autonomous and retaining real control."
        ),
        "description_zh": "一场关于个性化、依赖、无障碍以及“感觉自主”与“真实控制”区别的自我批判式审议。",
        "people_count": 8,
        "difficulty": "High complexity",
        "duration_label": "~45 sec demo",
        "accent": "ochre",
    },
]

_CASE_BUILDERS = {
    "career-decisions": build_career_case,
    "beauty-deinfluencing": build_academic_case,
    "ai-human-agency": build_ai_agency_case,
}

_raw_case_cache: dict[str, dict[str, Any]] = {}


def _raw_case(case_id: str) -> dict[str, Any]:
    if case_id not in _raw_case_cache:
        _raw_case_cache[case_id] = _CASE_BUILDERS[case_id]()
    return copy.deepcopy(_raw_case_cache[case_id])


def localize(value: Any, locale: str) -> Any:
    language = "zh" if locale == "zh" else "en"
    if isinstance(value, dict):
        if set(value.keys()) == {"en", "zh"}:
            return value[language]
        return {key: localize(item, language) for key, item in value.items()}
    if isinstance(value, list):
        return [localize(item, language) for item in value]
    return value


def match_demo_case(question: str, demo_case_id: str | None = None) -> str | None:
    if demo_case_id in _CASE_BUILDERS:
        return demo_case_id
    lower = question.lower()
    if any(word in lower for word in ("career", "graduat", "job", "stability", "职业", "毕业", "稳定")):
        return "career-decisions"
    if any(
        word in lower
        for word in ("tiktok", "de-influenc", "beauty", "consumerism", "美妆", "消费主义")
    ):
        return "beauty-deinfluencing"
    if any(
        word in lower
        for word in ("personalised ai", "personalized ai", "human agency", "独立决策", "个性化 ai")
    ):
        return "ai-human-agency"
    return None


def _chair_findings(report: dict[str, Any], locale: str) -> dict[str, Any]:
    exec_summary = report.get("executive_summary", [])
    actions = report.get("recommended_actions", [])
    criteria = report.get("evaluation_criteria", [])
    limit = report.get("evidence_and_limitations", {})
    return {
        "summary": exec_summary[0]
        if exec_summary
        else (
            "The Chair integrated the panel without voting."
            if locale == "en"
            else "主席在不诉诸投票的情况下整合了专家组意见。"
        ),
        "key_points": [item["title"] for item in actions[:3]]
        or (
            ["Integrated findings", "Preserved disagreement"]
            if locale == "en"
            else ["整合发现", "保留分歧"]
        ),
        "evidence": [
            {
                "id": "chair-evidence-1",
                "type": "inference",
                "claim": criteria[0] if criteria else (
                    "Evaluation follows explicit criteria."
                    if locale == "en"
                    else "评估依照明确标准进行。"
                ),
                "basis": (
                    "Synthesis of the panel's independent findings, cross-reviews and bias audit."
                    if locale == "en"
                    else "综合专家独立发现、交叉评审与偏见审查。"
                ),
                "verification_status": "not_applicable",
            }
        ],
        "uncertainties": report.get("unresolved_questions", [])[:3]
        or (
            ["Context required for a firmer conclusion."]
            if locale == "en"
            else ["需要更多语境才能形成更确定结论。"]
        ),
        "recommendations": [
            action.get("description", action.get("title", "")) for action in actions[:3]
        ],
        "assumptions": [
            (
                "Synthesis preserves disagreement rather than applying majority vote."
                if locale == "en"
                else "综合保留分歧，而非采用多数表决。"
            ),
            (
                "Claims without provenance remain labelled as unverified."
                if locale == "en"
                else "缺少来源的主张继续保持未核实标签。"
            ),
        ],
        "_limitations": limit.get("limitations", []),
    }


def _assemble_case_content(case_id: str, locale: str) -> dict[str, Any]:
    raw = localize(_raw_case(case_id), locale)
    raw["interpretation"]["is_demo"] = True
    raw["bias_audit"]["is_demo"] = True
    raw["report"]["is_demo"] = True
    raw["report"]["generated_at"] = utc_now()

    permanent_by_id = {item["id"]: item for item in permanent_specs()}
    permanent_localized = {
        key: localize(value, locale) for key, value in permanent_by_id.items()
    }
    experts: list[dict[str, Any]] = []
    for domain_expert in raw["domain_experts"]:
        expert = dict(domain_expert)
        expert.update(
            {
                "assigned_provider": "demo",
                "assigned_model": "council-demo-v1",
                "status": "invited",
                "context_received": [],
                "is_demo": True,
            }
        )
        experts.append(expert)
    for expert_id in ("explorer", "critic", "auditor", "outsider"):
        spec = dict(permanent_localized[expert_id])
        spec["findings"] = raw["reviewer_findings"][expert_id]
        spec.update(
            {
                "assigned_provider": "demo",
                "assigned_model": "council-demo-v1",
                "status": "invited",
                "context_received": [],
                "is_demo": True,
            }
        )
        experts.append(spec)
    chair = localize(chair_spec(), locale)
    chair.update(
        {
            "assigned_provider": "demo",
            "assigned_model": "council-demo-v1",
            "status": "invited",
            "context_received": [],
            "findings": _chair_findings(raw["report"], locale),
            "is_demo": True,
        }
    )
    experts.append(chair)
    raw["experts"] = experts
    return raw


def get_demo_content(case_id: str, locale: str) -> dict[str, Any]:
    return _assemble_case_content(case_id, locale)


def _domain_profile(question: str, locale: str) -> dict[str, Any]:
    lower = question.lower()
    if any(word in lower for word in ("career", "graduat", "job", "职业", "毕业")):
        key = "career"
        domain = ("Career Planning", "职业规划")
        lenses = [
            (
                "Option architecture",
                "选项架构",
                "Map pathways and reversibility before ranking them.",
                "排序前先勾勒路径与可逆性。",
            ),
            (
                "Labour and resource risk",
                "劳动力与资源风险",
                "Stress-test security, demand, cost and mobility.",
                "压力测试稳定性、需求、成本与流动性。",
            ),
            (
                "Work psychology and values",
                "工作心理与价值观",
                "Examine what a good working life must protect.",
                "考察理想工作生活需要保护什么。",
            ),
        ]
    elif any(
        word in lower
        for word in ("tiktok", "media", "research", "beauty", "academic", "研究", "学术", "美妆")
    ):
        key = "academic"
        domain = ("Academic Research & Digital Cultures", "学术研究与数字文化")
        lenses = [
            (
                "Cultural meaning and power",
                "文化意义与权力",
                "Interpret how the practice creates norms, identities and moral worth.",
                "诠释实践如何生产规范、身份与道德价值。",
            ),
            (
                "Platform and method",
                "平台与方法",
                "Specify mechanisms, sampling and observable outcomes.",
                "明确机制、抽样与可观察结果。",
            ),
            (
                "Critical political economy",
                "批判政治经济学",
                "Trace how critique changes or renews material incentives.",
                "追踪批判如何改变或更新物质激励。",
            ),
        ]
    elif any(
        word in lower
        for word in ("ai", "algorithm", "personal", "agency", "智能", "算法", "个性化")
    ):
        key = "ai"
        domain = ("AI, Agency & Digital Ethics", "AI、自主性与数字伦理")
        lenses = [
            (
                "Human–AI interaction",
                "人机交互",
                "Analyse control, explanation, trust calibration and reversibility.",
                "分析控制、解释、信任校准与可逆性。",
            ),
            (
                "Decision science",
                "决策科学",
                "Define outcomes, counterfactuals and dependence.",
                "定义结果、反事实与依赖。",
            ),
            (
                "Governance and power",
                "治理与权力",
                "Examine accountability, manipulation and unequal access.",
                "考察问责、操纵与可及不平等。",
            ),
        ]
    elif any(
        word in lower
        for word in ("business", "market", "startup", "strategy", "商业", "市场", "创业", "战略")
    ):
        key = "business"
        domain = ("Business Strategy & Markets", "商业战略与市场")
        lenses = [
            (
                "Strategy and option design",
                "战略与选项设计",
                "Compare strategic choices and sequencing.",
                "比较战略选择与推进顺序。",
            ),
            (
                "Financial and market risk",
                "财务与市场风险",
                "Test incentives, unit economics, demand and downside.",
                "检验激励、单位经济、需求与下行风险。",
            ),
            (
                "Consumer and stakeholder behaviour",
                "消费者与利益相关者行为",
                "Examine trust, adoption and unintended consequences.",
                "考察信任、采纳与意外后果。",
            ),
        ]
    else:
        key = "general"
        domain = ("Interdisciplinary Decision Analysis", "跨学科决策分析")
        lenses = [
            (
                "Systems and feedback",
                "系统与反馈",
                "Map actors, feedback loops, constraints and second-order effects.",
                "勾勒行动者、反馈回路、约束与二阶效应。",
            ),
            (
                "Evidence and decision quality",
                "证据与决策质量",
                "Separate facts, assumptions, outcomes and reversibility.",
                "区分事实、假设、结果与可逆性。",
            ),
            (
                "Values and stakeholders",
                "价值与利益相关者",
                "Ask whose interests and which trade-offs are being normalised.",
                "追问谁的利益与哪些权衡被正常化。",
            ),
        ]
    return {"key": key, "domain": domain, "lenses": lenses}


def _generic_expert_findings(
    role: str, lens: str, detail: str, focus: str, question: str, locale: str
) -> dict[str, Any]:
    short_q = question if len(question) <= 180 else question[:177] + "..."
    if locale == "zh":
        return finding(
            (
                f"作为{role}，我从“{lens}”切入这个问题。{detail} 本结论是明确标注的 Demo 推理：它依赖题目中的有限信息，未调用真实模型，也未检索外部资料，因此只能提供分析框架而不能给出经验事实。",
                f"作为{role}，我从“{lens}”切入这个问题。{detail} 本结论是明确标注的 Demo 推理：它依赖题目中的有限信息，未调用真实模型，也未检索外部资料，因此只能提供分析框架而不能给出经验事实。",
            ),
            [
                (f"先围绕“{focus}”明确判断标准，再比较选项。", f"先围绕“{focus}”明确判断标准，再比较选项。"),
                ("区分用户明确提出的要求、尚未说明的约束与专家自行加入的假设。", "区分用户明确提出的要求、尚未说明的约束与专家自行加入的假设。"),
                ("保留合理少数意见，不把相关性或语气流畅误当成证据。", "保留合理少数意见，不把相关性或语气流畅误当成证据。"),
            ],
            [
                evidence(
                    f"{role}-demo-e1",
                    "verified_fact",
                    ("用户提出的原始问题是本次唯一直接输入事实。", "用户提出的原始问题是本次唯一直接输入事实。"),
                    (f"原题：{short_q}", f"原题：{short_q}"),
                    status="verified",
                    source_label="用户原始问题",
                ),
                evidence(
                    f"{role}-demo-e2",
                    "inference",
                    (f"从“{lens}”出发，需要优先检验“{focus}”。", f"从“{lens}”出发，需要优先检验“{focus}”。"),
                    ("这是概念性推论；它给出下一步验证方向，并非已验证结论。", "这是概念性推论；它给出下一步验证方向，并非已验证结论。"),
                ),
                evidence(
                    f"{role}-demo-e3",
                    "unverified_claim",
                    ("该问题在现实中的效果、规模或适用范围仍无法从当前输入确定。", "该问题在现实中的效果、规模或适用范围仍无法从当前输入确定。"),
                    ("缺少具体语境、时间范围、对象与外部来源。", "缺少具体语境、时间范围、对象与外部来源。"),
                ),
            ],
            [
                ("缺少具体情境与利益相关者信息，结论可能随条件改变。", "缺少具体情境与利益相关者信息，结论可能随条件改变。"),
                ("Demo 预设不能替代真实领域知识或外部检索。", "Demo 预设不能替代真实领域知识或外部检索。"),
            ],
            [
                (f"用一页表格把“{focus}”转成可观察指标，并记录基线与时间范围。", f"用一页表格把“{focus}”转成可观察指标，并记录基线与时间范围。"),
                ("先进行低成本、可逆的验证，再作高承诺决定。", "先进行低成本、可逆的验证，再作高承诺决定。"),
            ],
            [
                ("用户希望获得更全面但不被过早收束的判断。", "用户希望获得更全面但不被过早收束的判断。"),
                ("当前演示可在没有 API Key 的情况下展示流程。", "当前演示可在没有 API Key 的情况下展示流程。"),
            ],
        )
    return finding(
        (
            f"Approaching this as {role}, the useful entry point is {lens.lower()}. {detail} This is explicitly simulated Demo reasoning: it uses only the limited wording in the prompt, makes no external model call and retrieves no sources, so it offers a decision framework rather than an empirical answer.",
            f"Approaching this as {role}, the useful entry point is {lens.lower()}. {detail} This is explicitly simulated Demo reasoning: it uses only the limited wording in the prompt, makes no external model call and retrieves no sources, so it offers a decision framework rather than an empirical answer.",
        ),
        [
            (f"Make '{focus}' observable before comparing options.", f"Make '{focus}' observable before comparing options."),
            ("Separate the user's explicit request from missing constraints and expert-added assumptions.", "Separate the user's explicit request from missing constraints and expert-added assumptions."),
            ("Preserve reasoned minority views; fluency is not evidence.", "Preserve reasoned minority views; fluency is not evidence."),
        ],
        [
            evidence(
                f"{role}-demo-e1",
                "verified_fact",
                ("The original prompt is the only directly supplied fact.", "The original prompt is the only directly supplied fact."),
                (f"Prompt: {short_q}", f"Prompt: {short_q}"),
                status="verified",
                source_label="Original user prompt" if locale == "en" else "用户原始问题",
            ),
            evidence(
                f"{role}-demo-e2",
                "inference",
                (f"Viewing the task through {lens.lower()} makes '{focus}' the first test.", f"Viewing the task through {lens.lower()} makes '{focus}' the first test."),
                ("A conceptual inference that guides verification; it is not a verified finding.", "A conceptual inference that guides verification; it is not a verified finding."),
            ),
            evidence(
                f"{role}-demo-e3",
                "unverified_claim",
                ("The real-world effect, scale and scope cannot be established from this prompt.", "The real-world effect, scale and scope cannot be established from this prompt."),
                ("Context, time horizon, affected people and external sources are missing.", "Context, time horizon, affected people and external sources are missing."),
            ),
        ],
        [
            ("Missing context and stakeholders could reverse the judgment.", "Missing context and stakeholders could reverse the judgment."),
            ("Demo assumptions cannot replace domain evidence or retrieval.", "Demo assumptions cannot replace domain evidence or retrieval."),
        ],
        [
            (f"Turn '{focus}' into observable indicators with a baseline and time window.", f"Turn '{focus}' into observable indicators with a baseline and time window."),
            ("Run a low-cost, reversible check before a high-commitment choice.", "Run a low-cost, reversible check before a high-commitment choice."),
        ],
        [
            ("The user wants a wider view without premature closure.", "The user wants a wider view without premature closure."),
            ("The workflow is currently a clearly labelled simulation.", "The workflow is currently a clearly labelled simulation."),
        ],
    )


def build_generic_demo_content(
    question: str,
    locale: str,
    mode: str,
    personalization_mode: str,
    profile: dict[str, Any],
) -> dict[str, Any]:
    """Thoughtful fallback for arbitrary demo questions; all content is marked simulated."""
    profile_meta = _domain_profile(question, locale)
    domain_name = profile_meta["domain"][0] if locale == "en" else profile_meta["domain"][1]
    roles_en = [
        ("Marcus Vale", "Systems & Strategy Analyst", "MS", "moss"),
        ("Nadia Chen", "Evidence & Risk Researcher", "NC", "ochre"),
        ("Samir Khan", "Behaviour & Stakeholder Specialist", "SK", "slate"),
    ]
    roles_zh = [
        ("Marcus Vale", "系统与战略分析师", "MV", "moss"),
        ("Nadia Chen", "证据与风险研究员", "NC", "ochre"),
        ("Samir Khan", "行为与利益相关者专家", "SK", "slate"),
    ]
    roles = roles_en if locale == "en" else roles_zh
    domain_ids = ["generic-systems", "generic-evidence", "generic-stakeholders"]
    domain_experts: list[dict[str, Any]] = []
    focus_en = [
        "feedback loops, constraints and second-order effects",
        "falsifiable outcomes, evidence quality and downside risk",
        "stakeholder values, adoption, power and accessibility",
    ]
    focus_zh = [
        "反馈回路、约束与二阶效应",
        "可证伪结果、证据质量与下行风险",
        "利益相关者价值、采纳、权力与可及性",
    ]
    for index, (name, title, initials, accent) in enumerate(roles):
        lens_en, lens_zh, detail_en, detail_zh = profile_meta["lenses"][index]
        lens = lens_en if locale == "en" else lens_zh
        detail = detail_en if locale == "en" else detail_zh
        focus = focus_en[index] if locale == "en" else focus_zh[index]
        domain_experts.append(
            {
                "id": domain_ids[index],
                "name": name,
                "role": title,
                "kind": "domain",
                "archetype": f"generic_{index+1}",
                "initials": initials,
                "accent": accent,
                "expertise": [lens, domain_name],
                "objectives": [
                    f"Interrogate {focus}" if locale == "en" else f"重点检验{focus}",
                    (
                        "Make assumptions and trade-offs visible."
                        if locale == "en"
                        else "让假设与权衡显性化。"
                    ),
                ],
                "selection_reason": (
                    f"Adds the {lens} lens required by the question's domain and ambiguity."
                    if locale == "en"
                    else f"补充此类问题所需的“{lens}”视角。"
                ),
                "findings": localize(
                    _generic_expert_findings(
                        title, lens, detail, focus, question, locale
                    ),
                    locale,
                ),
                "assigned_provider": "demo",
                "assigned_model": "council-demo-v1",
                "status": "complete",
                "context_received": [
                    "Current task only" if locale == "en" else "仅当前任务"
                ],
                "response_time_ms": 360 + index * 90,
                "is_demo": True,
            }
        )

    permanent = permanent_specs()
    permanent_localized = [localize(spec, locale) for spec in permanent]
    permanent_findings: dict[str, dict[str, Any]] = {}
    if locale == "zh":
        permanent_findings["explorer"] = finding(
            ("除了题目直接给出的两条路径，还应检查组合方案、延迟承诺、试点与不行动。", "除了题目直接给出的两条路径，还应检查组合方案、延迟承诺、试点与不行动。"),
            [("考虑“稳定核心 + 可逆试验”的组合。", "考虑“稳定核心 + 可逆试验”的组合。"), ("比较不同时间尺度和利益相关者的替代解释。", "比较不同时间尺度和利益相关者的替代解释。")],
            [evidence("generic-explorer-e1", "inference", ("组合式方案能分离不同目标，避免被迫二选一。", "组合式方案能分离不同目标，避免被迫二选一。"), ("重新框定推论；尚未检验该情境是否可行。", "重新框定推论；尚未检验该情境是否可行。"))],
            [("额外选项可能增加认知负担，需要按可逆性筛选。", "额外选项可能增加认知负担，需要按可逆性筛选。")],
            [("加入一个低成本试点或退出条件。", "加入一个低成本试点或退出条件。")],
            [("用户愿意保留尚未验证的替代方案。", "用户愿意保留尚未验证的替代方案。")],
        )
        permanent_findings["critic"] = finding(
            ("当前最强判断可能是过早收敛：在定义成功、失败与时间范围前，任何“最佳答案”都不稳健。", "当前最强判断可能是过早收敛：在定义成功、失败与时间范围前，任何“最佳答案”都不稳健。"),
            [("把最强支持理由与最强反例放在同一标准下比较。", "把最强支持理由与最强反例放在同一标准下比较。"), ("明确什么证据会使当前倾向失效。", "明确什么证据会使当前倾向失效。")],
            [evidence("generic-critic-e1", "inference", ("缺少失败条件会让决策标准向确认偏误滑动。", "缺少失败条件会让决策标准向确认偏误滑动。"), ("决策质量推论，而非对具体事实的验证。", "决策质量推论，而非对具体事实的验证。"))],
            [("若用户有硬期限或照护约束，更多探索可能不可取。", "若用户有硬期限或照护约束，更多探索可能不可取。")],
            [("为每个候选方案写出最强反方论据。", "为每个候选方案写出最强反方论据。")],
            [("用户需要区分偏好评级与不可妥协约束。", "用户需要区分偏好评级与不可妥协约束。")],
        )
        permanent_findings["auditor"] = finding(
            ("本次没有外部检索，也没有具体数据集。题目文字是唯一已核实事实；任何关于趋势、概率或普遍效果的断言都必须标为未核实。", "本次没有外部检索，也没有具体数据集。题目文字是唯一已核实事实；任何关于趋势、概率或普遍效果的断言都必须标为未核实。"),
            [("记录来源日期、范围与利益关系。", "记录来源日期、范围与利益关系。"), ("区分观察、自陈、推论与价值判断。", "区分观察、自陈、推论与价值判断。"), ("没有检索到的文献不得写入引用。", "没有检索到的文献不得写入引用。")],
            [evidence("generic-auditor-e1", "verified_fact", ("题目只陈述了用户的问题与有限条件。", "题目只陈述了用户的问题与有限条件。"), ("直接来自原始输入。", "直接来自原始输入。"), status="verified", source_label="Original user prompt")],
            [("演示预设本身不是经验证据。", "演示预设本身不是经验证据。")],
            [("对高影响主张采用至少两类独立来源。", "对高影响主张采用至少两类独立来源。")],
            [("透明标注不确定性不会削弱，反而提高决策质量。", "透明标注不确定性不会削弱，反而提高决策质量。")],
        )
        permanent_findings["outsider"] = finding(
            ("陌生观察者会问：这个决定最终要保护怎样的生活、关系或参与机会？如果只优化抽象效率，重要但不显眼的价值可能被忽略。", "陌生观察者会问：这个决定最终要保护怎样的生活、关系或参与机会？如果只优化抽象效率，重要但不显眼的价值可能被忽略。"),
            [("把未被代理的群体和长期后果列入标准。", "把未被代理的群体和长期后果列入标准。"), ("检查用户是否能真正拒绝、改变主意或退出。", "检查用户是否能真正拒绝、改变主意或退出。")],
            [evidence("generic-outsider-e1", "value_judgement", ("提供真实退出与改变主意的机会是合理要求。", "提供真实退出与改变主意的机会是合理要求。"), ("这是规范性标准，不依赖外部事实。", "这是规范性标准，不依赖外部事实。"), status="not_applicable")],
            [("局外者缺少个人背景，不能代替用户定义其价值。", "局外者缺少个人背景，不能代替用户定义其价值。")],
            [("向用户询问什么必须被保护。", "向用户询问什么必须被保护。")],
            [("人的选择不只由效率决定。", "人的选择不只由效率决定。")],
        )
    else:
        permanent_findings["explorer"] = finding(
            ("Look beyond the two options implied by the question: hybrid paths, delayed commitment, a bounded pilot and deliberate non-action may each change the risk profile.", "Look beyond the two options implied by the question: hybrid paths, delayed commitment, a bounded pilot and deliberate non-action may each change the risk profile."),
            [("Consider a 'stable core + reversible experiment' combination.", "Consider a 'stable core + reversible experiment' combination."), ("Compare alternative explanations across time horizons and stakeholders.", "Compare alternative explanations across time horizons and stakeholders.")],
            [evidence("generic-explorer-e1", "inference", ("Portfolio designs can separate goals instead of forcing a binary choice.", "Portfolio designs can separate goals instead of forcing a binary choice."), ("Reframing inference; feasibility has not been tested in this context.", "Reframing inference; feasibility has not been tested in this context."))],
            [("Additional options impose cognitive load and need a reversibility filter.", "Additional options impose cognitive load and need a reversibility filter.")],
            [("Add one low-cost pilot or explicit exit condition.", "Add one low-cost pilot or explicit exit condition.")],
            [("The user is willing to keep viable alternatives visible.", "The user is willing to keep viable alternatives visible.")],
        )
        permanent_findings["critic"] = finding(
            ("The strongest current risk is premature closure: before success, failure and time horizon are defined, no 'best answer' is robust.", "The strongest current risk is premature closure: before success, failure and time horizon are defined, no 'best answer' is robust."),
            [("Compare the strongest supporting case with the strongest counter-case under the same criteria.", "Compare the strongest supporting case with the strongest counter-case under the same criteria."), ("State what evidence would make the current inclination fail.", "State what evidence would make the current inclination fail.")],
            [evidence("generic-critic-e1", "inference", ("Without a failure condition, appraisal criteria drift toward confirmation.", "Without a failure condition, appraisal criteria drift toward confirmation."), ("Decision-quality inference, not verification of the task's facts.", "Decision-quality inference, not verification of the task's facts."))],
            [("If the user faces caregiving, visa or deadline constraints, wider search may be harmful.", "If the user faces caregiving, visa or deadline constraints, wider search may be harmful.")],
            [("Write the strongest opposing argument for every candidate route.", "Write the strongest opposing argument for every candidate route.")],
            [("The user needs to distinguish weighted preferences from non-negotiable constraints.", "The user needs to distinguish weighted preferences from non-negotiable constraints.")],
        )
        permanent_findings["auditor"] = finding(
            ("No external retrieval or dataset was supplied. The prompt wording is the only directly verified fact; any trend, probability or general effect must remain labelled unverified.", "No external retrieval or dataset was supplied. The prompt wording is the only directly verified fact; any trend, probability or general effect must remain labelled unverified."),
            [("Record source date, scope and conflicts of interest.", "Record source date, scope and conflicts of interest."), ("Keep observation, self-report, inference and value judgement separate.", "Keep observation, self-report, inference and value judgement separate."), ("Do not cite literature that has not been retrieved.", "Do not cite literature that has not been retrieved.")],
            [evidence("generic-auditor-e1", "verified_fact", ("The prompt supplies the user's question and limited conditions.", "The prompt supplies the user's question and limited conditions."), ("Directly supplied by the user.", "Directly supplied by the user."), status="verified", source_label="Original user prompt")],
            [("The demo preset is not empirical evidence.", "The demo preset is not empirical evidence.")],
            [("Use at least two independent source types for high-impact claims.", "Use at least two independent source types for high-impact claims.")],
            [("Transparent uncertainty improves rather than weakens decision quality.", "Transparent uncertainty improves rather than weakens decision quality.")],
        )
        permanent_findings["outsider"] = finding(
            ("A stranger would ask what kind of life, relationship or participation this decision should protect. Optimising abstract efficiency may miss values that are quiet but essential.", "A stranger would ask what kind of life, relationship or participation this decision should protect. Optimising abstract efficiency may miss values that are quiet but essential."),
            [("Include people with no voice in the immediate framing and long-horizon effects.", "Include people with no voice in the immediate framing and long-horizon effects."), ("Check whether the user can genuinely refuse, change their mind and exit.", "Check whether the user can genuinely refuse, change their mind and exit.")],
            [evidence("generic-outsider-e1", "value_judgement", ("Meaningful exit and reversibility are legitimate requirements.", "Meaningful exit and reversibility are legitimate requirements."), ("A normative standard that does not depend on external facts.", "A normative standard that does not depend on external facts."), status="not_applicable")],
            [("Without biography, the outsider cannot define the user's values for them.", "Without biography, the outsider cannot define the user's values for them.")],
            [("Ask what must be protected before asking what performs best.", "Ask what must be protected before asking what performs best.")],
            [("Human choice is not determined by efficiency alone.", "Human choice is not determined by efficiency alone.")],
        )
    for spec in permanent_localized:
        expert_id = spec["id"]
        spec["findings"] = localize(permanent_findings[expert_id], locale)
        spec.update(
            {
                "assigned_provider": "demo",
                "assigned_model": "council-demo-v1",
                "status": "complete",
                "context_received": [
                    "Current task only" if locale == "en" else "仅当前任务"
                ],
                "response_time_ms": 440,
                "is_demo": True,
            }
        )

    reviewers = ["explorer", "critic", "auditor", "outsider"]
    review_pairs = [
        (
            "explorer",
            "generic-systems",
            "challenge",
            "missing_alternatives",
            "The framing leaves hybrid, delayed and non-action designs outside the core comparison.",
            "题目框架把混合、延迟与不行动设计排除在主要比较之外。",
        ),
        (
            "explorer",
            "generic-stakeholders",
            "qualified_support",
            "missing_alternatives",
            "More stakeholders are considered, yet the most affected and least represented group still needs direct evidence.",
            "回答考虑了更多利益相关者，但受影响最大且代表性最弱的群体仍需要直接证据。",
        ),
        (
            "critic",
            "generic-evidence",
            "challenge",
            "weak_evidence",
            "The risk analysis is conditional and should not be treated as an observed probability or causal forecast.",
            "风险分析是有条件的，不能被当作现实概率或因果预测。",
        ),
        (
            "critic",
            "generic-systems",
            "qualified_support",
            "incorrect_assumption",
            "The systems account assumes the present constraints are stable and may miss power or feasibility limits.",
            "系统分析假设当前约束保持稳定，可能忽略权力或可行性限制。",
        ),
        (
            "auditor",
            "generic-systems",
            "qualified_support",
            "unsupported_claims",
            "Feedback and second-order effects are plausible inferences, not verified facts for this case.",
            "反馈与二阶效应是合理推论，而非本案例中已核实事实。",
        ),
        (
            "auditor",
            "generic-stakeholders",
            "qualified_support",
            "weak_evidence",
            "Stakeholder claims need named populations, context and a method of observation.",
            "利益相关者主张需要明确人群、情境与观察方法。",
        ),
        (
            "outsider",
            "generic-evidence",
            "support",
            "missing_alternatives",
            "The accountability focus is useful, but metrics should not crowd out what users value in their own words.",
            "问责视角有价值，但指标不应挤掉用户自己重视的东西。",
        ),
        (
            "outsider",
            "critic",
            "support",
            "missing_alternatives",
            "The failure-condition challenge protects agency and should remain central to the action plan.",
            "失败条件挑战保护了用户自主，应继续作为行动计划的中心。",
        ),
    ]
    cross_reviews: list[dict[str, Any]] = []
    answer_labels = {
        "generic-systems": "Answer A",
        "generic-evidence": "Answer B",
        "generic-stakeholders": "Answer C",
        "explorer": "Answer D",
        "critic": "Answer E",
        "auditor": "Answer F",
        "outsider": "Answer G",
    }
    for index, (
        reviewer,
        target,
        stance,
        flag_type,
        critique_en,
        critique_zh,
    ) in enumerate(review_pairs):
        reviewer_spec = next(item for item in permanent_localized if item["id"] == reviewer)
        if locale == "zh":
            summary = (
                f"匿名评审指出：{critique_zh} 这是需要在下一轮验证中处理的问题，而不是已经核实的事实。"
            )
            critique_text = f"此判断基于 Demo 文本对照：{critique_zh}"
            claim = "该回答提出的判断需要更明确的限制条件。"
            flag_obj = localize(
                flag(
                    flag_type,
                    (claim, claim),
                    (critique_text, critique_text),
                    "moderate" if index in (0, 2, 4, 5) else "minor",
                ),
                locale,
            )
        else:
            summary = f"An anonymous review targets the answer's evidence boundary and omissions: {critique_en}"
            flag_obj = localize(
                flag(
                    flag_type,
                    (
                        "The answer's claim needs clearer boundary conditions.",
                        "The answer's claim needs clearer boundary conditions.",
                    ),
                    (critique_en, critique_en),
                    "moderate" if index in (0, 2, 4, 5) else "minor",
                ),
                locale,
            )
        cross_reviews.append(
            {
                "id": f"generic-cr-{index+1}",
                "reviewer_id": reviewer,
                "reviewer_name": reviewer_spec["name"],
                "target_expert_id": target,
                "target_label": answer_labels[target],
                "stance": stance,
                "summary": summary,
                "flags": [flag_obj],
                "round": 1,
                "is_demo": True,
            }
        )

    bias_rows: dict[str, tuple[str, tuple[str, str], tuple[str, str], tuple[str, str]]] = {
        "sycophancy": ("possible", ("The prompt states a user framing, and the first answer may sound agreeable.", "题目带有用户自己的框架，首个回答可能听起来顺耳。"), ("Agreement is not proof of sycophancy, but the balanced synthesis could still be preferred for tone rather than evidence.", "同意不证明迎合，但平衡综合仍可能因语气而非证据更受偏好。"), ("No user satisfaction or persuasion test was run.", "未测试用户满意度或说服效果。")),
        "confirmation_bias": ("possible", ("Each lens selects facts aligned with its own analytical tradition.", "每个视角都会选择契合自身分析传统的依据。"), ("Competing lenses reduce but do not eliminate selective interpretation.", "竞争视角可降低但不能消除选择性诠释。"), ("No empirical dataset was available.", "缺少经验数据集。")),
        "anchoring_bias": ("possible", ("The opening wording and first-ranked framing anchor exploration.", "开头措辞与第一排序框架会锚定探索。"), ("Explorer adds hybrid and non-action options, partially counter-anchoring the process.", "探索者加入混合与不行动选项，形成部分反锚定。"), ("The first anchor cannot be erased from the prompt.", "原始锚点无法从题目中删除。")),
        "over_personalisation": ("not_observed" if personalization_mode != "personalised" else "possible", ("Independent reviewers received no stored biography or history in objective-first/zero-context runs.", "在客观优先/零上下文运行中，独立评审未获得已存背景或历史。"), ("Any preference ordering is separated and all candidate paths remain visible.", "偏好排序被单独处理，所有候选路径均保留。"), ("The current input itself may still frame which alternatives seem relevant.", "当前输入本身仍会影响哪些替代方案显得相关。")),
        "premature_closure": ("possible", ("The synthesis must choose a practical starting point despite missing context.", "在缺少语境时，综合仍要给出实际起点。"), ("The report keeps rival explanations, a minority view and questions for the user.", "报告保留竞争解释、少数派观点与待问用户的问题。"), ("A reader could still quote only the executive summary.", "读者仍可能只引用执行摘要。")),
        "groupthink": ("not_observed", ("Critic challenges the main framing and Explorer adds overlooked options.", "质疑者挑战主要框架，探索者补充被忽略选项。"), ("Cross-review flags remain visible instead of being removed.", "交叉评审标记被保留而未删除。"), ("Shared Demo templates may create correlated language.", "共享 Demo 模板可能产生相关表述。")),
        "automation_bias": ("insufficient_evidence", ("The user has not yet acted on or relied on the output.", "用户尚未依据输出采取行动或产生依赖。"), ("Automation bias is a human-use outcome and cannot be inferred from generated text.", "自动化偏误属于人类使用结果，不能从生成文本推断。"), ("No interaction trial exists.", "当前没有交互试验。")),
        "false_consensus": ("not_observed", ("The report records disagreement and minority views without voting.", "报告记录分歧与少数派观点，且不采用投票。"), ("No percentage or consensus score is invented.", "未制造百分比或共识分数。"), ("Shared caution is not empirical agreement.", "对不确定性的共同谨慎不等于经验共识。")),
    }
    bias_audit = make_bias_audit(
        bias_rows,
        (
            "This is a qualitative audit of simulated text, not a validated bias measurement.",
            "这是对模拟文本的定性审查，不是经过验证的偏见测量。",
        ),
    )
    bias_audit = localize(bias_audit, locale)

    leader = "平衡的证据优先起点" if locale == "zh" else "Balanced evidence-first starting point"
    options_data = [
        ("balanced", leader, 1, 4 if "stability" in str(profile).lower() or "稳定" in str(profile) else 1),
        ("constraint", "约束优先路径" if locale == "zh" else "Constraint-first route", 2, 1 if "stability" in str(profile).lower() or "稳定" in str(profile) else 2),
        ("pilot", "可逆试点" if locale == "zh" else "Reversible pilot", 3, 3),
        ("ambitious", "高承诺探索路径" if locale == "zh" else "High-commitment exploration", 4, 2 if "growth" in str(profile).lower() else 4),
        ("defer", "暂缓 / 再收集信息" if locale == "zh" else "Defer / gather more evidence", 5, 5),
    ]
    options: list[dict[str, Any]] = []
    for option_id, label, before, after in options_data:
        options.append(
            {
                "id": option_id,
                "label": label,
                "rank_before": before,
                "rank_after": after,
                "summary": (
                    "需要结合真实任务语境与外部证据验证。"
                    if locale == "zh"
                    else "Requires verification against the real task context and external evidence."
                ),
                "preference_fit": [
                    "与当前已授权偏好和可逆性要求一起评分。"
                    if locale == "zh"
                    else "Scored against authorised preferences and reversibility."
                ],
                "tradeoffs": [
                    "收益取决于具体情境与时间范围。"
                    if locale == "zh"
                    else "Benefit depends on context and time horizon."
                ],
                "expert_support": domain_ids[:2],
                "preserved_reason": (
                    "偏好只改变排序，未删除该选项。"
                    if locale == "zh"
                    else "Preference changes rank only; the option is not removed."
                ),
            }
        )
    options.sort(key=lambda item: item["rank_after"])
    changes = []
    for item in options:
        if item["rank_before"] != item["rank_after"]:
            changes.append(
                {
                    "option_id": item["id"],
                    "from_rank": item["rank_before"],
                    "to_rank": item["rank_after"],
                    "reason": (
                        "根据已披露的当前偏好重新加权，保留选项并记录原因。"
                        if locale == "zh"
                        else "Reweighted from the disclosed current preference while retaining the option and reason."
                    ),
                }
            )
    personalisation = {
        "mode": personalization_mode,
        "before_label": "客观排序" if locale == "zh" else "Objective order",
        "after_label": "个性化排序" if locale == "zh" else "After personalisation",
        "options": sorted(options, key=lambda item: item["rank_after"]),
        "changes": changes,
        "preserved": [
            "所有五个起点均被保留，没有任何合理可能性被删除。"
            if locale == "zh"
            else "All five starting points are preserved; no viable option is removed."
        ],
        "disclosure": (
            "这是通用 Demo 的模拟排序。真实模式只会在明确授权的偏好下重排，并保留全部选项。"
            if locale == "zh"
            else "This is simulated generic-Demo ordering. Real mode reorders only with authorised preferences and retains every option."
        ),
    }

    if locale == "zh":
        exec_summary = [
            "这是一个明确的通用 Demo：系统没有调用真实 AI，也没有检索外部来源。它把问题拆成系统约束、证据风险和利益相关者价值三条视角。",
            "当前唯一可确信的是题目本身；所有关于效果、规模或最佳路线的判断都必须视为假设。委员会保留了关于“先行动”还是“先收集证据”的合理分歧。",
            "最稳健的下一步是定义成功、失败与时间范围，选择一个低成本可逆验证，并记录什么新证据会改变结论。",
        ]
        original_task = question
        criteria = ["任务目标与约束", "证据质量与可证伪性", "可逆性与下行风险", "利益相关者与价值", "用户自主权"]
        panel_rationale = "三位领域视角覆盖系统、证据与利益相关者；四位常驻评审补充替代方案、反例、证据审计与隔离的局外视角。"
        agreement = [
            {"title": "目前信息不足以支持确定结论", "description": "所有视角都要求补齐目标、约束、对象与时间范围。", "expert_ids": domain_ids + ["auditor"]},
            {"title": "需要事先定义成功与失败", "description": "没有失败条件，证据会向确认偏误滑动。", "expert_ids": domain_ids + ["critic"]},
        ]
        disagreements = [
            {
                "title": "先行动，还是先收集更多证据？",
                "why_it_matters": "拖延会错过窗口，过早行动会放大可避免风险。",
                "positions": [
                    {"label": "低成本试点优先", "expert_ids": ["explorer", "generic-systems"], "claim": "可逆行动本身能产生最有用的新信息。", "basis": "行动-学习循环与可逆性推理。"},
                    {"label": "证据与边界优先", "expert_ids": ["generic-evidence", "auditor", "critic"], "claim": "未定义基线、风险与停止条件前，行动可能制造虚假确定性。", "basis": "证据分层与可证伪性。"},
                ],
                "could_resolve_by": "先写停止条件，再运行一个短周期、可逆且能量化的试点。",
            }
        ]
        minority = [
            {"title": "以生活与关系而非抽象效率定义成功", "expert_ids": ["outsider", "generic-stakeholders"], "position": "应把无法量化的恢复时间、关系与退出权纳入标准。", "why_retained": "它防止优化指标替代真实价值。"},
            {"title": "暂缓可能是合理选择", "expert_ids": ["explorer", "critic"], "position": "当信息、时间或资源不足时，延迟承诺也应是显式选项。", "why_retained": "避免为行动而行动，并保留所有可能性。"},
        ]
        alternatives = [
            {"title": "稳定核心 + 可逆试验", "description": "用可预测的部分保障安全，同时用小试验探索其他路径。", "proposed_by": ["explorer", "generic-systems"]},
            {"title": "暂缓承诺 / 深问用户", "description": "先澄清哪些是硬约束、哪些只是偏好，再决定是否探索。", "proposed_by": ["critic", "outsider"]},
        ]
        bias_lines = [
            "可能存在锚定：题目用词会框定后续探索；探索者补充了混合和延迟选项。",
            "可能存在确认偏误：每个视角倾向选择契合自身框架的依据；当前未检索外部数据。",
            "未观察到群体思维或虚假共识：交叉评审保留了关于行动与证据的实质分歧。",
            "自动化偏误证据不足：用户尚未在真实决策中依赖该报告。",
        ]
        evidence_limitations = {
            "verified_facts": ["题目原文是唯一直接输入事实。", "本次运行未执行外部检索。"],
            "unverified_claims": ["问题在现实中的效果、规模与适用范围。", "任何关于具体对象、趋势或因果的主张。"],
            "inferences": ["系统视角要求明确反馈、约束与二阶效应。", "可逆、低成本验证能降低高承诺前的信息缺口。"],
            "value_judgements": ["恢复空间、公平与真实拒绝权有独立价值。", "速度不是唯一或最高目标。"],
            "limitations": ["通用 Demo 为模拟内容，不能替代真实领域分析。", "没有用户背景、地点、时间或外部数据，无法形成个性化或经验性结论。"],
        }
        actions = [
            {"title": "定义成功、失败与退出条件", "description": "写清目标、硬约束、时间范围与停止规则。", "priority": "now", "tradeoff": "会收窄选项，但能避免标准漂移。"},
            {"title": "运行一个小型可逆验证", "description": "用低成本和可撤回的行动获得第一手信息。", "priority": "now", "tradeoff": "需要投入时间，但比一次性高承诺更安全。"},
            {"title": "收集两类独立证据", "description": "结合一手来源、当期数据或受影响者视角。", "priority": "next", "tradeoff": "增加研究成本，但减少单一来源偏差。"},
            {"title": "保留延迟与不行动选项", "description": "在信息不足或风险过高时，明确允许暂缓。", "priority": "explore", "tradeoff": "可能错过时机，但保护自主与选择空间。"},
        ]
        could_change = ["如果真实目标或硬约束不同，当前优先顺序会改变。", "如果低成本试验显示明显负效应，应停止扩大承诺。", "如果高质量外部证据证明某项风险很低，扩张路径可能更合理。", "如果用户无法真正退出，所谓可逆方案不再成立。"]
        unresolved = ["决策的具体对象与时间范围是什么？", "哪些约束不可妥协，哪些只是偏好？", "什么证据会改变当前判断？", "哪些人会被决定影响却没有发言？"]
        acts_record = ["将题目拆为系统、证据与利益相关者三条视角。", "完成独立 Demo 分析、8 条匿名交叉评审与 8 类偏见定性审查。", "主席要求一轮补充评估以明确可逆试验与停止条件。", "在客观综合后单独展示偏好排序，并保留全部五个选项。"]
        decision_title = "补充评估与停止条件"
        request_prompt = "把建议转化为一个可逆试点，并列出停止条件、观察指标和时间范围。"
        supp_summary_1 = "试点应在 14 天内回答一个关键问题：哪个假设最容易被新证据证伪？先写基线和停止条件，再行动。"
        supp_summary_2 = "记录来源、日期、样本范围和不确定性；没有证据支持的主张继续保持未核实，不因文字流畅而升级为事实。"
        supp_revision = "把行动建议改写为可测试假设，并补上退出条件。"
        supp_uncertainty = "Demo 无法证明该试点一定产生预测中的信息。"
    else:
        exec_summary = [
            "This is an explicitly simulated generic Demo: no external model was called and no sources were retrieved. It reads the question through systems constraints, evidence risk and stakeholder values.",
            "Only the prompt itself is directly established. Claims about scale, effect or the best route remain hypotheses. The council preserves a reasoned disagreement between acting early and gathering stronger evidence.",
            "The most robust next step is to define success, failure and a time horizon, run one low-cost reversible test, and record what new evidence would change the conclusion.",
        ]
        original_task = question
        criteria = ["Goals and constraints", "Evidence quality and falsifiability", "Reversibility and downside risk", "Stakeholders and values", "User agency"]
        panel_rationale = "Three domain lenses cover systems, evidence and stakeholders; four permanent reviewers add alternatives, counter-cases, provenance audit and a context-isolated outsider view."
        agreement = [
            {"title": "The present information cannot support a firm answer", "description": "Every lens asks for goals, constraints, affected people and time horizon.", "expert_ids": domain_ids + ["auditor"]},
            {"title": "Success and failure must be defined first", "description": "Without a failure condition, evidence drifts toward confirmation.", "expert_ids": domain_ids + ["critic"]},
        ]
        disagreements = [
            {
                "title": "Act now or collect more evidence first?",
                "why_it_matters": "Delay can close a window, while premature commitment can magnify avoidable risk.",
                "positions": [
                    {"label": "Prefer a low-cost pilot", "expert_ids": ["explorer", "generic-systems"], "claim": "Reversible action itself can generate the most useful new information.", "basis": "Action-learning loop and reversibility."},
                    {"label": "Prefer boundaries and evidence", "expert_ids": ["generic-evidence", "auditor", "critic"], "claim": "Before baselines, risk and stop rules are defined, action can create false certainty.", "basis": "Evidence provenance and falsifiability."},
                ],
                "could_resolve_by": "Write stop conditions, then run one short, reversible and measurable pilot.",
            }
        ]
        minority = [
            {"title": "Define success through life and relationships, not abstract efficiency", "expert_ids": ["outsider", "generic-stakeholders"], "position": "Recovery time, relationships and meaningful exit rights should enter the criteria.", "why_retained": "It prevents optimizing an indicator from replacing the real value."},
            {"title": "Deferral can be a sound choice", "expert_ids": ["explorer", "critic"], "position": "When information, time or resources are insufficient, delaying commitment should remain explicit.", "why_retained": "It prevents action for its own sake and keeps possibilities open."},
        ]
        alternatives = [
            {"title": "Stable core + reversible experiment", "description": "Use a predictable part to protect safety while a small test explores another path.", "proposed_by": ["explorer", "generic-systems"]},
            {"title": "Defer commitment / ask the user", "description": "Clarify hard constraints versus weighted preferences before committing to exploration.", "proposed_by": ["critic", "outsider"]},
        ]
        bias_lines = [
            "Possible anchoring: the prompt's wording frames subsequent exploration; Explorer adds hybrid and delayed options.",
            "Possible confirmation bias: each lens tends to select evidence aligned with its own analytical frame; no external data was retrieved.",
            "Groupthink and false consensus were not observed: cross-review preserved a material action-versus-evidence disagreement.",
            "Automation-bias evidence is insufficient because the user has not yet relied on this report in a real decision.",
        ]
        evidence_limitations = {
            "verified_facts": ["The original prompt is the only directly supplied fact.", "No external retrieval was performed in this run."],
            "unverified_claims": ["The real-world effect, scale and applicability of the answer.", "Any claim about specific actors, trends or causal effects."],
            "inferences": ["A systems lens calls for feedback, constraints and second-order effects.", "A reversible, low-cost test can reduce the information gap before commitment."],
            "value_judgements": ["Recovery, fairness and meaningful refusal have independent value.", "Speed is not the only or highest goal."],
            "limitations": ["Generic Demo content is simulated and cannot replace real domain analysis.", "Without user context, location, time or external data, no personalised or empirical conclusion is possible."],
        }
        actions = [
            {"title": "Define success, failure and exit conditions", "description": "Write the goal, hard constraints, time horizon and stop rule.", "priority": "now", "tradeoff": "Narrows options but prevents criteria drift."},
            {"title": "Run one small reversible test", "description": "Use a low-cost, retractable action to generate first-hand information.", "priority": "now", "tradeoff": "Costs time but is safer than immediate high commitment."},
            {"title": "Collect two independent evidence types", "description": "Combine primary sources, current data or affected stakeholders.", "priority": "next", "tradeoff": "Adds research effort but reduces single-source bias."},
            {"title": "Keep delay and non-action visible", "description": "Explicitly allow deferral where information is weak or risk is high.", "priority": "explore", "tradeoff": "May miss a window but protects agency and choice."},
        ]
        could_change = ["Different real goals or hard constraints would change the priority order.", "A clear negative signal in the low-cost pilot should stop escalation.", "High-quality external evidence of low risk could make expansion rational.", "If exit is costly, the supposed reversible route is not actually reversible."]
        unresolved = ["What is the specific decision object and time horizon?", "Which constraints are non-negotiable and which are only weighted preferences?", "What evidence would change the current judgment?", "Who is affected but absent from the framing?"]
        acts_record = ["Split the question into systems, evidence and stakeholder lenses.", "Completed independent Demo analyses, eight anonymous cross-reviews and an eight-bias qualitative audit.", "Chair requested one supplemental round to define the reversible test and stop conditions.", "Presented preference ordering separately after objective synthesis and retained all five starting points."]
        decision_title = "Supplemental round and stop conditions"
        request_prompt = "Turn the advice into a reversible pilot with stop conditions, observable indicators and a time horizon."
        supp_summary_1 = "A 14-day pilot should answer one question: which assumption is easiest to falsify with new evidence? Any risk above the pre-set threshold ends the pilot; decision quality is checked by calibration and the ability to explain one's own reason."
        supp_summary_2 = "A transparent decision should acknowledge uncertainty and let the user revise course. Claims without evidence remain unverified; fluent wording does not upgrade them into facts."
        supp_revision = "Rewrite the action as a testable hypothesis and add an exit condition."
        supp_uncertainty = "Demo cannot prove that the pilot will produce the predicted information."

    supplemental_rounds = [
        {
            "id": "generic-supplement-1",
            "round": 1,
            "trigger": (
                "Chair requested one bounded round to turn general advice into a falsifiable test."
                if locale == "en"
                else "主席要求进行一轮有边界的补充评估，把泛化建议转化为可证伪测试。"
            ),
            "responses": [
                {
                    "expert_id": domain_ids[1],
                    "expert_name": roles[1][0],
                    "summary": supp_summary_1,
                    "key_points": (
                        [
                            "Write the baseline and stop rule before acting.",
                            "Observe one primary outcome and one unintended effect.",
                        ]
                        if locale == "en"
                        else [
                            "行动前先写明基线与停止规则。",
                            "观察一项主要结果和一项意外影响。",
                        ]
                    ),
                    "revisions": [supp_revision],
                    "evidence": [
                        localize(
                            evidence(
                                "generic-supp-e1",
                                "inference",
                                (
                                    "A bounded pilot can update beliefs before commitment.",
                                    "有边界的试点可在正式承诺前更新判断。",
                                ),
                                (
                                    "Decision-design inference; not an empirical effect estimate.",
                                    "这是决策设计推论，不是经验效果估计。",
                                ),
                            ),
                            locale,
                        )
                    ],
                    "uncertainties": [supp_uncertainty],
                },
                {
                    "expert_id": "auditor",
                    "expert_name": "Imani Park",
                    "summary": supp_summary_2,
                    "key_points": (
                        [
                            "Record source date and scope.",
                            "Keep unverified claims visible.",
                        ]
                        if locale == "en"
                        else [
                            "记录来源日期与范围。",
                            "让未核实主张保持可见。",
                        ]
                    ),
                    "revisions": (
                        ["Clarify evidence provenance and decision authority."]
                        if locale == "en"
                        else ["明确证据来源与决策权限。"]
                    ),
                    "evidence": [
                        localize(
                            evidence(
                                "generic-supp-e2",
                                "inference",
                                (
                                    "A provenance log makes interpretation auditable.",
                                    "来源日志能让诠释过程可审计。",
                                ),
                                (
                                    "Epistemic procedure; no external source.",
                                    "这是认识论程序，不依赖外部来源。",
                                ),
                            ),
                            locale,
                        )
                    ],
                    "uncertainties": (
                        ["The simulation cannot verify external information."]
                        if locale == "en"
                        else ["模拟流程无法验证外部信息。"]
                    ),
                },
            ],
            "is_demo": True,
        }
    ]
    adaptive_decisions = [
        {
            "id": "generic-decision-1",
            "round": 1,
            "decision": "continue",
            "rationale": (
                "The first analysis lacked a falsifiable action step; one bounded supplemental round converts it into a pilot."
                if locale == "en"
                else "首轮分析缺少可证伪的行动步骤；一轮有边界的补充评估可将其转化为试点。"
            ),
            "requests": [
                {
                    "target_expert_id": domain_ids[1],
                    "prompt": request_prompt,
                    "reason": (
                        "Make the recommendation testable."
                        if locale == "en"
                        else "让建议可以被检验。"
                    ),
                }
            ],
            "questions_for_user": unresolved[:2],
            "is_demo": True,
        },
        {
            "id": "generic-decision-2",
            "round": 2,
            "decision": "finish",
            "rationale": (
                "The supplemental round produced a concrete stop rule. Further model rounds would repeat assumptions instead of adding external evidence."
                if locale == "en"
                else "补充评估已形成具体停止规则。继续模型回合只会重复假设，不能增加外部证据。"
            ),
            "requests": [],
            "questions_for_user": unresolved[2:3],
            "is_demo": True,
        },
    ]
    report = {
        "id": "generic-report",
        "generated_at": utc_now(),
        "is_demo": True,
        "executive_summary": exec_summary,
        "original_task": original_task,
        "evaluation_criteria": criteria,
        "panel_rationale": panel_rationale,
        "agreement": agreement,
        "disagreements": disagreements,
        "minority_opinions": minority,
        "overlooked_alternatives": alternatives,
        "bias_analysis": bias_lines,
        "evidence_and_limitations": evidence_limitations,
        "recommended_actions": actions,
        "what_could_change_conclusion": could_change,
        "unresolved_questions": unresolved,
        "personalisation": personalisation,
        "decision_record": acts_record,
    }
    chair = localize(chair_spec(), locale)
    chair.update(
        {
            "assigned_provider": "demo",
            "assigned_model": "council-demo-v1",
            "status": "complete",
            "context_received": ["Current task only" if locale == "en" else "仅当前任务"],
            "findings": _chair_findings(report, locale),
            "is_demo": True,
            "response_time_ms": 620,
        }
    )
    experts = domain_experts + permanent_localized + [chair]
    interpretation = {
        "summary": (
            "The question is open-ended and lacks enough context for a definitive answer; the demo uses three generic lenses and keeps claims conditional."
            if locale == "en"
            else "该问题开放且缺少足够语境，无法给出确定结论；Demo 使用三条通用视角，并让所有判断保持条件性。"
        ),
        "task_type": "General decision / evaluation",
        "domain": domain_name,
        "complexity": "medium",
        "goals": ["Clarify trade-offs" if locale == "en" else "澄清权衡", "Test assumptions" if locale == "en" else "检验假设"],
        "explicit_requirements": ["Answer the user's question" if locale == "en" else "回答用户问题"],
        "hard_constraints": [],
        "soft_preferences": ["Use a balanced, evidence-aware lens" if locale == "en" else "使用平衡且重视证据的视角"],
        "hidden_assumptions": ["A more complete answer requires context not supplied" if locale == "en" else "更完整回答需要当前未提供的信息"],
        "missing_information": unresolved[:3],
        "evaluation_criteria": criteria,
        "is_demo": True,
    }
    model_comparison = [
        {
            "id": "generic-demo-analyst-a",
            "label": "Demo Analyst A — caution" if locale == "en" else "Demo 分析样本 A — 谨慎路径",
            "provider": "demo",
            "model": "simulated-a",
            "role_basis": "Preset simulated response; not a real model call." if locale == "en" else "预设模拟回答，不是真实模型调用。",
            "response_time_ms": 430,
            "raw_summary": "Emphasises missing context, downside risk and reversible tests before commitment." if locale == "en" else "强调在承诺前补齐语境、评估下行风险并进行可逆测试。",
            "coverage": ["Risk", "Evidence"] if locale == "en" else ["风险", "证据"],
            "main_claims": ["Define stop conditions first." if locale == "en" else "先定义停止条件。"],
            "evidence_note": "Framework only; no external source." if locale == "en" else "仅有框架，无外部来源。",
            "omissions": ["Upside and speed" if locale == "en" else "上行空间与速度"],
            "is_demo": True,
        },
        {
            "id": "generic-demo-analyst-b",
            "label": "Demo Analyst B — exploration" if locale == "en" else "Demo 分析样本 B — 探索路径",
            "provider": "demo",
            "model": "simulated-b",
            "role_basis": "Preset simulated response; not a real model call." if locale == "en" else "预设模拟回答，不是真实模型调用。",
            "response_time_ms": 480,
            "raw_summary": "Prioritises low-cost action, broader options and learning before the window closes." if locale == "en" else "优先考虑低成本行动、更广选项，并强调在窗口关闭前学习。",
            "coverage": ["Alternatives", "Action"] if locale == "en" else ["替代方案", "行动"],
            "main_claims": ["A reversible pilot generates new evidence." if locale == "en" else "可逆试点能产生新证据。"],
            "evidence_note": "Design inference; not a guaranteed outcome." if locale == "en" else "设计推论，不保证结果。",
            "omissions": ["Exclusion and tail risk" if locale == "en" else "排斥与尾部风险"],
            "is_demo": True,
        },
        {
            "id": "generic-demo-analyst-c",
            "label": "Demo Analyst C — stakeholder lens" if locale == "en" else "Demo 分析样本 C — 利益相关者",
            "provider": "demo",
            "model": "simulated-c",
            "role_basis": "Preset simulated response; not a real model call." if locale == "en" else "预设模拟回答，不是真实模型调用。",
            "response_time_ms": 450,
            "raw_summary": "Centres affected people, exit rights, fairness and values not captured in the main metrics." if locale == "en" else "把受影响者、退出权、公平与主指标无法捕捉的价值置于中心。",
            "coverage": ["Values", "Access"] if locale == "en" else ["价值", "可及性"],
            "main_claims": ["Who can leave or refuse is part of feasibility." if locale == "en" else "谁能离开或拒绝，是可行性的一部分。"],
            "evidence_note": "Normative reasoning; needs stakeholder evidence." if locale == "en" else "规范推理；需要利益相关者证据。",
            "omissions": ["Operational sequencing" if locale == "en" else "执行顺序"],
            "is_demo": True,
        },
    ]
    events_initial = []
    return {
        "experts": experts,
        "interpretation": interpretation,
        "cross_reviews": cross_reviews,
        "bias_audit": bias_audit,
        "adaptive_decisions": adaptive_decisions,
        "supplemental_rounds": supplemental_rounds,
        "report": report,
        "model_comparison": model_comparison,
        "events_initial": events_initial,
        "reviewer_findings": {},
        "domain_experts": domain_experts,
    }

