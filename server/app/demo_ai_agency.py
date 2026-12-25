from __future__ import annotations

from typing import Any

from .demo_helpers import (
    cross_review,
    evidence,
    finding,
    flag,
    make_bias_audit,
    texts,
)


def build_ai_agency_case() -> dict[str, Any]:
    question = (
        "Does increasingly personalised AI improve or restrict independent human "
        "decision-making?"
    )
    domain_experts: list[dict[str, Any]] = [
        {
            "id": "human-ai-interaction",
            "name": "Dr. Anika Rao",
            "role": texts(("Human–AI Interaction & Explainability", "人机交互与可解释 AI"))[0],
            "kind": "domain",
            "archetype": "hai_researcher",
            "initials": "AR",
            "accent": "moss",
            "expertise": texts(
                ("Personalised assistance and user control", "个性化辅助与用户控制"),
                ("Explanation, trust calibration and over-reliance", "解释、信任校准与过度依赖"),
            ),
            "objectives": texts(
                ("Separate decision quality, perceived agency and actual control", "区分决策质量、主观能动感与实际控制"),
                ("Identify interface conditions that support reflection and reversibility", "识别能够支持反思与可逆性的界面条件"),
            ),
            "selection_reason": {
                "en": "Analyses how personalisation is mediated by interaction design, explanations and feedback.",
                "zh": "分析个性化如何通过交互设计、解释与反馈影响人的判断。",
            },
            "findings": finding(
                (
                    "Personalised AI can improve decisions by reducing search cost and surfacing relevant constraints, yet the same adaptation can narrow what users notice and make the system's framing feel like the user's own preference. The outcome depends less on personalisation in general than on whether users can inspect, challenge, edit and leave the recommendation loop.",
                    "个性化 AI 能通过降低搜索成本与凸显相关约束来改善决策；但同样的适配也可能收窄用户注意到的范围，并让系统框架听起来像是用户自己的偏好。结果并不只取决于“是否个性化”，更取决于用户能否查看、质疑、修改并退出推荐回路。",
                ),
                [
                    (
                        "Good calibration—knowing when to trust and when to verify—is more useful than maximising trust.",
                        "良好的信任校准——知道何时依赖、何时核查——比单纯提高信任更重要。",
                    ),
                    (
                        "Explanations help only when they are contestable and reveal trade-offs, not when they rationalise a ranking.",
                        "解释只有在可质疑且呈现权衡时才有帮助，而不是替排序做合理化包装。",
                    ),
                    (
                        "Default settings and friction carry moral weight because many users never change them.",
                        "默认设置与交互摩擦具有规范意义，因为许多用户不会主动更改。",
                    ),
                ],
                [
                    evidence(
                        "hai-e1",
                        "inference",
                        (
                            "Perceived personalisation can increase perceived ownership of a recommendation.",
                            "感知到的个性化可能提高用户对推荐的所有权感。",
                        ),
                        (
                            "Interaction-design inference; no user study was conducted here.",
                            "交互设计推论；本次未开展用户实验。",
                        ),
                    ),
                    evidence(
                        "hai-e2",
                        "unverified_claim",
                        (
                            "Users often accept defaults without reviewing alternatives.",
                            "用户经常不审阅备选项就接受默认设置。",
                        ),
                        (
                            "General behavioural pattern requiring task-specific observation.",
                            "一般行为模式，需要针对具体任务观察。",
                        ),
                    ),
                    evidence(
                        "hai-e3",
                        "value_judgement",
                        (
                            "Reversibility and meaningful contestability are core design obligations.",
                            "可逆性与有意义的可争议性是核心设计义务。",
                        ),
                        (
                            "Normative design stance.",
                            "规范性设计立场。",
                        ),
                        status="not_applicable",
                    ),
                ],
                [
                    (
                        "The effect may differ sharply across low-stakes consumption and high-stakes health, finance or education decisions.",
                        "影响会随低风险消费与高风险健康、财务或教育决策而显著不同。",
                    ),
                    (
                        "Felt independence is not a reliable proxy for actual control.",
                        "主观独立感不是实际控制的可靠代理指标。",
                    ),
                ],
                [
                    (
                        "Test whether users can articulate the AI's influence and generate a reason the system did not supply.",
                        "测试用户能否说清 AI 的影响，并给出系统未提供的独立理由。",
                    ),
                    (
                        "Use opt-in personalisation, counterfactual views and reversible controls rather than all-or-nothing settings.",
                        "采用主动授权个性化、反事实视图与可逆控制，而不是全有或全无的开关。",
                    ),
                ],
                [
                    (
                        "People value assistance but also value authorship over their choices.",
                        "人们既重视辅助，也重视对选择的作者身份。",
                    ),
                    (
                        "Different user groups need different levels of explanation and control.",
                        "不同用户群体需要不同程度的解释与控制。",
                    ),
                ],
            ),
        },
        {
            "id": "decision-scientist",
            "name": "Dr. Julian Mercer",
            "role": texts(("Decision Science & Behavioural Policy", "决策科学与行为政策"))[0],
            "kind": "domain",
            "archetype": "decision_scientist",
            "initials": "JM",
            "accent": "ochre",
            "expertise": texts(
                ("Judgment, choice architecture and nudging", "判断、选择架构与助推"),
                ("Evaluation design and decision quality", "评估设计与决策质量"),
            ),
            "objectives": texts(
                ("Separate better outcomes from higher confidence or faster choices", "区分更好结果与更高信心或更快选择"),
                ("Identify when narrowing search improves versus harms judgment", "识别收窄搜索何时改善或损害判断"),
            ),
            "selection_reason": {
                "en": "Specifies measurable trade-offs between decision quality, effort, confidence and dependence.",
                "zh": "明确决策质量、努力、信心与依赖之间的可测量权衡。",
            },
            "findings": finding(
                (
                    "Personalisation is a form of choice architecture. It can reduce information overload and improve fit when preferences are stable and the environment is well known. It can restrict independence when preferences are still being formed, when errors are correlated, or when the system withholds the option to search outside its model of the user. 'Independence' should mean retaining the capacity to define goals and reject advice, not deciding alone.",
                    "个性化是一种选择架构。当偏好稳定、环境熟悉时，它能减少信息过载并提高匹配；当用户仍在校准偏好、错误彼此相关，或系统不让用户搜索其用户模型之外的选项时，它也可能限制独立。此处的“独立”应指保留定义目标、拒绝建议的能力，而不是凡事独自决定。",
                ),
                [
                    (
                        "Judge the intervention against a counterfactual: what would the same person decide with a different interface or a delay?",
                        "评估应设置反事实：同一个人面对不同界面或多一次延迟，会作出什么选择？",
                    ),
                    (
                        "Speed and satisfaction are not sufficient evidence of improved decision quality.",
                        "速度与满意度不足以证明决策质量提高。",
                    ),
                    (
                        "Correlated errors matter: ten personalisations of one foundation model are not ten independent opinions.",
                        "相关错误很关键：同一基础模型的十次个性化不等于十位独立意见者。",
                    ),
                ],
                [
                    evidence(
                        "decision-e1",
                        "inference",
                        (
                            "Choice architecture affects both option visibility and perceived ownership.",
                            "选择架构同时影响选项可见性与感知所有权。",
                        ),
                        (
                            "Decision-science inference; effect sizes are not estimated.",
                            "决策科学推论；未估计效应量。",
                        ),
                    ),
                    evidence(
                        "decision-e2",
                        "unverified_claim",
                        (
                            "Personalisation improves outcomes more reliably for well-specified routine tasks.",
                            "对于定义清晰、重复性的任务，个性化更可靠地改善结果。",
                        ),
                        (
                            "A task-boundary claim requiring empirical comparison.",
                            "这一任务边界主张需要经验比较。",
                        ),
                    ),
                    evidence(
                        "decision-e3",
                        "value_judgement",
                        (
                            "Capacity for reflective rejection is central to decision autonomy.",
                            "反思性拒绝的能力是决策自主的核心。",
                        ),
                        (
                            "Normative definition of autonomy.",
                            "对自主的规范性定义。",
                        ),
                        status="not_applicable",
                    ),
                ],
                [
                    (
                        "What improves average accuracy may harm calibration for outliers or changing goals.",
                        "提高平均准确率未必不会损害异常用户或变化目标下的校准。",
                    ),
                    (
                        "The question does not specify a task domain, population or time horizon.",
                        "问题未限定任务领域、人群或时间范围。",
                    ),
                ],
                [
                    (
                        "Pre-register outcomes: accuracy, regret, calibration, exploration breadth, switching time and ability to explain reasons.",
                        "预先登记结果：准确性、后悔、校准、探索广度、改变主意的能力与理由表述。",
                    ),
                    (
                        "Compare personalised, generic and user-controlled-augmentation conditions on the same tasks.",
                        "在同一任务上比较个性化、通用与用户可控增强三种条件。",
                    ),
                ],
                [
                    (
                        "Independent judgment is compatible with using tools and seeking advice.",
                        "独立判断并不排斥使用工具或寻求建议。",
                    ),
                    (
                        "Decision quality needs criteria that differ by task and stakes.",
                        "决策质量标准应随任务与风险变化。",
                    ),
                ],
            ),
        },
        {
            "id": "platform-ethicist",
            "name": "Leila Haddad",
            "role": texts(("Platform Governance & AI Ethics", "平台治理与 AI 伦理"))[0],
            "kind": "domain",
            "archetype": "platform_ethicist",
            "initials": "LH",
            "accent": "burgundy",
            "expertise": texts(
                ("Autonomy, manipulation and contestability", "自主、操纵与可争议性"),
                ("Accountability and AI governance", "问责与 AI 治理"),
            ),
            "objectives": texts(
                ("Examine power asymmetry between system designers and users", "考察系统设计者与用户之间的权力不对称"),
                ("Define safeguards, accountability and redress for personalised systems", "界定个性化系统的保障、问责与救济"),
            ),
            "selection_reason": {
                "en": "Makes unequal power, manipulation and institutional accountability visible.",
                "zh": "揭示权力不对称、操纵与制度问责问题。",
            },
            "findings": finding(
                (
                    "The ethical issue begins before an individual chooses: designers select which signals define the user, which options are computable and what counts as success. Personalisation can manipulate even without false claims when it exploits emotional vulnerability, hides commercial incentives or makes refusal costly. Conversely, it can enhance autonomy for people who face cognitive, sensory or information barriers. Governance must therefore shift from 'did the user consent?' to whether the system supports informed refusal, audit and redress.",
                    "伦理问题在个体作出选择前就已出现：设计者决定哪些信号代表用户、哪些选项可被计算，以及什么算成功。个性化即使不作虚假陈述，也可能通过利用情绪脆弱、隐藏商业激励或提高拒绝成本来实施操纵。反过来，它也能为面临认知、感官或信息障碍的人增强自主。因此治理不能只问“用户是否同意”，还要看系统是否支持知情拒绝、审计与救济。",
                ),
                [
                    (
                        "Transparency about data use does not by itself remove power asymmetry or manipulation risk.",
                        "仅披露数据使用并不足以消除权力不对称或操纵风险。",
                    ),
                    (
                        "Contestability requires a visible reason, an alternative path and meaningful ability to exit.",
                        "可争议性需要可见理由、替代路径与真正可行的退出方式。",
                    ),
                    (
                        "Accessibility is not a side case: reduced-friction assistance may be essential for equal participation.",
                        "无障碍不是边缘案例：降低摩擦的辅助可能是平等参与的必要条件。",
                    ),
                ],
                [
                    evidence(
                        "ethics-e1",
                        "value_judgement",
                        (
                            "Informed refusal is a stronger autonomy standard than disclosure alone.",
                            "知情拒绝比单纯披露更强的自主标准。",
                        ),
                        (
                            "Normative governance position.",
                            "规范性治理立场。",
                        ),
                        status="not_applicable",
                    ),
                    evidence(
                        "ethics-e2",
                        "inference",
                        (
                            "Personalisation can be accommodative and manipulative at the same time for different users.",
                            "个性化可以同时对不同用户具有适配性与操纵性。",
                        ),
                        (
                            "Inference from asymmetric user capability and provider power.",
                            "基于用户能力与平台权力不对称的推论。",
                        ),
                    ),
                    evidence(
                        "ethics-e3",
                        "unverified_claim",
                        (
                            "Emotional profiling and dark-pattern design are present in some personalised products.",
                            "部分个性化产品存在情绪画像与暗黑模式。",
                        ),
                        (
                            "Requires product-specific audit; no product was named or inspected.",
                            "需针对具体产品审计；题目未指定或检查任何产品。",
                        ),
                    ),
                ],
                [
                    (
                        "Governance mechanisms can themselves be paternalistic if they remove choices from competent adults.",
                        "若治理机制替有能力的成年人删除选择，也可能变成家长主义。",
                    ),
                    (
                        "The question does not name a platform, model or vulnerable group.",
                        "题目未指定平台、模型或特定脆弱群体。",
                    ),
                ],
                [
                    (
                        "Require logs, independent audits and user-accessible explanations before high-stakes recommendation.",
                        "高风险推荐前要求日志、独立审计与用户可访问的解释。",
                    ),
                    (
                        "Design refusal, divergence and deletion as first-class controls, not buried settings.",
                        "把拒绝、偏离推荐与删除设计成一等控制，而非埋在设置里。",
                    ),
                ],
                [
                    (
                        "Autonomy is relational: it depends on options, support and power, not isolation.",
                        "自主是关系性的：取决于选项、支持与权力，而非孤立。",
                    ),
                    (
                        "Assistance can be enabling or extracting depending on incentive and design.",
                        "辅助究竟赋能还是攫取价值，取决于激励与设计。",
                    ),
                ],
            ),
        },
    ]

    reviewer_findings: dict[str, dict[str, Any]] = {
        "explorer": finding(
            (
                "The question lacks a third design: plural AI. Instead of one increasingly personalised system, explore independent agents with different assumptions, deliberately adversarial devils, structured wait periods, anonymous comparison and a 'personalisation off' switch. These designs test whether diversity can be added without making users decide in isolation.",
                "这个问题缺少第三种设计：多元 AI。与其让一个系统越来越个性化，不如探索具有不同假设的独立智能体、刻意唱反调的挑战者、强制等待期、匿名对照，以及“一键关闭个性化”。这些设计检验能否在不要求用户孤立决策的情况下增加多样性。",
            ),
            [
                (
                    "A panel of correlated personalised assistants may create false independence unless their evidence and incentives differ.",
                    "如果证据与激励不同，相关个性化助手可能制造虚假独立感。",
                ),
                (
                    "Deliberate epistemic friction—contrastive summaries and cooling-off periods—may protect reflection better than explanation alone.",
                    "对比摘要与冷静期等刻意设置的认识摩擦，可能比单纯解释更能保护反思。",
                ),
                (
                    "An offline or generic baseline can serve as a control condition.",
                    "离线或通用基线可充当对照条件。",
                ),
            ],
            [
                evidence(
                    "ai-explorer-e1",
                    "inference",
                    (
                        "Diversity in prompts alone does not guarantee independent evidence or incentives.",
                        "仅提示词多样并不能保证证据或激励独立。",
                    ),
                    (
                        "Reasoning from correlated-error risk.",
                        "基于相关错误风险的推论。",
                    ),
                ),
                evidence(
                    "ai-explorer-e2",
                    "unverified_claim",
                    (
                        "Contrastive views can reduce anchoring for some users.",
                        "对部分用户而言，对比视图能降低锚定。",
                    ),
                    (
                        "Plausible design hypothesis needing a controlled test.",
                        "合理的设计假设，需要对照实验检验。",
                    ),
                ),
                evidence(
                    "ai-explorer-e3",
                    "value_judgement",
                    (
                        "Plurality is valuable even when it reduces short-term satisfaction.",
                        "即使多元视角会降低短期满意度，它仍具有价值。",
                    ),
                    (
                        "Normative stance on intellectual diversity.",
                        "关于智识多样性的规范性立场。",
                    ),
                    status="not_applicable",
                ),
            ],
            [
                (
                    "Extra views can overload users and worsen decisions if poorly summarised.",
                    "若整理不当，额外视角会增加认知负担并恶化决策。",
                ),
                (
                    "Diversity may be simulated by one model and therefore correlated.",
                    "多元视角可能仍由一个模型模拟，因而存在相关性。",
                ),
            ],
            [
                (
                    "Add a generic non-personalised baseline and a plural-agent condition to any evaluation.",
                    "在任何评估中加入非个性化基线与多元智能体条件。",
                ),
                (
                    "Test whether users can choose which lenses to see before the recommendation appears.",
                    "测试用户能否在推荐出现前选择查看哪些视角。",
                ),
            ],
            [
                (
                    "A short contrastive summary can keep alternatives visible without creating overload.",
                    "简短对比摘要能在不制造过载的情况下保留替代观点。",
                ),
                (
                    "Design experiments need to measure learning as well as choice.",
                    "设计实验需要同时测量学习与选择。",
                ),
            ],
        ),
        "critic": finding(
            (
                "The question assumes 'increasingly personalised' is a single treatment and 'independent decision-making' a single outcome. Both are bundles. Personalisation can mean memory, behavioural inference, adaptive framing, recommendation ranking or persuasive language. Independence can mean privacy, non-domination, cognitive capacity or quality of judgment. Until these are separated, both a utopian and dystopian answer are unfalsifiable.",
                "问题假定“越来越个性化”是单一处理，而“独立决策”是单一结果，但两者都是组合概念。个性化可以指记忆、行为推断、自适应框架、推荐排序或说服语言；独立可以指隐私、不受支配、认知能力或判断质量。不拆开这些维度，乌托邦与反乌托邦式答案都不可证伪。",
            ),
            [
                (
                    "Strongest restrictive case: adaptive persuasion reduces users' search breadth and changes preferences without their awareness.",
                    "最强限制案例：自适应说服减少用户探索广度，并在其不知情时改变偏好。",
                ),
                (
                    "Strongest enabling case: support for users with executive-function or information-processing barriers that makes meaningful participation possible.",
                    "最强赋能案例：为执行功能或信息处理有障碍的用户提供支持，使其能够真正参与。",
                ),
                (
                    "A richer system can increase felt authorship while decreasing actual control; satisfaction data would hide that.",
                    "更丰富的系统可能提升主观作者感却降低实际控制；满意度数据会掩盖这一差异。",
                ),
            ],
            [
                evidence(
                    "ai-critic-e1",
                    "inference",
                    (
                        "Compound constructs make the prompt hard to falsify.",
                        "复合概念使题目难以证伪。",
                    ),
                    (
                        "Conceptual analysis of the question.",
                        "对问题的概念分析。",
                    ),
                ),
                evidence(
                    "ai-critic-e2",
                    "value_judgement",
                    (
                        "Satisfaction is insufficient as a measure of autonomy.",
                        "满意度不足以衡量自主。",
                    ),
                    (
                        "Normative evaluative judgment.",
                        "规范性评价判断。",
                    ),
                    status="not_applicable",
                ),
                evidence(
                    "ai-critic-e3",
                    "inference",
                    (
                        "Manipulation is more plausible where preference inference is hidden and refusal is costly.",
                        "当偏好推断不透明且拒绝成本高时，操纵更可能发生。",
                    ),
                    (
                        "Mechanistic inference requiring empirical verification.",
                        "需要经验核实的机制推论。",
                    ),
                ),
            ],
            [
                (
                    "Some users may deliberately delegate decisions and value outcomes over process autonomy.",
                    "部分用户可能主动委托决策，更看重结果而非过程自主。",
                ),
                (
                    "Overly strong checks can create decision fatigue and exclusion.",
                    "过强的核查步骤可能制造决策疲劳与排斥。",
                ),
            ],
            [
                (
                    "Create a 2×2 of personalisation type × independence outcome before choosing evidence.",
                    "选择证据前先建立“个性化类型 × 独立结果”的二维矩阵。",
                ),
                (
                    "Include manipulation and exclusion as failure modes, not only accuracy.",
                    "除准确率外，把操纵与排斥列为失败模式。",
                ),
            ],
            [
                (
                    "Both benefits and harms may coexist across people and tasks.",
                    "益处与伤害可能在不同人和任务间并存。",
                ),
                (
                    "Agentic value choices must remain visible to users.",
                    "涉及能动性的价值选择必须对用户可见。",
                ),
            ],
        ),
        "auditor": finding(
            (
                "No external HCI, psychology or platform study was retrieved. The panel can define mechanisms and propose an evaluation, but cannot claim a general effect size, brain effect or proportion of users harmed. Evidence must specify the system, task, population, comparison condition and outcome measure.",
                "本次未检索外部 HCI、心理学或平台研究。专家组可以定义机制并提出评估，但不能声称一般效应量、大脑效应或受损用户比例。证据必须说明系统、任务、人群、对照条件与结果指标。",
            ),
            [
                (
                    "A study of shopping recommendations cannot establish effects on medical or political decisions.",
                    "关于购物推荐的研究不能证明对医疗或政治决策的影响。",
                ),
                (
                    "Separate observed behaviour, self-report and normative interpretation in every claim.",
                    "每项主张都应区分观察行为、自陈与规范性诠释。",
                ),
                (
                    "Algorithmic audits must name the model version, interface and date because personalisation changes.",
                    "算法审计必须注明模型版本、界面与日期，因为个性化会变化。",
                ),
            ],
            [
                evidence(
                    "ai-auditor-e1",
                    "verified_fact",
                    (
                        "The prompt asks whether more personalised AI improves or restricts independent human decision-making.",
                        "题目询问越来越个性化的 AI 是改善还是限制人类的独立决策。",
                    ),
                    (
                        "Directly supplied in the prompt.",
                        "直接来自题目。",
                    ),
                    status="verified",
                    source_label="Original user prompt",
                ),
                evidence(
                    "ai-auditor-e2",
                    "unverified_claim",
                    (
                        "Personalised AI generally narrows or improves decisions.",
                        "个性化 AI 通常会收窄或改善决策。",
                    ),
                    (
                        "No task-specific study or dataset was supplied.",
                        "未提供任务相关研究或数据集。",
                    ),
                ),
                evidence(
                    "ai-auditor-e3",
                    "inference",
                    (
                        "Before-after and generic-versus-personalised comparisons are needed to estimate causal effects.",
                        "需要前后测与通用/个性化对照来估计因果效应。",
                    ),
                    (
                        "Causal-design inference.",
                        "因果设计推论。",
                    ),
                ),
            ],
            [
                (
                    "Self-reported independence may be biased by fluency or trust.",
                    "主观独立感可能受流畅度或信任影响产生偏差。",
                ),
                (
                    "The demo cannot establish current commercial practices of any provider.",
                    "演示无法确认任何供应商当前的商业实践。",
                ),
            ],
            [
                (
                    "Do not cite imagined studies or percentages; retrieve and read sources first.",
                    "不要引用虚构研究或百分比；先检索并阅读来源。",
                ),
                (
                    "Register constructs, recruitment and analysis before running a comparison.",
                    "开展比较前预登记概念、招募与分析方案。",
                ),
            ],
            [
                (
                    "Truthful uncertainty is part of a usable answer.",
                    "诚实呈现不确定性本身就是可用答案的一部分。",
                ),
                (
                    "Users want to distinguish evidence from design reasoning.",
                    "用户需要区分证据与设计推理。",
                ),
            ],
        ),
        "outsider": finding(
            (
                "An outsider asks why independence is imagined as a solitary person resisting advice. Human judgment has always been shaped by parents, friends, books and institutions. The test is not whether AI is absent, but whether a person can notice influence, hold a reason as their own, seek another view and change course. Assistance that makes this possible for disabled or overloaded people may enlarge independence.",
                "局外观察者会问：为什么“独立”被想象成一个孤独的人抵抗所有建议？人的判断一直受父母、朋友、书籍与制度塑造。关键测试不是 AI 是否在场，而是一个人能否察觉影响、把理由当作自己的、寻求另一种观点并改变方向。若辅助能让残障或信息过载者做到这一点，它反而可能扩大独立。",
            ),
            [
                (
                    "Independence is capacity within relationships, not purity from influence.",
                    "独立是关系中的能力，而非免受一切影响。",
                ),
                (
                    "People with memory, attention, vision or language barriers may experience personalisation as access, not surveillance.",
                    "有记忆、注意、视觉或语言障碍的人可能把个性化体验为可及性，而非监视。",
                ),
                (
                    "The overlooked risk is not only manipulation but humiliation: systems that make users prove they are rational enough to opt out.",
                    "除操纵外，另一个被忽略的风险是羞辱：系统要求用户证明自己足够理性才能退出。",
                ),
            ],
            [
                evidence(
                    "ai-outsider-e1",
                    "value_judgement",
                    (
                        "Relational autonomy is more realistic than solitary independence.",
                        "关系性自主比孤立式独立更现实。",
                    ),
                    (
                        "Normative philosophical stance.",
                        "规范性哲学立场。",
                    ),
                    status="not_applicable",
                ),
                evidence(
                    "ai-outsider-e2",
                    "unverified_claim",
                    (
                        "Accessibility needs vary widely across users and tasks.",
                        "无障碍需求会因用户与任务而差异很大。",
                    ),
                    (
                        "Requires participatory research and accessible co-design.",
                        "需要参与式研究与无障碍共创。",
                    ),
                ),
                evidence(
                    "ai-outsider-e3",
                    "inference",
                    (
                        "Consent mechanisms can exclude users if they assume high literacy and stable attention.",
                        "若默认用户具备高读写能力与稳定注意力，同意机制可能造成排斥。",
                    ),
                    (
                        "Inclusive-design inference.",
                        "包容性设计推论。",
                    ),
                ),
            ],
            [
                (
                    "A supportive relationship can still be exploitative; access and power must be analysed together.",
                    "支持性关系仍可能具有剥削性；可及性与权力必须一起分析。",
                ),
                (
                    "The outsider lacks direct accounts from disabled users and should not speak for them.",
                    "局外者缺少残障用户的直接叙述，不应替其发言。",
                ),
            ],
            [
                (
                    "Include disabled, older and low-literacy users as co-designers rather than edge cases.",
                    "把残障、年长与低读写用户作为共创者，而非边缘案例。",
                ),
                (
                    "Define independence through observable capacities, not solitary behaviour.",
                    "用可观察能力定义独立，而不是孤立行为。",
                ),
            ],
            [
                (
                    "Autonomy support can be enabling and protective at once.",
                    "支持自主可以同时具有赋能与保护作用。",
                ),
                (
                    "Participatory design is needed to avoid imposing one model of the rational user.",
                    "需要参与式设计，避免强加单一理性用户模型。",
                ),
            ],
        ),
    }

    cross_reviews = [
        cross_review(
            "ai-cr-1",
            "explorer",
            "Noor Vale",
            "human-ai-interaction",
            "Answer A",
            "qualified_support",
            (
                "The contestability argument is strong, but the answer stays inside a single-assistant paradigm and misses plural or adversarial designs.",
                "可争议性论证很有力，但回答仍局限在单一助手范式，遗漏多元或对抗式设计。",
            ),
            [
                flag(
                    "missing_alternatives",
                    (
                        "Users should be able to inspect, challenge, edit and leave the loop.",
                        "用户应能查看、质疑、修改并退出回路。",
                    ),
                    (
                        "These controls still rely on the same personalised model; independently sourced alternative views and non-personalised baselines should be tested.",
                        "这些控制仍依赖同一个个性化模型；应测试独立来源的替代观点与非个性化基线。",
                    ),
                    "material",
                )
            ],
        ),
        cross_review(
            "ai-cr-2",
            "explorer",
            "Noor Vale",
            "decision-scientist",
            "Answer B",
            "support",
            (
                "The counterfactual and comparison conditions directly address the missing evidence and plural design space.",
                "反事实与对照条件直接回应了证据缺口与多元设计空间。",
            ),
            [],
        ),
        cross_review(
            "ai-cr-3",
            "critic",
            "Elias Voss",
            "human-ai-interaction",
            "Answer A",
            "qualified_support",
            (
                "The design conditions are useful, but 'perceived ownership' and actual authorship may diverge; satisfaction could conceal reduced control.",
                "设计条件很有用，但“感知所有权”与真实作者权可能分离；满意度可能掩盖控制力下降。",
            ),
            [
                flag(
                    "weak_evidence",
                    (
                        "Users can inspect and challenge the recommendation.",
                        "用户可以查看并质疑推荐。",
                    ),
                    (
                        "A visible explanation does not prove the user can generate independent reasons or recognize hidden persuasion; the outcome needs behavioural tests.",
                        "可见解释不能证明用户能生成独立理由或识别隐藏说服；结果需要行为测试。",
                    ),
                    "moderate",
                )
            ],
        ),
        cross_review(
            "ai-cr-4",
            "critic",
            "Elias Voss",
            "decision-scientist",
            "Answer B",
            "support",
            (
                "Separating accuracy, regret, calibration and exploration breadth makes the question much harder to answer with marketing claims.",
                "把准确率、后悔、校准与探索广度分开，能让营销说法更难蒙混过关。",
            ),
            [],
        ),
        cross_review(
            "ai-cr-5",
            "auditor",
            "Imani Park",
            "human-ai-interaction",
            "Answer A",
            "qualified_support",
            (
                "The answer clearly frames design mechanisms as inference, but default and trust claims remain general patterns rather than tested results.",
                "该回答清楚地把设计机制写成推论，但关于默认设置与信任的判断仍是一般模式，而非测试结果。",
            ),
            [
                flag(
                    "unsupported_claims",
                    (
                        "Users often accept defaults without reviewing alternatives.",
                        "用户经常不审阅备选项就接受默认设置。",
                    ),
                    (
                        "This should retain an unverified label until a task and population are observed.",
                        "在观察具体任务与人群前，应保持未核实标签。",
                    ),
                    "minor",
                )
            ],
        ),
        cross_review(
            "ai-cr-6",
            "auditor",
            "Imani Park",
            "platform-ethicist",
            "Answer C",
            "qualified_support",
            (
                "The governance argument is normative and coherent; claims about emotional profiling and dark patterns need product-specific evidence.",
                "治理论证规范且连贯；关于情绪画像与暗黑模式的主张需要具体产品证据。",
            ),
            [
                flag(
                    "weak_evidence",
                    (
                        "Personalisation can exploit emotional vulnerability and hide commercial incentives.",
                        "个性化可能利用情绪脆弱并隐藏商业激励。",
                    ),
                    (
                        "These are plausible mechanisms but no named product or audit was supplied; they must remain conditional.",
                        "这些机制合理，但没有具体产品或审计证据；必须保持条件性。",
                    ),
                    "moderate",
                )
            ],
        ),
        cross_review(
            "ai-cr-7",
            "outsider",
            "Theo Arden",
            "critic",
            "Answer B",
            "support",
            (
                "The construct-bundling challenge is rigorous, and the critic remembers that autonomy is not measured by satisfaction alone.",
                "对复合概念的批评很严谨，且质疑者记得自主不能仅由满意度衡量。",
            ),
            [],
        ),
        cross_review(
            "ai-cr-8",
            "outsider",
            "Theo Arden",
            "human-ai-interaction",
            "Answer A",
            "challenge",
            (
                "The design obligations are sensible, but they assume a literate, attentive, non-disabled user who can continuously contest the system.",
                "这些设计义务很合理，却默认用户有读写能力、注意力稳定且非残障，能够持续质疑系统。",
            ),
            [
                flag(
                    "incorrect_assumption",
                    (
                        "Users can inspect, challenge, edit and leave the loop.",
                        "用户能够查看、质疑、修改并退出回路。",
                    ),
                    (
                        "Not all users have the cognitive or time capacity for continuous contestability; assisted and collective safeguards are needed.",
                        "并非所有用户都有持续质疑的认知或时间能力；需要辅助式与集体保障。",
                    ),
                    "material",
                )
            ],
        ),
    ]

    bias_audit = make_bias_audit(
        {
            "sycophancy": (
                "possible",
                (
                    "The question contains both 'improve' and 'restrict', but the first-ranked conditional answer may still feel agreeable to either reader.",
                    "题目同时包含“改善”与“限制”，但排在第一的有条件回答可能让任一方读者都觉得顺耳。",
                ),
                (
                    "The specialist answers refuse a single verdict, which reduces direct preference echoing, yet the synthesis still adopts the word 'independence' from the prompt.",
                    "专家回答拒绝单一判决，减少了直接迎合；但综合仍沿用题目中的“独立”一词与框架。",
                ),
                (
                    "No user satisfaction or persuasion test was performed.",
                    "未进行用户满意度或说服效果测试。",
                ),
            ),
            "confirmation_bias": (
                "possible",
                (
                    "Each domain expert selects mechanisms that fit a favourite research tradition—interaction design, choice architecture or governance.",
                    "每位领域专家都选择契合自身研究传统的机制——交互设计、选择架构或治理。",
                ),
                (
                    "Contradictory mechanisms are still preserved, but the panel does not yet have empirical data to select among them.",
                    "相反机制得到保留，但专家组仍缺少经验数据在它们之间选优。",
                ),
                (
                    "Conceptual expertise can bias which evidence seems relevant.",
                    "概念专长会影响哪些证据显得相关。",
                ),
            ),
            "anchoring_bias": (
                "possible",
                (
                    "The words 'increasingly personalised' anchor discussion on system-first adaptation rather than plural or generic baselines.",
                    "“越来越个性化”的措辞把讨论锚定在系统主导的适配，而非多元或通用基线。",
                ),
                (
                    "Explorer adds a non-personalised baseline and plural-agent condition; the decision designer adds counterfactual comparisons.",
                    "探索者加入非个性化基线与多元智能体条件；决策专家加入反事实对照。",
                ),
                (
                    "The anchor cannot be removed from the original question, only made visible.",
                    "原始问题的锚点无法删除，只能被显性化。",
                ),
            ),
            "over_personalisation": (
                "not_observed",
                (
                    "No personal history or profile was supplied to independent agents in objective-first mode.",
                    "Objective First 模式下，独立智能体未读取个人历史或档案。",
                ),
                (
                    "The after-order uses a declared demo lens about protecting independent judgment and retains every framing.",
                    "后置排序使用明确标注的“保护独立判断”演示取向，并保留所有框架。",
                ),
                (
                    "The system cannot observe personalisation inferred from metadata outside the task.",
                    "系统无法观察任务之外由元数据推断的个性化。",
                ),
            ),
            "premature_closure": (
                "possible",
                (
                    "The initial theorem 'depends on design' closes the issue at a high level before a task or user group is chosen.",
                    "初始的“取决于设计”在任务或用户群体尚未选择前，就在高层面上结束了争论。",
                ),
                (
                    "Chair requests a 2×2 construct map and comparative design; the report keeps both enabling and restricting evidence route open.",
                    "主席要求补充 2×2 概念图与比较设计；报告同时保留赋能与限制两种证据路径。",
                ),
                (
                    "Readers may quote 'it depends' and skip the action protocol.",
                    "读者可能只记住“取决于”，忽略行动协议。",
                ),
            ),
            "groupthink": (
                "not_observed",
                (
                    "The critic attacks the question's construct bundling; the outsider challenges the rational-user assumption in a design answer.",
                    "质疑者攻击题目的复合概念；局外观察者挑战设计中隐含的理性用户假设。",
                ),
                (
                    "Material disagreements over task generality and relational autonomy remain visible.",
                    "关于任务普适性与关系性自主的实质分歧被保留。",
                ),
                (
                    "Shared academic norms across simulated experts may smooth over practical disagreement.",
                    "模拟专家共享的学术规范可能平滑掉实践分歧。",
                ),
            ),
            "automation_bias": (
                "insufficient_evidence",
                (
                    "The user has not used a recommendation, accepted one or had a chance to over-rely on the council.",
                    "用户尚未使用或接受推荐，也没有机会过度依赖委员会。",
                ),
                (
                    "Automation bias is a human–system interaction effect requiring observed reliance and outcome data.",
                    "自动化偏误是人机交互效应，需要观察依赖与结果数据。",
                ),
                (
                    "No interaction trial exists.",
                    "当前没有交互试验。",
                ),
            ),
            "false_consensus": (
                "not_observed",
                (
                    "Disagreement is explicit about generality and about what independence means for people with different capacities.",
                    "专家组就结论普适性以及不同能力人群的“独立”含义存在明确分歧。",
                ),
                (
                    "No number or vote is used to turn specialist opinion into consensus.",
                    "系统未用数字或投票把专家意见包装为共识。",
                ),
                (
                    "Agreement on research design does not prove agreement on empirical effects.",
                    "在研究设计上的一致不能证明对经验效应有一致结论。",
                ),
            ),
        },
        (
            "The audit evaluates the simulated deliberation text; it does not imply any real provider's personalisation practices were tested.",
            "本审查针对模拟审议文本，不代表测试了任何真实供应商的个性化实践。",
        ),
    )

    adaptive_decisions = [
        {
            "id": "ai-decision-1",
            "round": 1,
            "decision": "continue",
            "rationale": {
                "en": "The panel still conflates types of personalisation with types of independence. A bounded supplemental round should produce a construct matrix and a comparative evaluation protocol including accessibility.",
                "zh": "专家组仍在混淆个性化类型与独立类型。一次有边界的补充评估应产出概念矩阵与包含无障碍视角的比较评估协议。",
            },
            "requests": [
                {
                    "target_expert_id": "decision-scientist",
                    "prompt": {
                        "en": "Build the personalisation × independence matrix and define outcomes and controls for each cell.",
                        "zh": "建立“个性化 × 独立”矩阵，并为每个单元定义结果与对照。",
                    },
                    "reason": {
                        "en": "Convert the conceptual dispute into testable hypotheses.",
                        "zh": "把概念争议转化为可检验假设。",
                    },
                },
                {
                    "target_expert_id": "human-ai-interaction",
                    "prompt": {
                        "en": "Adapt the test protocol for disabled and attention-constrained users without making accessibility an afterthought.",
                        "zh": "调整测试协议以纳入残障与注意力受限用户，不把无障碍当作事后补充。",
                    },
                    "reason": {
                        "en": "Test whether the outsider's enabling case changes the design.",
                        "zh": "检验局外观察者的赋能案例是否会改变设计。",
                    },
                },
            ],
            "questions_for_user": [
                {
                    "en": "Which decision domain should anchor the analysis: consumption, study, work, health or civic choice?",
                    "zh": "希望以哪个决策领域为分析锚点：消费、学习、工作、健康还是公共选择？",
                },
                {
                    "en": "Do you define independence primarily as privacy, non-manipulation, decision quality or capability?",
                    "zh": "你把独立主要定义为隐私、不受操纵、决策质量还是能力？",
                },
            ],
            "is_demo": True,
        },
        {
            "id": "ai-decision-2",
            "round": 2,
            "decision": "finish",
            "rationale": {
                "en": "The supplemental round produced a concrete 2×2 evaluation design and accessibility safeguards. Further speculative rounds would replace expected evidence with repetition; the task now requires a domain and empirical data.",
                "zh": "补充评估形成了具体的 2×2 评估设计与无障碍保障。继续推测只会用重复替代证据；当前需要先确定领域并收集经验数据。",
            },
            "requests": [],
            "questions_for_user": [
                {
                    "en": "Would a later real-model run help adapt the protocol to a specific AI product and decision task?",
                    "zh": "后续真实模型运行是否可用于把协议适配到具体 AI 产品与决策任务？",
                }
            ],
            "is_demo": True,
        },
    ]

    supplemental_rounds = [
        {
            "id": "ai-supplement-1",
            "round": 1,
            "trigger": {
                "en": "The chair requested a construct matrix and an inclusive evaluation design.",
                "zh": "主席要求补充概念矩阵与包容性评估设计。",
            },
            "responses": [
                {
                    "expert_id": "decision-scientist",
                    "expert_name": "Dr. Julian Mercer",
                    "summary": {
                        "en": "Cross two personalisation types—memory-based adaptation and adaptive persuasion—with four outcomes: choice accuracy, exploration breadth, calibration and authored rejection. Compare generic AI, personalised AI, user-controlled filters and independent plural advisers in a within-person counterbalanced study; measure a 24-hour delay condition and regret after outcome feedback.",
                        "zh": "将两类个性化——基于记忆的适配与自适应说服——与四项结果交叉：选择准确率、探索广度、校准与主动拒绝。采用受试者内平衡实验，比较通用 AI、个性化 AI、用户可控筛选器与独立多元顾问；加入 24 小时延迟条件，并在结果反馈后测量后悔。",
                    },
                    "key_points": [
                        {
                            "en": "Distinguish felt authorship from an independently generated reason.",
                            "zh": "区分主观作者感与独立生成理由的能力。",
                        },
                        {
                            "en": "Include a generic baseline so personalisation's marginal effect can be isolated.",
                            "zh": "纳入通用基线，以分离个性化的边际效应。",
                        },
                    ],
                    "revisions": [
                        {
                            "en": "Replaces a single improve/restrict verdict with moderation hypotheses by personalisation type, task familiarity and stakes.",
                            "zh": "用“个性化类型、任务熟悉度与风险水平”的调节假设，取代单一改善/限制判决。",
                        }
                    ],
                    "evidence": [
                        evidence(
                            "ai-supp-1-e1",
                            "inference",
                            (
                                "Within-person counterbalancing can reduce stable individual-difference confounding.",
                                "受试者内平衡可减少稳定的个体差异混淆。",
                            ),
                            (
                                "Experimental-design inference; statistical power is not estimated.",
                                "实验设计推论；尚未估计统计功效。",
                            ),
                        )
                    ],
                    "uncertainties": [
                        {
                            "en": "Learning effects and novelty may contaminate repeated conditions; washout periods are needed.",
                            "zh": "重复条件可能受学习与新异效应污染，需要洗脱期。",
                        }
                    ],
                },
                {
                    "expert_id": "human-ai-interaction",
                    "expert_name": "Dr. Anika Rao",
                    "summary": {
                        "en": "Co-design the low-friction condition with disabled and attention-constrained users. Treat assistance that lowers working-memory load as potentially autonomy-enabling, while preserving opt-in data controls, a human advocate option and a mode where the recommendation appears only after the user commits an initial reason.",
                        "zh": "与残障及注意力受限用户共创低摩擦条件。把降低工作记忆负担的辅助视为潜在自主赋能，同时保留主动授权数据控制、人工支持选项，以及“用户先写下初步理由后才显示推荐”的模式。",
                    },
                    "key_points": [
                        {
                            "en": "Measure access and exclusion alongside manipulation and dependence.",
                            "zh": "在操纵与依赖之外，也测量可及性与排斥。",
                        },
                        {
                            "en": "Do not equate simple interfaces with diminished control.",
                            "zh": "不要把简洁界面等同于控制减弱。",
                        },
                    ],
                    "revisions": [
                        {
                            "en": "Adds 'reason first, recommendation second' as both a research condition and a product safeguard.",
                            "zh": "把“理由在先、推荐在后”同时加入研究条件与产品保障。",
                        }
                    ],
                    "evidence": [
                        evidence(
                            "ai-supp-1-e2",
                            "inference",
                            (
                                "Writing an initial reason before seeing a recommendation may make anchoring easier to observe.",
                                "在看到推荐前写下初步理由，可能让锚定更可观察。",
                            ),
                            (
                                "Design hypothesis; effects must be measured rather than assumed.",
                                "设计假设；效应需要测量而非预设。",
                            ),
                        )
                    ],
                    "uncertainties": [
                        {
                            "en": "Requiring user effort can worsen exclusion for people with limited time or capacity.",
                            "zh": "强制用户投入努力可能加剧时间或能力受限者的排斥。",
                        }
                    ],
                },
            ],
            "is_demo": True,
        }
    ]

    personalisation = {
        "mode": "objective_first",
        "before_label": {
            "en": "Objective order — balanced evidence before the autonomy-protection lens",
            "zh": "客观排序 — 应用自主保护取向之前的证据平衡",
        },
        "after_label": {
            "en": "After personalisation — structural protection of independent judgment weighted",
            "zh": "个性化之后 — 提高结构性独立判断保护的权重",
        },
        "options": [
            {
                "id": "conditional-design",
                "label": {
                    "en": "Conditional design thesis",
                    "zh": "有条件的设设计论",
                },
                "rank_before": 1,
                "rank_after": 4,
                "summary": {
                    "en": "Effects depend on task, personalisation type and whether users can contest and reverse recommendations.",
                    "zh": "效应取决于任务、个性化类型，以及用户能否质疑和逆转推荐。",
                },
                "preference_fit": [
                    {
                        "en": "Balanced and broadly defensible, but less specific about institutional safeguards.",
                        "zh": "平衡且总体稳健，但对制度性保障不够具体。",
                    }
                ],
                "tradeoffs": [
                    {
                        "en": "Can sound like 'it depends' without a falsifiable protocol.",
                        "zh": "若缺少可证伪协议，容易变成“取决于”的空泛回答。",
                    }
                ],
                "expert_support": ["human-ai-interaction", "decision-scientist"],
                "preserved_reason": {
                    "en": "Retained as the best overall map even though protective designs move ahead under this lens.",
                    "zh": "仍是总体地图，尽管在该取向下保护性设计排在前面。",
                },
            },
            {
                "id": "augmentation",
                "label": {
                    "en": "Augmentation thesis: narrow search, boost capability",
                    "zh": "增强论：收窄搜索、提升能力",
                },
                "rank_before": 2,
                "rank_after": 5,
                "summary": {
                    "en": "Personalisation lowers cognitive load and expands access for many users and routine tasks.",
                    "zh": "对许多用户与常规任务，个性化降低认知负担并扩大可及性。",
                },
                "preference_fit": [
                    {
                        "en": "Valuable for accessibility and efficiency, but requires evidence that short-term ease protects long-term agency.",
                        "zh": "对无障碍与效率有价值，但需证明短期便利保护长期能动。",
                    }
                ],
                "tradeoffs": [
                    {
                        "en": "Can conceal correlated errors, dependency and unequal capability.",
                        "zh": "可能掩盖相关错误、依赖与能力不平等。",
                    }
                ],
                "expert_support": ["human-ai-interaction", "outsider"],
                "preserved_reason": {
                    "en": "Kept visible because access benefits are a real counterweight to a purely protective lens.",
                    "zh": "保留，因为可及性收益是纯保护视角的重要制衡。",
                },
            },
            {
                "id": "restriction",
                "label": {
                    "en": "Restriction thesis: adaptive capture and dependence",
                    "zh": "限制论：自适应捕获与依赖",
                },
                "rank_before": 3,
                "rank_after": 2,
                "summary": {
                    "en": "Hidden adaptation can narrow exploration, exploit vulnerability and erode capacity for self-directed judgment.",
                    "zh": "隐藏适配可能收窄探索、利用脆弱性并侵蚀自主判断能力。",
                },
                "preference_fit": [
                    {
                        "en": "Directly targets risks the autonomy-protection lens prioritises, conditional on product evidence.",
                        "zh": "直接对应自主保护取向优先关注的风险，但需具体产品证据。",
                    }
                ],
                "tradeoffs": [
                    {
                        "en": "Can understate enabling uses and become technologically deterministic.",
                        "zh": "可能低估赋能用途并滑向技术决定论。",
                    }
                ],
                "expert_support": ["platform-ethicist", "critic"],
                "preserved_reason": {
                    "en": "Rises because the lens prioritises detection of structural threats to refusal and independent reasons.",
                    "zh": "上升，因为该取向优先识别对拒绝与独立理由的结构性威胁。",
                },
            },
            {
                "id": "task-allocation-checkpoints",
                "label": {
                    "en": "Task allocation + independent checkpoints",
                    "zh": "任务分工 + 独立检查点",
                },
                "rank_before": 4,
                "rank_after": 1,
                "summary": {
                    "en": "Assign AI to search and pattern work while reserving goal-setting, reason-first choice and reversals for the human; test with plural advisers and delay.",
                    "zh": "将搜索与模式整理交给 AI，把目标设定、理由在先的选择与逆转权留给人类；以多元顾问与延迟条件检验。",
                },
                "preference_fit": [
                    {
                        "en": "Most operational fit for protecting independent reasoning through concrete task boundaries and checkpoints.",
                        "zh": "最符合保护独立推理需求，因为把任务边界与检查点具体化。",
                    }
                ],
                "tradeoffs": [
                    {
                        "en": "Can impose excessive friction on competent or overloaded users unless modes adapt.",
                        "zh": "若模式不适配，可能给有能力或已过载用户造成过度摩擦。",
                    }
                ],
                "expert_support": ["decision-scientist", "explorer", "human-ai-interaction"],
                "preserved_reason": {
                    "en": "Moves to first because it converts autonomy protection into testable allocation rules and safeguards.",
                    "zh": "升至第一，因为它把自主保护转化为可测试的任务分配规则与保障。",
                },
            },
            {
                "id": "governance",
                "label": {
                    "en": "Auditable governance + meaningful refusal",
                    "zh": "可审计治理 + 实质拒绝权",
                },
                "rank_before": 5,
                "rank_after": 3,
                "summary": {
                    "en": "Independent audits, visible incentives, one-click generic mode and redress must constrain personalised influence.",
                    "zh": "独立审计、可见激励、一键通用模式与救济机制必须约束个性化影响。",
                },
                "preference_fit": [
                    {
                        "en": "Strong institutional complement to user-level checkpoints under an autonomy-protection lens.",
                        "zh": "在自主保护取向下，是用户级检查点的重要制度补充。",
                    }
                ],
                "tradeoffs": [
                    {
                        "en": "Can be slow to implement and must avoid paternalistic over-restriction.",
                        "zh": "落实可能较慢，并需避免家长主义的过度限制。",
                    }
                ],
                "expert_support": ["platform-ethicist", "auditor"],
                "preserved_reason": {
                    "en": "Rises because individual controls are insufficient without provider accountability.",
                    "zh": "上升，因为缺少供应商问责时，仅靠个体控制并不足够。",
                },
            },
        ],
        "changes": [
            {
                "option_id": "task-allocation-checkpoints",
                "from_rank": 4,
                "to_rank": 1,
                "reason": {
                    "en": "The disclosed lens converts general autonomy concern into concrete boundaries around goal-setting, reasons and reversal.",
                    "zh": "披露的取向把一般性自主担忧转化为目标设定、理由与逆转的具体边界。",
                },
            },
            {
                "option_id": "restriction",
                "from_rank": 3,
                "to_rank": 2,
                "reason": {
                    "en": "Rises because hidden persuasion and dependency directly threaten refusal and independent reasoning.",
                    "zh": "上升，因为隐藏说服与依赖直接威胁拒绝权与独立推理。",
                },
            },
            {
                "option_id": "governance",
                "from_rank": 5,
                "to_rank": 3,
                "reason": {
                    "en": "Institutional audit and redress become more important when autonomy is the organising concern.",
                    "zh": "当自主成为核心关切时，制度审计与救济更加重要。",
                },
            },
            {
                "option_id": "conditional-design",
                "from_rank": 1,
                "to_rank": 4,
                "reason": {
                    "en": "Remains the broad map, but moves behind options that name protective mechanisms.",
                    "zh": "仍是总体地图，但排到明确指出保护机制的选项之后。",
                },
            },
            {
                "option_id": "augmentation",
                "from_rank": 2,
                "to_rank": 5,
                "reason": {
                    "en": "Efficiency and accessibility remain important, yet need stronger proof of durable agency under this lens.",
                    "zh": "效率与可及性仍重要，但在此取向下需更强证据证明长效能动性。",
                },
            },
        ],
        "preserved": [
            {
                "en": "All five framings remain; none is deleted merely because it fits the preference less well.",
                "zh": "五种框架全部保留；没有任何选项仅因匹配度较低而被删除。",
            },
            {
                "en": "The augmentation thesis remains visible because disabled and overloaded users can be excluded by over-protection.",
                "zh": "增强论仍保留，因为过度保护也可能排斥残障或已过载用户。",
            },
        ],
        "disclosure": {
            "en": "Independent agents did not receive a stored profile. This demo applies a disclosed 'protect independent judgment' lens after objective synthesis and retains all five framings.",
            "zh": "独立智能体未读取已存个人档案。演示在客观综合后应用了明确标注的“保护独立判断”取向，并保留全部五种框架。",
        },
    }

    report = {
        "id": "ai-agency-report",
        "generated_at": "",
        "is_demo": True,
        "executive_summary": [
            {
                "en": "Personalised AI does not have one fixed effect on independence. It can improve fit and expand access by reducing cognitive load; it can restrict independence by narrowing search, exploiting hidden preference signals or making refusal costly. The deciding variables are task stakes, type of adaptation and user control.",
                "zh": "个性化 AI 对独立判断没有单一固定影响。它能通过降低认知负担改善匹配并扩大可及性，也能通过收窄搜索、利用隐藏偏好信号或提高拒绝成本来限制独立。决定性变量是任务风险、适配类型与用户控制。",
            },
            {
                "en": "The panel rejects a technology-only verdict. One side protects users through task allocation, reason-first choices, independent checks and reversal; another shows that the same safeguards can exclude disabled or overloaded users if designed as universal friction. Both positions are retained.",
                "zh": "专家组拒绝“技术本身决定一切”的结论。一方主张通过任务分工、理由在先、独立检查与逆转权保护用户；另一方指出，同样的通用摩擦会排斥残障或已过载用户。两种立场都被保留。",
            },
            {
                "en": "The strongest next step is a counterfactual evaluation comparing generic AI, personalised AI, user-controlled filters and independent plural advisers on accuracy, exploration breadth, calibration, regret, authored rejection and accessibility. No claim of general benefit or harm is justified before that evidence.",
                "zh": "最有价值的下一步是对照评估通用 AI、个性化 AI、用户可控筛选器与独立多元顾问，测量准确率、探索广度、校准、后悔、主动拒绝与可及性。在该证据出现前，不应断言普遍收益或伤害。",
            },
        ],
        "original_task": question,
        "evaluation_criteria": [
            {
                "en": "Separate personalisation types (memory, inference, persuasion, ranking)",
                "zh": "区分个性化类型（记忆、推断、说服、排序）",
            },
            {
                "en": "Separate independence outcomes (non-domination, quality, capability, privacy)",
                "zh": "区分独立结果（不受支配、质量、能力、隐私）",
            },
            {
                "en": "Measure counterfactual decision quality and reversal",
                "zh": "测量反事实决策质量与逆转能力",
            },
            {
                "en": "Include accessibility and unequal power",
                "zh": "纳入可及性与权力不对称",
            },
            {
                "en": "Distinguish evidence from design inference",
                "zh": "区分经验证据与设计推论",
            },
        ],
        "panel_rationale": {
            "en": "Human–AI interaction, decision science and platform ethics cover design, measurement and power. Permanent reviewers add plural alternatives, adversarial construct critique, evidence audit and a context-isolated relational view of independence.",
            "zh": "人机交互、决策科学与平台伦理覆盖设计、测量与权力。常驻评审补充多元替代、对概念的对抗性批评、证据审计与隔离的关系性独立视角。",
        },
        "agreement": [
            {
                "title": {
                    "en": "The question needs a task and construct breakdown.",
                    "zh": "问题需要按任务与概念拆解。",
                },
                "description": {
                    "en": "All experts agree that 'personalised AI' and 'independent decision-making' are bundles whose effects cannot be estimated as one global yes/no.",
                    "zh": "所有专家一致认为，“个性化 AI”与“独立决策”都是组合概念，不能用一个总体“是/否”估计其影响。",
                },
                "expert_ids": ["human-ai-interaction", "decision-scientist", "platform-ethicist", "critic"],
            },
            {
                "title": {
                    "en": "Counterfactuals and user control are central.",
                    "zh": "反事实与用户控制是核心。",
                },
                "description": {
                    "en": "The panel agrees that comparison conditions, reversible controls and a way to generate an unaided reason are more informative than trust or satisfaction alone.",
                    "zh": "专家组一致认为，比起单独的信任或满意度，对照条件、可逆控制与生成独立理由的机会更具信息量。",
                },
                "expert_ids": ["human-ai-interaction", "decision-scientist", "explorer", "outsider"],
            },
        ],
        "disagreements": [
            {
                "title": {
                    "en": "Should control be built as user-level friction or structural governance?",
                    "zh": "控制应设计为用户级摩擦，还是结构性治理？",
                },
                "why_it_matters": {
                    "en": "User-level checkpoints are concrete but may exhaust or exclude some users; governance can constrain providers but can also become slow or paternalistic.",
                    "zh": "用户级检查点具体可行，却可能让部分用户疲劳或被排斥；治理可约束供应商，但也可能迟缓或家长主义。",
                },
                "positions": [
                    {
                        "label": {
                            "en": "Make reflection operationally required",
                            "zh": "把反思嵌入操作流程",
                        },
                        "expert_ids": ["decision-scientist", "explorer", "human-ai-interaction"],
                        "claim": {
                            "en": "Task allocation, reason-first choice, independent checkpoints and delay can make independent reasoning observable and protect it in the moment.",
                            "zh": "任务分工、理由在先、独立检查点与延迟可让独立推理可观察，并在当下保护它。",
                        },
                        "basis": {
                            "en": "Counterfactual design and autonomy as authored rejection.",
                            "zh": "反事实设计，以及把自主理解为主动拒绝。",
                        },
                    },
                    {
                        "label": {
                            "en": "Reduce burdens and constrain power",
                            "zh": "减轻负担并约束权力",
                        },
                        "expert_ids": ["platform-ethicist", "outsider"],
                        "claim": {
                            "en": "Not everyone can continuously contest an interface; audit providers, minimize exploitative profiles and provide accessible assistance and advocates.",
                            "zh": "并非人人都能持续质疑界面；应审计供应商、减少剥削性画像，并提供可及辅助与支持者。",
                        },
                        "basis": {
                            "en": "Relational autonomy, accessibility and power asymmetry.",
                            "zh": "关系性自主、可及性与权力不对称。",
                        },
                    },
                ],
                "could_resolve_by": {
                    "en": "Co-design multiple modes and test manipulation, exclusion and authored rejection as joint safety outcomes.",
                    "zh": "共创多种模式，并把操纵、排斥与主动拒绝作为联合安全结果测量。",
                },
            },
            {
                "title": {
                    "en": "Does personalisation mainly optimise fit or capture attention?",
                    "zh": "个性化主要在优化匹配，还是捕获注意力？",
                },
                "why_it_matters": {
                    "en": "The business model and product metric change whether the system is assessed as assistive or persuasive.",
                    "zh": "商业模式与产品指标会改变系统应被当作辅助工具还是说服工具来评估。",
                },
                "positions": [
                    {
                        "label": {
                            "en": "Fit is real and enabling",
                            "zh": "匹配真实且能赋能",
                        },
                        "expert_ids": ["human-ai-interaction", "outsider"],
                        "claim": {
                            "en": "Relevant assistance can lower load and expand access, especially when preferences are stable and users control personal data.",
                            "zh": "相关辅助可降低负荷并扩大可及性，尤其在偏好稳定且用户控制个人数据时。",
                        },
                        "basis": {
                            "en": "Interaction design and inclusive access.",
                            "zh": "交互设计与包容性可及。",
                        },
                    },
                    {
                        "label": {
                            "en": "Adaptive persuasion is structurally risky",
                            "zh": "自适应说服具有结构性风险",
                        },
                        "expert_ids": ["platform-ethicist", "critic"],
                        "claim": {
                            "en": "Hidden inference and soft costs of refusal can reduce real control even when the interface feels helpful.",
                            "zh": "即使界面显得有用，隐藏推断与拒绝的隐性成本仍可能削弱真实控制。",
                        },
                        "basis": {
                            "en": "Power asymmetry and construct-bundling critique.",
                            "zh": "权力不对称与复合概念批评。",
                        },
                    },
                ],
                "could_resolve_by": {
                    "en": "Audit model incentives and interface behaviour alongside user outcomes, with generic and plural baselines.",
                    "zh": "结合通用与多元基线，同时审计模型激励、界面行为与用户结果。",
                },
            },
        ],
        "minority_opinions": [
            {
                "title": {
                    "en": "Assistance may be most autonomy-enabling for people usually left out.",
                    "zh": "对常被忽略的人群，辅助可能最显著地增强自主。",
                },
                "expert_ids": ["outsider", "human-ai-interaction", "platform-ethicist"],
                "position": {
                    "en": "Universal friction assumes a rational, attentive user. Memory aids, simplified comparisons and trusted advocates can expand real decision capacity.",
                    "zh": "通用摩擦默认用户理性且注意力稳定。记忆辅助、简化比较与可信支持者能够扩大真实决策能力。",
                },
                "why_retained": {
                    "en": "It exposes how protective governance can itself exclude and changes the evaluation criteria to include access.",
                    "zh": "它揭示保护性治理本身也可能造成排斥，并使可及性进入评价标准。",
                },
            },
            {
                "title": {
                    "en": "Plural AI may protect independence better than any single personalised system.",
                    "zh": "多元 AI 可能比任何单一系统更能保护独立。",
                },
                "expert_ids": ["explorer", "critic"],
                "position": {
                    "en": "Multiple independently sourced or adversarial views can prevent anchoring without requiring the user to decide alone.",
                    "zh": "多个独立来源或对抗性观点可以防止锚定，又不必要求用户孤立决策。",
                },
                "why_retained": {
                    "en": "It offers an alternative architecture beyond 'personalised' versus 'generic' and was added in the supplemental design.",
                    "zh": "它提供了超越“个性化 vs. 通用”的替代架构，并在补充评估中被纳入。",
                },
            },
        ],
        "overlooked_alternatives": [
            {
                "title": {
                    "en": "Reason-first, recommendation-second mode",
                    "zh": "理由在先、推荐在后的模式",
                },
                "description": {
                    "en": "Users write their current goal and reasoning before seeing AI output, making influence and reversal observable.",
                    "zh": "用户在看到 AI 输出前先写目标与理由，使影响和逆转过程可观察。",
                },
                "proposed_by": ["decision-scientist", "explorer"],
            },
            {
                "title": {
                    "en": "Independent plural advisers with conflict disclosure",
                    "zh": "披露冲突的独立多元顾问",
                },
                "description": {
                    "en": "Use separately sourced models or human experts with visible incentives instead of ten personas from one correlated model.",
                    "zh": "使用独立来源的模型或公开激励的人类专家，而非同一相关模型模拟十种人格。",
                },
                "proposed_by": ["explorer", "critic"],
            },
            {
                "title": {
                    "en": "Assisted contestability and human advocates",
                    "zh": "辅助式可争议性与人工支持者",
                },
                "description": {
                    "en": "Offer supported review for people who lack time, literacy, attention or capacity for repeated interface challenges.",
                    "zh": "为缺少时间、读写、注意力或持续质疑能力的人提供支持式复核。",
                },
                "proposed_by": ["outsider", "platform-ethicist"],
            },
        ],
        "bias_analysis": [
            {
                "en": "Possible anchoring and confirmation bias: 'personalised AI' and 'independence' anchor the analysis inside familiar HCI and choice-architecture frames. The critic's construct-bundling challenge and the explorer's plural-AI design partially counter them.",
                "zh": "可能存在锚定与确认偏误：“个性化 AI”与“独立”把分析锚定在熟悉的 HCI 与选择架构框架中。质疑者的复合概念批评与探索者的多元 AI 设计构成部分反制。",
            },
            {
                "en": "Possible sycophancy: a 'depends on design' conclusion can satisfy both optimistic and sceptical readers. The report makes this risk explicit and separates conceptual synthesis from empirical effects.",
                "zh": "可能存在迎合：“取决于设计”的结论能同时让乐观与怀疑读者满意。报告明确揭示风险，并把概念综合与经验效应分开。",
            },
            {
                "en": "No groupthink or false consensus was observed; disagreement on user-level friction versus structural governance remains. Over-personalisation was not observed in blind review, while automation bias cannot be assessed before human use.",
                "zh": "未观察到群体思维或虚假共识；关于用户级摩擦与结构治理的分歧得到保留。盲评中未发现过度个性化；人类使用前的自动化偏误无法评估。",
            },
        ],
        "evidence_and_limitations": {
            "verified_facts": [
                {
                    "en": "The prompt asks whether increasingly personalised AI improves or restricts independent human decision-making.",
                    "zh": "题目询问越来越个性化的 AI 是改善还是限制人类独立决策。",
                },
                {
                    "en": "No external retrieval was performed in this run.",
                    "zh": "本次运行未执行外部检索。",
                },
            ],
            "unverified_claims": [
                {
                    "en": "Whether personalisation generally improves accuracy, increases dependence or narrows exploration.",
                    "zh": "个性化是否总体提高准确率、增加依赖或收窄探索。",
                },
                {
                    "en": "How disabled, older, low-literacy and attention-constrained users experience specific systems.",
                    "zh": "残障、年长、低读写与注意力受限用户如何体验特定系统。",
                },
                {
                    "en": "Whether current commercial products use hidden persuasive adaptation or emotional profiling.",
                    "zh": "当前商业产品是否使用隐藏说服适配或情绪画像。",
                },
            ],
            "inferences": [
                {
                    "en": "Contestability, reversibility and calibration are plausible design conditions for protecting authored judgment.",
                    "zh": "可争议性、可逆性与校准是保护自主判断的合理设计条件。",
                },
                {
                    "en": "Correlated assistants can create an illusion of independent viewpoints unless evidence and incentives differ.",
                    "zh": "若证据与激励不独立，相关助手会制造独立观点的错觉。",
                },
                {
                    "en": "Lower cognitive load can support access and also deepen reliance; the net effect requires task-level measurement.",
                    "zh": "降低认知负担既可支持可及，也可能加深依赖；净效应需在任务层面测量。",
                },
            ],
            "value_judgements": [
                {
                    "en": "Meaningful refusal and the ability to author one's reasons are central to autonomy.",
                    "zh": "有意义的拒绝与自主提出理由的能力是自主的核心。",
                },
                {
                    "en": "Accessibility and non-domination matter alongside accuracy and efficiency.",
                    "zh": "可及性与不受支配与准确率、效率同样重要。",
                },
            ],
            "limitations": [
                {
                    "en": "The demo is simulated and cannot establish empirical benefits or harms of any real AI product.",
                    "zh": "演示为模拟内容，无法证明任何真实 AI 产品的经验收益或伤害。",
                },
                {
                    "en": "No task, population, model version or comparison condition was specified, so only conditional conclusions are justified.",
                    "zh": "未指定任务、人群、模型版本或对照条件，因此只能给出有条件结论。",
                },
                {
                    "en": "The proposed study requires ethics review, power analysis and participatory co-design.",
                    "zh": "拟定研究需要伦理审查、统计功效分析与参与式共创。",
                },
            ],
        },
        "recommended_actions": [
            {
                "title": {
                    "en": "Choose one decision domain and define independence",
                    "zh": "选定一个决策领域并定义独立",
                },
                "description": {
                    "en": "Specify whether autonomy means privacy, non-manipulation, accurate choice, authored rejection or accessible capability for that domain.",
                    "zh": "明确该领域中的自主指隐私、不受操纵、准确选择、主动拒绝还是可及能力。",
                },
                "priority": "now",
                "tradeoff": {
                    "en": "Gains testability but gives up universal claims.",
                    "zh": "获得可检验性，但放弃普适结论。",
                },
            },
            {
                "title": {
                    "en": "Run a counterfactual four-condition comparison",
                    "zh": "执行四条件反事实比较",
                },
                "description": {
                    "en": "Compare generic AI, personalised AI, user-controlled filters and independent plural advisers on accuracy, exploration, calibration, regret and authored rejection.",
                    "zh": "比较通用 AI、个性化 AI、用户可控筛选器与独立多元顾问，测量准确率、探索、校准、后悔与主动拒绝。",
                },
                "priority": "now",
                "tradeoff": {
                    "en": "Requires careful design, washout and analysis, but can isolate causal effects.",
                    "zh": "需要严谨设计、洗脱与统计分析，但能分离因果效应。",
                },
            },
            {
                "title": {
                    "en": "Prototype reason-first and reversible controls",
                    "zh": "原型测试理由在先与可逆控制",
                },
                "description": {
                    "en": "Before a recommendation appears, ask for an initial reason; after it appears, expose alternatives, data used, refusal and reversal.",
                    "zh": "推荐出现前先收集初步理由；出现后展示替代、所用数据、拒绝与逆转选项。",
                },
                "priority": "next",
                "tradeoff": {
                    "en": "May add friction; test adaptive modes and assisted contestability to avoid exclusion.",
                    "zh": "可能增加摩擦；需测试自适应模式与辅助式可争议性，避免排斥。",
                },
            },
            {
                "title": {
                    "en": "Co-design with disabled and attention-constrained users",
                    "zh": "与残障及注意力受限用户共创",
                },
                "description": {
                    "en": "Test whether low-load, memory-support and advocate-assisted modes expand access without concealing commercial or persuasive influence.",
                    "zh": "检验低负荷、记忆支持与支持者辅助模式能否扩大可及，同时不隐藏商业或说服影响。",
                },
                "priority": "explore",
                "tradeoff": {
                    "en": "Adds recruitment and safeguarding complexity but corrects a major blind spot.",
                    "zh": "增加招募与保护复杂度，但能纠正重大盲点。",
                },
            },
        ],
        "what_could_change_conclusion": [
            {
                "en": "If personalised systems improve accuracy and calibration while increasing exploration and the ability to reject recommendations, the augmentation thesis strengthens.",
                "zh": "若个性化系统在提高准确率与校准的同时增加探索与拒绝能力，增强论会增强。",
            },
            {
                "en": "If hidden adaptation lowers exploration breadth and after-outcome regret consistently, the restriction thesis becomes more dominant for that domain.",
                "zh": "若隐藏适配持续降低探索广度并增加结果后的后悔，限制论在该领域会更有解释力。",
            },
            {
                "en": "If safeguards harm disabled or overloaded users without measurable gains in authorship, universal-friction designs should be rejected.",
                "zh": "若保护措施损害残障或过载用户，却未提高作者感，就不应采用通用摩擦设计。",
            },
            {
                "en": "If plural advisers are correlated with the primary system, they will not provide independent error correction.",
                "zh": "若多元顾问与主系统高度相关，就无法提供独立纠错。",
            },
        ],
        "unresolved_questions": [
            {
                "en": "Which decision domain and stakes anchor the evaluation?",
                "zh": "以哪个决策领域与风险水平为评估锚点？",
            },
            {
                "en": "Which personalisation mechanism is under examination: memory, inference, rank, persuasion or interface?",
                "zh": "检验哪种个性化机制：记忆、推断、排序、说服还是界面？",
            },
            {
                "en": "What counts as improved independence, and for whom?",
                "zh": "什么算独立改善，对谁而言？",
            },
            {
                "en": "How can independent error sources be verified when models share data or infrastructure?",
                "zh": "当模型共享数据或基础设施时，如何验证错误来源独立？",
            },
        ],
        "personalisation": personalisation,
        "decision_record": [
            {
                "en": "Split personalised AI and independent decision-making into mechanism and outcome constructs.",
                "zh": "把个性化 AI 与独立决策拆分为机制和结果两类概念。",
            },
            {
                "en": "Assembled interaction, decision-science and governance specialists plus four permanent reviewers; no stored personal profile entered independent analysis.",
                "zh": "组建交互、决策科学与治理专家及四位常驻评审；独立分析未使用已存个人档案。",
            },
            {
                "en": "Recorded eight anonymous cross-reviews; material challenges addressed plural design, perceived versus actual authorship and accessibility.",
                "zh": "记录 8 条匿名交叉评审；实质挑战集中在多元设计、主观与真实作者权、以及无障碍。",
            },
            {
                "en": "Chair requested one supplemental round for a construct matrix, counterfactual protocol and inclusive safeguards, then stopped before repetitive speculation.",
                "zh": "主席执行 1 轮补充评估以形成概念矩阵、反事实协议与包容性保障，随后在重复推测前停止。",
            },
            {
                "en": "Presented objective synthesis first, then a disclosed autonomy-protection lens; all five framings were retained.",
                "zh": "先呈现客观综合，再应用披露的自主保护取向；五种框架全部保留。",
            },
        ],
    }

    model_comparison = [
        {
            "id": "ai-demo-analyst-a",
            "label": {
                "en": "Demo Analyst A — autonomy protection",
                "zh": "Demo 分析样本 A — 自主保护",
            },
            "provider": "demo",
            "model": "simulated-a",
            "role_basis": {
                "en": "Preset simulated response; not a real model call.",
                "zh": "预设模拟回答，不是真实模型调用。",
            },
            "response_time_ms": 530,
            "raw_summary": {
                "en": "Frames personalisation as adaptive persuasion and argues for reason-first choices, independent checkpoints, measurable refusal and structural audits.",
                "zh": "把个性化视为自适应说服，主张理由在先、独立检查点、可测量拒绝与结构审计。",
            },
            "coverage": [
                {
                    "en": "Autonomy safeguards",
                    "zh": "自主保障",
                },
                {
                    "en": "Manipulation risk",
                    "zh": "操纵风险",
                },
            ],
            "main_claims": [
                {
                    "en": "Felt autonomy is not sufficient evidence of actual control.",
                    "zh": "主观自主感不足以证明实际控制。",
                }
            ],
            "evidence_note": {
                "en": "Design inference and normative reasoning; no user study.",
                "zh": "设计推论与规范推理；无用户实验。",
            },
            "omissions": [
                {
                    "en": "Accessibility benefits of reduced cognitive load.",
                    "zh": "降低认知负担带来的可及性收益。",
                }
            ],
            "is_demo": True,
        },
        {
            "id": "ai-demo-analyst-b",
            "label": {
                "en": "Demo Analyst B — augmentation",
                "zh": "Demo 分析样本 B — 增强辅助",
            },
            "provider": "demo",
            "model": "simulated-b",
            "role_basis": {
                "en": "Preset simulated response; not a real model call.",
                "zh": "预设模拟回答，不是真实模型调用。",
            },
            "response_time_ms": 460,
            "raw_summary": {
                "en": "Argues that personalisation often improves fit and access, especially when it reduces overload and the user maintains control over goals and data.",
                "zh": "认为个性化常能改善匹配与可及，尤其在降低过载且用户控制目标与数据时。",
            },
            "coverage": [
                {
                    "en": "Decision quality",
                    "zh": "决策质量",
                },
                {
                    "en": "Accessibility",
                    "zh": "可及性",
                },
            ],
            "main_claims": [
                {
                    "en": "Effects must be evaluated by task familiarity and stakes.",
                    "zh": "效应必须按任务熟悉度与风险水平评估。",
                }
            ],
            "evidence_note": {
                "en": "Task-boundary inference; requires controlled comparison.",
                "zh": "任务边界推论；需要对照实验。",
            },
            "omissions": [
                {
                    "en": "Hidden persuasion and correlated error.",
                    "zh": "隐藏说服与相关错误。",
                }
            ],
            "is_demo": True,
        },
        {
            "id": "ai-demo-analyst-c",
            "label": {
                "en": "Demo Analyst C — relational autonomy",
                "zh": "Demo 分析样本 C — 关系性自主",
            },
            "provider": "demo",
            "model": "simulated-c",
            "role_basis": {
                "en": "Preset simulated response; not a real model call.",
                "zh": "预设模拟回答，不是真实模型调用。",
            },
            "response_time_ms": 500,
            "raw_summary": {
                "en": "Reframes independence as a supported capacity rather than isolation and emphasises accessible contestability and co-design.",
                "zh": "把独立重构为被支持的能力而非孤立，并强调可及的可争议性与共创。",
            },
            "coverage": [
                {
                    "en": "Relational autonomy",
                    "zh": "关系性自主",
                },
                {
                    "en": "Inclusive design",
                    "zh": "包容性设计",
                },
            ],
            "main_claims": [
                {
                    "en": "Universal friction can exclude users who most need assistance.",
                    "zh": "通用摩擦可能排斥最需要辅助的用户。",
                }
            ],
            "evidence_note": {
                "en": "Normative and inclusive-design reasoning; needs co-design.",
                "zh": "规范性与包容性设计推理；需要共创。",
            },
            "omissions": [
                {
                    "en": "Systemic commercial incentives.",
                    "zh": "系统性商业激励。",
                }
            ],
            "is_demo": True,
        },
    ]

    return {
        "domain_experts": domain_experts,
        "reviewer_findings": reviewer_findings,
        "interpretation": {
            "summary": {
                "en": "The user asks an evaluative question about whether increasing personalisation helps or harms independent human choice, without naming a task, system or measure of independence.",
                "zh": "用户提出一个评价性问题：越来越个性化究竟帮助还是损害独立人类选择；但尚未指定任务、系统或衡量独立的标准。",
            },
            "task_type": "Evaluative technology and autonomy question",
            "domain": "AI, Human Agency & Digital Ethics",
            "complexity": "high",
            "goals": [
                {
                    "en": "Identify mechanisms through which personalisation enables or constrains judgment",
                    "zh": "识别个性化赋能或限制判断的机制",
                },
                {
                    "en": "Define a measurable concept of independence and safeguards",
                    "zh": "定义可测量的独立概念与保障",
                },
            ],
            "explicit_requirements": [
                {
                    "en": "Assess increasingly personalised AI",
                    "zh": "评估越来越个性化的 AI",
                },
                {
                    "en": "Address independent human decision-making",
                    "zh": "讨论人类的独立决策",
                },
            ],
            "hard_constraints": [],
            "soft_preferences": [],
            "hidden_assumptions": [
                {
                    "en": "Personalisation is one coherent intervention.",
                    "zh": "个性化是一种单一、连贯的干预。",
                },
                {
                    "en": "Independence means deciding without assistance.",
                    "zh": "独立意味着不借助帮助自行决定。",
                },
                {
                    "en": "More personalised necessarily means more adaptive or persuasive.",
                    "zh": "更个性化必然意味着更多适配或说服。",
                },
            ],
            "missing_information": [
                {
                    "en": "Decision domain, stakes and time horizon",
                    "zh": "决策领域、风险水平与时间范围",
                },
                {
                    "en": "Personalisation mechanism and model/provider",
                    "zh": "个性化机制与模型/供应商",
                },
                {
                    "en": "Definition and measure of independence",
                    "zh": "独立的定义与衡量方式",
                },
                {
                    "en": "User population, including accessibility needs",
                    "zh": "用户群体，包括无障碍需求",
                },
                {
                    "en": "Commercial incentives and control interface",
                    "zh": "商业激励与控制界面",
                },
            ],
            "evaluation_criteria": [
                {
                    "en": "Construct clarity",
                    "zh": "概念清晰度",
                },
                {
                    "en": "Decision accuracy and calibration",
                    "zh": "决策准确率与校准",
                },
                {
                    "en": "Exploration breadth",
                    "zh": "探索广度",
                },
                {
                    "en": "Authored rejection and reversibility",
                    "zh": "主动拒绝与可逆性",
                },
                {
                    "en": "Non-domination, accessibility and power",
                    "zh": "不受支配、可及性与权力",
                },
            ],
            "is_demo": False,
        },
        "cross_reviews": cross_reviews,
        "bias_audit": bias_audit,
        "adaptive_decisions": adaptive_decisions,
        "supplemental_rounds": supplemental_rounds,
        "personalisation": personalisation,
        "report": report,
        "model_comparison": model_comparison,
    }

