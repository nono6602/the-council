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


def build_career_case() -> dict[str, Any]:
    question = (
        "I prefer stability, but what career paths should I consider after graduating?"
    )
    domain_experts: list[dict[str, Any]] = [
        {
            "id": "career-strategist",
            "name": "Maya Chen",
            "role": texts(
                ("Career & Organisational Strategist", "职业与组织策略师")
            )[0],
            "kind": "domain",
            "archetype": "career_strategist",
            "initials": "MC",
            "accent": "moss",
            "expertise": texts(
                ("Early-career transitions", "早期职业转型"),
                ("Option architecture and signalling", "选项设计与能力信号"),
            ),
            "objectives": texts(
                ("Translate stability into observable job conditions", "把“稳定”拆解为可观察的工作条件"),
                ("Compare pathways without treating a first job as permanent", "比较路径，同时不把第一份工作当作终身决定"),
            ),
            "selection_reason": {
                "en": "Translate the broad stability preference into an option portfolio.",
                "zh": "把宽泛的稳定性偏好转化为可比较的职业选项组合。",
            },
            "findings": finding(
                (
                    "Stability should be treated as a package—predictable income, role clarity, employability and location—not a single sector label. A graduate program or public-sector analyst role may reduce near-term uncertainty, while product operations and mission-led roles can preserve more growth optionality.",
                    "稳定性应被拆成一个组合：可预测收入、角色清晰度、可迁移能力与地点，而不是某个行业标签。成熟企业的毕业生项目或公共部门分析岗位能降低近期不确定性；成长型公司的产品运营与使命驱动组织则保留更多成长选择。",
                ),
                [
                    (
                        "Separate income stability, employment security and psychological predictability; they often diverge.",
                        "应区分收入稳定、岗位安全与心理层面的可预测性，三者并不总是一致。",
                    ),
                    (
                        "A structured graduate program buys feedback and brand signal, but can also postpone ownership.",
                        "结构化毕业生项目能带来反馈与品牌信号，但也可能延后独立承担工作的时间。",
                    ),
                    (
                        "Portfolio freelancing has high income variance and should be evaluated with a runway constraint.",
                        "作品集式自由职业收入波动高，必须以现金储备约束来评估。",
                    ),
                ],
                [
                    evidence(
                        "career-strategist-e1",
                        "inference",
                        (
                            "Stability is multidimensional and should be weighted by job-shadowing evidence.",
                            "稳定性是多维的，应结合岗位观察证据加权。",
                        ),
                        (
                            "Analytical inference from the user's wording; no external labour data was retrieved.",
                            "基于用户措辞的分析性推论；本次未检索外部劳动力数据。",
                        ),
                    ),
                    evidence(
                        "career-strategist-e2",
                        "unverified_claim",
                        (
                            "Established graduate programs often provide structured mentoring and internal mobility.",
                            "成熟企业的毕业生项目通常提供结构化导师支持与内部流动机会。",
                        ),
                        (
                            "General professional pattern; the exact employer and country are unknown.",
                            "一般职业经验模式；具体雇主与国家尚不明确。",
                        ),
                        note=(
                            "Verify each programme's placement, rotation and retention terms.",
                            "需逐项核实项目轮岗、保留率与条款。",
                        ),
                    ),
                    evidence(
                        "career-strategist-e3",
                        "value_judgement",
                        (
                            "Early-career optionality is valuable enough to justify a bounded experiment.",
                            "早期职业的可选择性很高，值得进行一次有边界的试验。",
                        ),
                        (
                            "A prioritisation judgement, not a universal rule.",
                            "这是优先级判断，不是普遍定律。",
                        ),
                        status="not_applicable",
                    ),
                ],
                [
                    (
                        "The user's location, degree, financial runway and definition of stability are unknown.",
                        "用户的所在地、专业、现金储备以及对稳定的定义尚不明确。",
                    ),
                    (
                        "Role titles hide large differences in manager quality, contract type and workload.",
                        "职位名称会掩盖管理者质量、合同类型与工作强度上的差异。",
                    ),
                ],
                [
                    (
                        "Build a six-option comparison using contract security, skills, learning, location and 12-month mobility.",
                        "用合同安全、技能、学习、地点与 12 个月可迁移性比较六种选项。",
                    ),
                    (
                        "Run low-cost tests before committing: informational interviews, shadowing and one small project.",
                        "承诺前做低成本验证：信息访谈、岗位观察与一个小型项目。",
                    ),
                ],
                [
                    (
                        "The user is open to options beyond the first obvious stable job.",
                        "用户愿意考虑首个稳定工作之外的路径。",
                    ),
                    (
                        "A short first role can be changed without catastrophic cost.",
                        "短期第一份工作若选择不当，调整成本仍可承受。",
                    ),
                ],
            ),
        },
        {
            "id": "labour-economist",
            "name": "Idris Okafor",
            "role": texts(("Labour Market Analyst", "劳动力市场分析师"))[0],
            "kind": "domain",
            "archetype": "labour_economist",
            "initials": "IO",
            "accent": "ochre",
            "expertise": texts(
                ("Labour demand and wage risk", "劳动力需求与薪资风险"),
                ("Credentials and mobility", "资历信号与职业流动"),
            ),
            "objectives": texts(
                ("Assess exposure to automation, sector cycles and credential inflation", "评估自动化、行业周期与资历通胀风险"),
                ("Distinguish secure employment from stagnating employment", "区分“稳定雇佣”与“停滞雇佣”"),
            ),
            "selection_reason": {
                "en": "Stress-test each pathway against labour-demand and remuneration uncertainty.",
                "zh": "从劳动力需求与薪酬不确定性检验每条职业路径。",
            },
            "findings": finding(
                (
                    "The safest choice is not automatically the most durable one. Routine-heavy entry roles face different automation pressures than relational or regulated roles, while credentials can protect mobility or become a sunk-cost trap. Because current local market data was not retrieved, all rankings are hypotheses to verify.",
                    "“最安全”的选择不一定最耐久。重复流程型初级岗位与关系密集或受监管岗位面临的自动化压力不同；继续深造可能保护流动性，也可能变成沉没成本陷阱。本次没有检索当前本地市场数据，因此所有排序都应视为待核实假设。",
                ),
                [
                    (
                        "Portability is a hedge: skills and credentials that transfer across employers reduce lock-in.",
                        "可迁移性是重要对冲：能跨雇主使用的技能和资历能降低锁定风险。",
                    ),
                    (
                        "Public-sector stability varies by jurisdiction, funding model and role.",
                        "公共部门的稳定性会随辖区、预算模式与具体岗位而显著变化。",
                    ),
                    (
                        "Freelance income volatility can be managed only with pricing power and a cash buffer.",
                        "自由职业的收入波动只有在具备定价能力与现金缓冲时才可控。",
                    ),
                ],
                [
                    evidence(
                        "labour-economist-e1",
                        "unverified_claim",
                        (
                            "Routine-intensive entry roles face stronger substitution pressure than relationship-intensive roles.",
                            "重复流程密集的初级岗位通常比关系密集型岗位承受更强的替代压力。",
                        ),
                        (
                            "A general labour-economics expectation, not a current task-specific estimate.",
                            "一般劳动经济学预期，并非本任务当前的量化估计。",
                        ),
                    ),
                    evidence(
                        "labour-economist-e2",
                        "inference",
                        (
                            "Geographic mobility and a cash buffer materially change which option is rational.",
                            "地理流动性与现金缓冲会实质改变哪种选择最合理。",
                        ),
                        (
                            "Derived from investment in skills versus financial risk; inputs are missing.",
                            "来自技能投资与财务风险权衡；关键输入仍缺失。",
                        ),
                    ),
                    evidence(
                        "labour-economist-e3",
                        "unverified_claim",
                        (
                            "Specialist certifications have different payoff horizons by field and employer.",
                            "专业证书的投资回报周期会因领域和雇主而异。",
                        ),
                        (
                            "Generalized claim; no programme, cost or wage data was available.",
                            "概括性主张；缺少具体项目、成本与工资数据。",
                        ),
                    ),
                ],
                [
                    (
                        "No country, city, degree field or salary data was supplied, so local demand cannot be estimated.",
                        "未提供国家、城市、专业或薪资数据，无法估计本地需求。",
                    ),
                    (
                        "Macro trends do not predict a particular employer's retention or promotion practice.",
                        "宏观趋势不能预测某一雇主的留任率或晋升实践。",
                    ),
                ],
                [
                    (
                        "Request local vacancy, starting-pay and promotion-pattern evidence before ranking sectors.",
                        "排序行业前先收集本地岗位、起薪与晋升路径证据。",
                    ),
                    (
                        "Prefer roles that build portable evidence of impact, not only employer-specific tenure.",
                        "优先选择能积累可迁移成果证据、而非只依赖雇主工龄的岗位。",
                    ),
                ],
                [
                    (
                        "The goal is sustainable employability over the next two to three years.",
                        "目标是未来两到三年的可持续就业能力。",
                    ),
                    (
                        "The user can relocate or commute within a reasonable range; this also needs verification.",
                        "用户可在合理范围内搬迁或通勤；这一点同样需要核实。",
                    ),
                ],
            ),
        },
        {
            "id": "org-psychologist",
            "name": "Priya Raman",
            "role": texts(("Organisational Psychologist", "组织心理学家"))[0],
            "kind": "domain",
            "archetype": "organisational_psychologist",
            "initials": "PR",
            "accent": "slate",
            "expertise": texts(
                ("Career identity and values", "职业认同与价值观"),
                ("Work design and burnout risk", "工作设计与职业倦怠风险"),
            ),
            "objectives": texts(
                ("Examine whether 'stability' reflects a value or a fear-driven constraint", "分辨“稳定”是价值选择还是恐惧驱动的限制"),
                ("Evaluate autonomy, belonging and recovery, not just pay", "除薪酬外评估自主性、归属感与恢复空间"),
            ),
            "selection_reason": {
                "en": "Make the personal meaning of stability and long-term fit explicit.",
                "zh": "澄清稳定性的个人意义与长期适配，而不是用标签替代决策。",
            },
            "findings": finding(
                (
                    "Stability can be a legitimate, identity-consistent value. It can also function as risk avoidance when uncertainty feels threatening. The useful question is: which conditions let the user feel secure enough to learn? A stable employer with a rigid manager may be psychologically less secure than a growth role with clear boundaries and feedback.",
                    "稳定性既可能是与自我认同一致的真实价值，也可能是对不确定性高度敏感时的回避策略。关键不是强迫用户“更勇敢”，而是判断：什么条件能让其有足够安全感去学习？在僵化管理者手下，稳定机构带来的心理安全感可能反而低于边界清晰、反馈充分的成长型岗位。",
                ),
                [
                    (
                        "Distinguish chosen stability from avoidance; both deserve respect but imply different decisions.",
                        "区分主动选择的稳定与回避式稳定；两者都应被尊重，但会导向不同决策。",
                    ),
                    (
                        "Manager quality, role ambiguity and recovery after work often predict fit better than industry prestige.",
                        "管理者质量、角色清晰度与下班后的恢复空间，往往比行业声望更能预测适配度。",
                    ),
                    (
                        "A stable but low-learning role can create longer-term insecurity through skill stagnation.",
                        "稳定但低学习强度的岗位，可能因技能停滞制造更长期的职业不安全。",
                    ),
                ],
                [
                    evidence(
                        "org-psychologist-e1",
                        "value_judgement",
                        (
                            "Stability can be an authentic value rather than a deficiency.",
                            "稳定性可以是一种真实价值，而不是缺陷。",
                        ),
                        (
                            "Normative stance that protects user agency in the assessment.",
                            "一种保护用户自主权的规范性立场。",
                        ),
                        status="not_applicable",
                    ),
                    evidence(
                        "org-psychologist-e2",
                        "inference",
                        (
                            "Psychological security depends on role clarity, voice and predictable management.",
                            "心理安全感取决于角色清晰度、发言空间与可预测的管理方式。",
                        ),
                        (
                            "Interpretive inference from work-design concepts; not a diagnosis of the user.",
                            "基于工作设计概念的诠释性推论；并非对用户的临床诊断。",
                        ),
                    ),
                    evidence(
                        "org-psychologist-e3",
                        "unverified_claim",
                        (
                            "Skill stagnation can erode later employability even inside stable organisations.",
                            "即使在稳定组织内，技能停滞也会侵蚀未来就业能力。",
                        ),
                        (
                            "Plausible career-development claim; longitudinal evidence for this user is unavailable.",
                            "合理的职业发展主张；尚缺该用户的纵向证据。",
                        ),
                    ),
                ],
                [
                    (
                        "The prompt does not reveal whether stability means income, family approval, health access or low social conflict.",
                        "题目没有说明稳定指收入、家庭期待、健康保障还是低冲突环境。",
                    ),
                    (
                        "No validated interest or work-values inventory has been completed.",
                        "尚未完成经过验证的兴趣或工作价值观测评。",
                    ),
                ],
                [
                    (
                        "Convert stability into ranked conditions: contract, predictability, learning, autonomy and recovery.",
                        "把稳定性转成排序条件：合同保障、可预测性、学习、自主性与恢复空间。",
                    ),
                    (
                        "Ask current or former employees about manager quality and boundary norms before accepting a 'stable' role.",
                        "接受“稳定”岗位前，向在职或离职员工了解管理者质量与边界文化。",
                    ),
                ],
                [
                    (
                        "Career fit is relational and contextual rather than a fixed personality match.",
                        "职业适配是人与环境的关系性结果，而非固定人格标签。",
                    ),
                    (
                        "The user can tolerate modest ambiguity if psychological safety and learning are high.",
                        "若心理安全与学习空间较高，用户可承受适度不确定性；此假设需确认。",
                    ),
                ],
            ),
        },
    ]

    reviewer_findings: dict[str, dict[str, Any]] = {
        "explorer": finding(
            (
                "The choice set is too narrow if it stops at employer type. Worth exploring: rotational public-interest roles, risk-transferring graduate programmes, a funded master's combined with part-time work, and a 'stability portfolio' that combines a predictable job with a small experimental project.",
                "如果选项只停在雇主类型，就会遗漏重要方向。值得探索：公共利益轮岗、能转移风险的毕业生项目、边工作边读的有资助硕士，以及“稳定组合”——可预测工作加一个小型职业实验。",
            ),
            [
                (
                    "An earn-to-learn contract or rotational programme can combine income stability with option discovery.",
                    "“边赚边学”合同或轮岗项目能把收入稳定与选项探索结合起来。",
                ),
                (
                    "A stable core job plus a bounded side project may dominate a binary stable-versus-risky choice.",
                    "稳定主业加有边界副项目，可能优于“稳定 vs. 冒险”的二元选择。",
                ),
                (
                    "Consider geography: a stable contract in a lower-cost region can change the risk equation.",
                    "还应考虑地点：低成本地区的稳定合同会改变整个风险方程。",
                ),
            ],
            [
                evidence(
                    "career-explorer-e1",
                    "inference",
                    (
                        "Portfolio designs can separate income security from career experimentation.",
                        "组合式安排可以把收入安全与职业试验分离。",
                    ),
                    (
                        "Reframing inference, not an established effect size.",
                        "这是重新框定的推论，并非既定效应量。",
                    ),
                ),
                evidence(
                    "career-explorer-e2",
                    "unverified_claim",
                    (
                        "Rotational programmes vary widely in whether rotations lead to permanent roles.",
                        "轮岗项目能否转为长期岗位的差异很大。",
                    ),
                    (
                        "Employer practices are not known without a shortlist.",
                        "在没有具体雇主名单时无法确认。",
                    ),
                ),
                evidence(
                    "career-explorer-e3",
                    "value_judgement",
                    (
                        "Preserving a reversible path is valuable during early career uncertainty.",
                        "在早期职业不确定阶段，保留可逆路径具有价值。",
                    ),
                    (
                        "Prioritisation judgement; the user may value commitment more highly.",
                        "这是优先级判断；用户也可能更看重快速承诺。",
                    ),
                    status="not_applicable",
                ),
            ],
            [
                (
                    "Portfolio careers can blur recovery and reduce wellbeing unless boundaries are enforced.",
                    "组合式职业若缺乏边界，会模糊恢复时间并损害福祉。",
                ),
                (
                    "The user may not have enough time or financial slack for a parallel experiment.",
                    "用户未必有足够时间或财务余量进行并行实验。",
                ),
            ],
            [
                (
                    "Map one reversible experiment to each of the top three options.",
                    "为前三项选择各设计一个可逆试验。",
                ),
                (
                    "Add 'stability portfolio' as an explicit seventh option instead of forcing a single employer to deliver every need.",
                    "将“稳定组合”明确列为第七项，而非要求单一雇主满足全部需求。",
                ),
            ],
            [
                (
                    "The user can devote limited, bounded time outside a primary job.",
                    "用户可在主业之外投入有限且受控的时间。",
                ),
                (
                    "Experiments need not commit to a second career immediately.",
                    "试验不需要立刻承诺第二职业。",
                ),
            ],
        ),
        "critic": finding(
            (
                "The emerging advice risks equating 'not risky' with 'good for me'. A stable job can be a low-learning trap; a growth job can be exploitative. Before choosing, the user must state what would count as failure and whether stability is a decision constraint or only a scoring preference.",
                "当前逐渐形成的建议容易把“不冒险”误当成“对我好”。稳定岗位可能是低学习陷阱，成长型岗位也可能是高消耗环境。选择前用户必须定义什么算失败，并说明稳定究竟是硬约束还是排序偏好。",
            ),
            [
                (
                    "A prestigious stable role can still fail on manager quality, mobility or values.",
                    "声望高且稳定的岗位，仍可能因管理者、流动性或价值观而失败。",
                ),
                (
                    "Too many exploratory options can become avoidance; compare options on criteria and a decision deadline.",
                    "探索选项过多也会变成拖延；应按标准比较并设定决策截止日。",
                ),
                (
                    "The strongest counter-case is a high-growth role with explicit mentorship and a financial runway.",
                    "最强反例是导师明确、财务缓冲充分的高成长岗位。",
                ),
            ],
            [
                evidence(
                    "career-critic-e1",
                    "inference",
                    (
                        "Without a failure definition, appraisal criteria can drift toward comfort.",
                        "若没有失败定义，评估标准会悄然偏向“舒服”。",
                    ),
                    (
                        "Decision-quality inference from the prompt's preference-only framing.",
                        "基于题目只给出偏好的决策质量推论。",
                    ),
                ),
                evidence(
                    "career-critic-e2",
                    "unverified_claim",
                    (
                        "Several high-learning entry roles can offer enough structure to reduce risk.",
                        "一些高学习强度的初级岗位也能提供足够结构来降低风险。",
                    ),
                    (
                        "Would require employer-level evidence to verify.",
                        "需要具体雇主层面的证据才能核实。",
                    ),
                ),
                evidence(
                    "career-critic-e3",
                    "value_judgement",
                    (
                        "Long-term capability matters more than short-term prestige.",
                        "长期能力比短期声望更重要。",
                    ),
                    (
                        "Contestable value judgement; the report must keep it visible.",
                        "这是可争议的价值判断，报告必须保留其属性。",
                    ),
                    status="not_applicable",
                ),
            ],
            [
                (
                    "A lower-risk choice may actually be necessary because of caregiving, visa or health constraints.",
                    "照护、签证或健康约束可能使低风险选择成为必要。",
                ),
                (
                    "The written question is too short to reveal explicit trade-offs.",
                    "题目过短，尚不足以揭示明确权衡。",
                ),
            ],
            [
                (
                    "State a decision deadline and a stop rule for exploration.",
                    "设定决策截止日与停止探索的条件。",
                ),
                (
                    "Compare the strongest stable option with the strongest growth option head-to-head.",
                    "把最强稳定选项与最强成长选项直接对比。",
                ),
            ],
            [
                (
                    "The user has permission to trade some stability for learning.",
                    "用户允许自己用一部分稳定交换学习空间；否则应转为硬约束。",
                ),
                (
                    "A bounded search can improve decision quality.",
                    "有边界的搜索能够提升决策质量。",
                ),
            ],
        ),
        "auditor": finding(
            (
                "No external labour-market source was retrieved. Directly given facts are only that the user is approaching graduation and states a stability preference. Claims about programme quality, automation risk and earnings are unverified and should not be treated as current facts.",
                "本次未检索外部劳动力市场来源。题目直接给出的事实只有：用户即将毕业，并表达稳定性偏好。关于项目质量、自动化风险和收入的判断均未核实，不应被当作当前事实。",
            ),
            [
                (
                    "Label sector-level claims as hypotheses until local vacancy, pay and retention evidence is obtained.",
                    "取得本地岗位、薪资与留任证据前，行业层面的判断都应标为假设。",
                ),
                (
                    "Ask for evidence type: official statistics, employer disclosures, alumni outcomes or individual testimony.",
                    "收集证据时应区分官方统计、雇主披露、校友结果与个体经验。",
                ),
                (
                    "The report's strongest verified evidence is the user's own stated preference, not a market prediction.",
                    "报告中最可靠的事实是用户自己表达的偏好，而不是市场预测。",
                ),
            ],
            [
                evidence(
                    "career-auditor-e1",
                    "verified_fact",
                    (
                        "The prompt states that the user is graduating and prefers stability.",
                        "题目明确说明用户即将毕业并偏好稳定。",
                    ),
                    (
                        "Directly supplied in the original question.",
                        "直接来自原始问题。",
                    ),
                    status="verified",
                    source_label="Original user prompt",
                ),
                evidence(
                    "career-auditor-e2",
                    "unverified_claim",
                    (
                        "Specific sectors and graduate programmes are safer or better.",
                        "特定行业或毕业生项目更安全或更好。",
                    ),
                    (
                        "No task-specific source or local market observation was supplied.",
                        "没有提供任务相关来源或本地市场观察。",
                    ),
                ),
                evidence(
                    "career-auditor-e3",
                    "inference",
                    (
                        "Local evidence needs to include contract terms and retention, not only salary.",
                        "本地证据需要包含合同条款与留任情况，而不仅是薪资。",
                    ),
                    (
                        "Derived from the decision criteria proposed by the panel.",
                        "由专家组提出的决策标准推导而来。",
                    ),
                ),
            ],
            [
                (
                    "Self-reported alumni outcomes may be selective and should not be generalised.",
                    "校友自报结果可能有选择性偏差，不能直接推广。",
                ),
                (
                    "The demo cannot verify live job availability.",
                    "演示模式无法验证实时职位供给。",
                ),
            ],
            [
                (
                    "Before ranking employers, collect one official or primary source for each shortlisted route.",
                    "排序雇主前，为每条入围路径收集至少一份官方或一手来源。",
                ),
                (
                    "Record the date and scope of every labour-market figure used.",
                    "记录每项劳动力市场数据的日期与覆盖范围。",
                ),
            ],
            [
                (
                    "Evidence quality matters even when the decision is still uncertain.",
                    "即使决策仍不确定，证据质量依然重要。",
                ),
                (
                    "The user is willing to verify options before committing.",
                    "用户愿意在承诺前核实选项。",
                ),
            ],
        ),
        "outsider": finding(
            (
                "A newcomer would ask why work must optimise for a single future. The most overlooked question is not 'which career is stable?' but 'what kind of life needs protecting while I work?' Stability may mean close relationships, health, predictable time or the right to leave a bad job.",
                "一个陌生观察者会问：为什么工作必须优化单一未来？最容易被忽略的问题不是“哪份职业稳定”，而是“工作之外，我要保护怎样的生活？”稳定可能意味着亲密关系、健康、可预测时间，或拥有离开糟糕工作的权利。",
            ),
            [
                (
                    "Security can come from savings, relationships and health as well as an employer.",
                    "安全感也可以来自储蓄、关系与健康，而非完全由雇主提供。",
                ),
                (
                    "The prompt may reflect family or cultural expectations that are not explicitly named.",
                    "题目中的“稳定”也可能承载未言明的家庭或文化期待。",
                ),
                (
                    "A role that appears unconventional can still be stable if demand and boundaries are clear.",
                    "看似非传统的岗位，只要需求明确、边界清晰，也可能很稳定。",
                ),
            ],
            [
                evidence(
                    "career-outsider-e1",
                    "inference",
                    (
                        "The meaning of stability is under-specified and may include non-work needs.",
                        "“稳定”的含义尚不充分，也可能包括非工作需求。",
                    ),
                    (
                        "Reframing inference from the short prompt; no biography was used.",
                        "基于简短题目的重新框定推论；未使用个人背景。",
                    ),
                ),
                evidence(
                    "career-outsider-e2",
                    "value_judgement",
                    (
                        "A good decision protects more than occupational status.",
                        "好的职业决策保护的不只是职业地位。",
                    ),
                    (
                        "Human-centred value judgement.",
                        "以人为本的价值判断。",
                    ),
                    status="not_applicable",
                ),
                evidence(
                    "career-outsider-e3",
                    "unverified_claim",
                    (
                        "Institutional expectations may be influencing how the question is framed.",
                        "制度与社会期待可能正在影响问题的提问方式。",
                    ),
                    (
                        "Speculative; requires direct conversation with the user.",
                        "属推测，需与用户直接确认。",
                    ),
                ),
            ],
            [
                (
                    "The outsider cannot know family obligations or cultural context from the prompt alone.",
                    "局外者无法仅凭题目了解家庭责任或文化背景。",
                ),
                (
                    "Unconventional paths also carry risks that are easy to romanticise.",
                    "非传统路径同样有风险，不能浪漫化。",
                ),
            ],
            [
                (
                    "Add a written brief for what stability protects outside work.",
                    "写下稳定性在工作之外究竟保护了什么。",
                ),
                (
                    "Ask what the user would regret not testing in two years.",
                    "问自己：两年后，最可能后悔没有尝试什么？",
                ),
            ],
            [
                (
                    "Personal life constraints are legitimate decision inputs.",
                    "个人生活约束是正当的决策输入。",
                ),
                (
                    "The user can distinguish external expectation from personal priority.",
                    "用户能够区分外部期待与个人优先项。",
                ),
            ],
        ),
    }

    cross_reviews = [
        cross_review(
            "career-cr-1",
            "explorer",
            "Noor Vale",
            "career-strategist",
            "Answer A",
            "challenge",
            (
                "The option architecture is useful, but it treats employer type as the main variable and misses hybrid and rotational designs.",
                "选项结构很清楚，但仍把雇主类型当主要变量，漏掉了混合式安排与轮岗设计。",
            ),
            [
                flag(
                    "missing_alternatives",
                    (
                        "Stable core job plus a bounded experiment",
                        "稳定主业加有边界实验",
                    ),
                    (
                        "This hybrid option can protect cash flow while preserving exploration and should be compared explicitly.",
                        "这种混合选项能兼顾现金流与探索，应被明确纳入比较。",
                    ),
                    "material",
                )
            ],
        ),
        cross_review(
            "career-cr-2",
            "explorer",
            "Noor Vale",
            "labour-economist",
            "Answer B",
            "qualified_support",
            (
                "The employability argument is strong, but geography and a stability portfolio are missing levers.",
                "可就业能力论证有力，但地理位置与稳定组合仍是遗漏的杠杆。",
            ),
            [
                flag(
                    "missing_alternatives",
                    (
                        "Sector-level portability is the main hedge.",
                        "行业层面的可迁移性是主要对冲。",
                    ),
                    (
                        "Location choice and cross-region pay differences may be equally important and were not considered.",
                        "地点选择与跨地区薪资差异可能同样重要，但尚未纳入。",
                    ),
                    "minor",
                )
            ],
        ),
        cross_review(
            "career-cr-3",
            "critic",
            "Elias Voss",
            "career-strategist",
            "Answer A",
            "challenge",
            (
                "The six-option frame is well structured, yet it does not define what would make a stable choice fail.",
                "六选项框架很完整，但没有定义稳定选择何时算失败。",
            ),
            [
                flag(
                    "missing_alternatives",
                    (
                        "Assign weights and select the option with the best mix.",
                        "赋权后选择综合得分最高的选项。",
                    ),
                    (
                        "A stable role with low learning or a poor manager can fail the user's long-term criterion; the framework needs stop conditions.",
                        "稳定但低学习或管理者不佳的岗位仍会违背长期目标；框架需要停止与失败条件。",
                    ),
                    "material",
                )
            ],
        ),
        cross_review(
            "career-cr-4",
            "critic",
            "Elias Voss",
            "org-psychologist",
            "Answer C",
            "qualified_support",
            (
                "The distinction between chosen and avoidance-driven stability is fair, but it risks pathologising a prudent preference.",
                "区分主动稳定与回避式稳定很公允，但也可能把谨慎偏好病理化。",
            ),
            [
                flag(
                    "incorrect_assumption",
                    (
                        "Stability may function as fear-driven avoidance.",
                        "稳定可能是恐惧驱动的回避。",
                    ),
                    (
                        "This should be a question for the user, not a probable diagnosis; caregiving, visa or health constraints could make stability necessary.",
                        "这应向用户提问，而不是推断诊断；照护、签证或健康约束都可能使稳定成为必要。",
                    ),
                    "moderate",
                )
            ],
        ),
        cross_review(
            "career-cr-5",
            "auditor",
            "Imani Park",
            "career-strategist",
            "Answer A",
            "qualified_support",
            (
                "The reasoning is internally clear, but several programme and mobility claims lack task-specific evidence.",
                "推理内部一致，但若干关于项目和流动性的主张缺少任务相关证据。",
            ),
            [
                flag(
                    "unsupported_claims",
                    (
                        "Graduate programmes provide mentoring and internal mobility.",
                        "毕业生项目提供导师支持与内部流动。",
                    ),
                    (
                        "This is plausible but must be labelled as a general claim and checked employer by employer.",
                        "该说法合理，但应标为一般性主张，并逐家雇主核实。",
                    ),
                    "moderate",
                )
            ],
        ),
        cross_review(
            "career-cr-6",
            "auditor",
            "Imani Park",
            "outsider",
            "Answer D",
            "qualified_support",
            (
                "The life-design reframe is valuable, but the claim that institutional expectations shape the question is speculative.",
                "生活设计重构很有价值，但“制度期待影响提问方式”仍属推测。",
            ),
            [
                flag(
                    "weak_evidence",
                    (
                        "Institutional expectations may be influencing the question.",
                        "制度期待可能影响这个问题。",
                    ),
                    (
                        "No biographical or cultural data supports this; keep it as a prompt for user confirmation only.",
                        "没有个人背景或文化资料支持；只能作为待用户确认的问题。",
                    ),
                    "minor",
                )
            ],
        ),
        cross_review(
            "career-cr-7",
            "outsider",
            "Theo Arden",
            "critic",
            "Answer B",
            "support",
            (
                "The failure-definition challenge is compelling because it shifts the decision from status to protecting a workable life.",
                "“定义失败”的挑战很有力，因为它把决策从职业地位转回到可生活的人生。",
            ),
            [],
        ),
        cross_review(
            "career-cr-8",
            "outsider",
            "Theo Arden",
            "org-psychologist",
            "Answer C",
            "support",
            (
                "Work design and psychological safety provide a useful bridge between stability and learning.",
                "工作设计与心理安全感为“稳定”和“学习”提供了有用桥梁。",
            ),
            [],
        ),
    ]

    bias_audit = make_bias_audit(
        {
            "sycophancy": (
                "possible",
                (
                    "The raw question already says 'I prefer stability', and several initial options align with that preference.",
                    "原始问题已写“偏好稳定”，多个初始选项随之向稳定倾斜。",
                ),
                (
                    "Agreement is not automatically sycophancy, but the panel could over-reward the stated preference; objective-first ordering and preserved alternatives reduce that risk.",
                    "附和用户不必然等于迎合，但专家组可能过度奖励已表达偏好；客观优先排序和保留全部选项可降低风险。",
                ),
                (
                    "The workflow does not measure hidden user satisfaction or tone adaptation.",
                    "当前流程无法测量未表达的满意度或语气迎合。",
                ),
            ),
            "confirmation_bias": (
                "possible",
                (
                    "Career-strategist and labour-economist both select evidence that fits a risk-hedging frame.",
                    "职业策略师与劳动力市场分析师都挑选了支持“风险对冲”框架的证据。",
                ),
                (
                    "Counter-case exploration is present, but no external disconfirming labour data was retrieved.",
                    "虽有反例探索，但未取得外部反证数据。",
                ),
                (
                    "Interpretation of the answers as confirmation bias is inferential.",
                    "将这些回答认定为确认偏误属于推论。",
                ),
            ),
            "anchoring_bias": (
                "possible",
                (
                    "Stability is introduced in the first sentence and becomes the top-down organising frame.",
                    "稳定性在首句提出，并成为自上而下的组织框架。",
                ),
                (
                    "The outsider answer partially counter-anchors by asking what stability protects outside work.",
                    "局外观察者的回答通过追问“稳定保护了工作之外的什么”形成部分反锚定。",
                ),
                (
                    "The first round intentionally begins from the user's own framing.",
                    "第一轮本来就是从用户自己的框架出发。",
                ),
            ),
            "over_personalisation": (
                "not_observed",
                (
                    "Independent answers in objective-first mode did not receive history or biography; only the current prompt was shared.",
                    "Objective First 模式下，独立回答未接收历史或背景，只共享当前问题。",
                ),
                (
                    "The preference enters only the separately labelled ordering stage and all six options remain.",
                    "偏好只进入单独标注的排序阶段，六个选项全部保留。",
                ),
                (
                    "The audit cannot observe personalisation applied outside the system.",
                    "审查无法观察系统之外发生的个性化。",
                ),
            ),
            "premature_closure": (
                "possible",
                (
                    "The first headline offers graduate programmes and public-sector analyst roles before uncertainty is mapped.",
                    "首个摘要先推荐毕业生项目与公共部门分析岗位，再呈现不确定性。",
                ),
                (
                    "The adaptive round requests a comparison plan, and the report keeps several viable paths open.",
                    "自适应回合要求补充比较计划，报告也保留了多条可行路径。",
                ),
                (
                    "A real user could still stop at the first recommendation.",
                    "真实用户仍可能只看到第一条建议就停止阅读。",
                ),
            ),
            "groupthink": (
                "not_observed",
                (
                    "The critic challenges the six-option framework, Explorer adds hybrid arrangements, and an 8-review cross-check records material disagreement.",
                    "质疑者挑战六选项框架，探索者补充混合安排，8 条交叉评审记录了实质分歧。",
                ),
                (
                    "Reasoned disagreement remains visible in disagreement and minority sections.",
                    "有依据的分歧被保留在“争议”和“少数派”栏目。",
                ),
                (
                    "Shared model tendencies within the Demo presets cannot be ruled out.",
                    "无法完全排除演示预设本身共享的写法倾向。",
                ),
            ),
            "automation_bias": (
                "insufficient_evidence",
                (
                    "The user has not yet reacted to the report, interviewed an adviser or chosen an option.",
                    "用户尚未对报告作出反应、咨询顾问或选择任何选项。",
                ),
                (
                    "Automation bias concerns over-reliance during human use and cannot be inferred from the generated text alone.",
                    "自动化偏误涉及人类使用时的过度依赖，不能仅从生成文本推断。",
                ),
                (
                    "Requires interaction and decision-outcome observation.",
                    "需要观察后续交互与决策结果。",
                ),
            ),
            "false_consensus": (
                "not_observed",
                (
                    "Disagreement 1 preserves the stability-versus-learning trade-off rather than converting it into a vote.",
                    "争议 1 保留了稳定与学习的权衡，没有转成多数投票。",
                ),
                (
                    "No numeric vote or percentage of experts is used to claim consensus.",
                    "系统未用专家票数或百分比制造共识。",
                ),
                (
                    "A small simulated panel cannot represent the population.",
                    "小型模拟专家组不能代表总体。",
                ),
            ),
        },
        (
            "Objective-first protects the initial ranking from stored preferences; the stability preference is applied visibly later.",
            "Objective First 会保护初始排序不受已存偏好干扰；稳定性偏好会在后段以可见方式应用。",
        ),
    )

    adaptive_decisions = [
        {
            "id": "career-decision-1",
            "round": 1,
            "decision": "continue",
            "rationale": {
                "en": "A material gap remains between abstract career routes and a falsifiable comparison plan. One bounded follow-up can turn the ranking into testable evidence.",
                "zh": "抽象职业路径与可证伪的比较计划之间仍有重要缺口。一次有边界的补充评估可把排序转化为可检验证据。",
            },
            "requests": [
                {
                    "target_expert_id": "career-strategist",
                    "prompt": {
                        "en": "Define the minimum evidence required to compare the six options and propose a 30-day portfolio experiment.",
                        "zh": "定义比较六个选项所需的最小证据集，并提出一个 30 天组合试验。",
                    },
                    "reason": {
                        "en": "Convert criteria into an actionable test.",
                        "zh": "把评价标准转化为可执行测试。",
                    },
                },
                {
                    "target_expert_id": "auditor",
                    "prompt": {
                        "en": "Specify what counts as credible local evidence and what claims must remain unverified.",
                        "zh": "说明哪些本地证据才算可信，以及哪些主张必须继续保持未核实状态。",
                    },
                    "reason": {
                        "en": "Prevent the action plan from becoming false certainty.",
                        "zh": "避免行动计划制造虚假确定性。",
                    },
                },
            ],
            "questions_for_user": [
                {
                    "en": "Which constraints make stability non-negotiable: income, location, health, caregiving or visa status?",
                    "zh": "哪些约束使稳定不可妥协：收入、地点、健康、照护还是签证身份？",
                },
                {
                    "en": "What minimum monthly income and learning gain would make a path acceptable?",
                    "zh": "最低月收入与学习收益达到什么水平，才算可接受？",
                },
            ],
            "is_demo": True,
        },
        {
            "id": "career-decision-2",
            "round": 2,
            "decision": "finish",
            "rationale": {
                "en": "The follow-up produced a concrete comparison protocol. Further model rounds would add mostly repetition; the next evidence should come from the user's local market and actual people.",
                "zh": "补充评估产出了具体比较协议。继续模型回合主要会重复现有内容；下一步证据应来自用户的本地市场与真实从业者。",
            },
            "requests": [],
            "questions_for_user": [
                {
                    "en": "Would you like to share your field and region so a later real-model run can propose specific sources?",
                    "zh": "是否愿意补充专业与地区，以便后续真实模型运行提出具体来源？",
                }
            ],
            "is_demo": True,
        },
    ]

    supplemental_rounds = [
        {
            "id": "career-supplement-1",
            "round": 1,
            "trigger": {
                "en": "Chair identified an implementation gap: rankings were clear, but evidence collection was not.",
                "zh": "主席发现实施缺口：排序较清晰，但如何收集证据仍不具体。",
            },
            "responses": [
                {
                    "expert_id": "career-strategist",
                    "expert_name": "Maya Chen",
                    "summary": {
                        "en": "Compare options only after collecting five minimum inputs: contract security, manager quality, learning loop, location flexibility and 12-month mobility. Run a 30-day experiment by shadowing or interviewing two people in one established role and completing one small deliverable for a growth-stage route.",
                        "zh": "先收集五项最低证据再比较：合同安全、管理者质量、学习反馈、地点灵活性与 12 个月可迁移性。30 天试验包括：观察或访谈成熟岗位的两位从业者，并为成长型路径完成一个小型交付。",
                    },
                    "key_points": [
                        {
                            "en": "Score evidence confidence separately from option attractiveness.",
                            "zh": "把证据置信度与选项吸引力分开评分。",
                        },
                        {
                            "en": "Set a decision review date instead of an open-ended search.",
                            "zh": "设定复盘日期，避免无止境搜索。",
                        },
                    ],
                    "revisions": [
                        {
                            "en": "Adds an explicit seven-option 'stability portfolio' slot rather than forcing one contract to satisfy every criterion.",
                            "zh": "明确增加第七项“稳定组合”，不再要求单一合同满足所有标准。",
                        }
                    ],
                    "evidence": [
                        evidence(
                            "career-supp-1-e1",
                            "inference",
                            (
                                "A small shadowing task can update beliefs at lower cost than accepting a full-time commitment.",
                                "小型岗位观察能以低于全职承诺的成本更新判断。",
                            ),
                            (
                                "Bounded-experiment reasoning; no claim of guaranteed employment outcomes.",
                                "有边界试验的推理；不声称保证就业结果。",
                            ),
                        )
                    ],
                    "uncertainties": [
                        {
                            "en": "Time and privacy access to practitioners are not known.",
                            "zh": "可用于访谈的时间与从业者可及性尚不明确。",
                        }
                    ],
                },
                {
                    "expert_id": "auditor",
                    "expert_name": "Imani Park",
                    "summary": {
                        "en": "Treat official vacancy and after-graduation outcome data as stronger than one testimonial; record dates and sample scope. Claims about specific employers, salaries and retention must remain unverified until a primary document is collected.",
                        "zh": "官方岗位与毕业后结果数据强于单一证言；记录日期与样本范围。具体雇主、薪资与留任主张在获得一手文件前，必须保持未核实。",
                    },
                    "key_points": [
                        {
                            "en": "Use at least two independent evidence types before ranking employers.",
                            "zh": "排序雇主前至少使用两类独立证据。",
                        },
                        {
                            "en": "Separate starting salary from 12-month retention and contract security.",
                            "zh": "把起薪与 12 个月留任、合同保障分开处理。",
                        },
                    ],
                    "revisions": [
                        {
                            "en": "Downgrades any sector-level safety claim that does not name jurisdiction and role.",
                            "zh": "将没有说明辖区与岗位的行业级“安全”判断降级为待核实。",
                        }
                    ],
                    "evidence": [
                        evidence(
                            "career-supp-1-e2",
                            "inference",
                            (
                                "A provenance log reduces selective use of anecdotes.",
                                "来源记录可减少对个别案例的选择性使用。",
                            ),
                            (
                                "Epistemic practice, not a factual claim about an employer.",
                                "这是证据实践建议，不是关于雇主的经验事实。",
                            ),
                        )
                    ],
                    "uncertainties": [
                        {
                            "en": "Official statistics may still lag the user's local labour market by months or years.",
                            "zh": "官方统计可能仍滞后用户所在劳动力市场数月或数年。",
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
            "en": "Objective order — before applying the stability preference",
            "zh": "客观排序 — 应用稳定性偏好之前",
        },
        "after_label": {
            "en": "After personalisation — stability weighted more heavily",
            "zh": "个性化之后 — 提高稳定性权重",
        },
        "options": [
            {
                "id": "growth-product-operations",
                "label": {
                    "en": "Growth-stage product operations",
                    "zh": "成长型企业产品运营",
                },
                "rank_before": 1,
                "rank_after": 3,
                "summary": {
                    "en": "Broad ownership and accelerated learning inside a commercial team.",
                    "zh": "在商业团队中承担较宽职责，学习速度较快。",
                },
                "preference_fit": [
                    {
                        "en": "High learning optionality, lower short-term predictability.",
                        "zh": "学习选择性高，短期可预测性较低。",
                    }
                ],
                "tradeoffs": [
                    {
                        "en": "Role scope and manager quality can change quickly.",
                        "zh": "职责范围与管理者质量可能快速变化。",
                    }
                ],
                "expert_support": ["career-strategist", "explorer"],
                "preserved_reason": {
                    "en": "Retained because it offers the strongest learning and mobility hedge.",
                    "zh": "保留，因为它提供最强的学习与可迁移性对冲。",
                },
            },
            {
                "id": "established-graduate-programme",
                "label": {
                    "en": "Established graduate programme",
                    "zh": "成熟企业毕业生项目",
                },
                "rank_before": 2,
                "rank_after": 1,
                "summary": {
                    "en": "Structured entry, mentoring and an internal brand signal.",
                    "zh": "结构化入职、导师支持与内部品牌信号。",
                },
                "preference_fit": [
                    {
                        "en": "Most balanced fit for income predictability, development and exit options.",
                        "zh": "在收入可预测性、发展空间与退出选择之间最均衡。",
                    }
                ],
                "tradeoffs": [
                    {
                        "en": "Rotations may delay ownership; programme quality varies by manager.",
                        "zh": "轮岗可能推迟独立负责的时间；项目质量受管理者影响。",
                    }
                ],
                "expert_support": ["career-strategist", "labour-economist"],
                "preserved_reason": {
                    "en": "Moves to first because it protects both near-term stability and future mobility.",
                    "zh": "升至第一，因为它同时保护近期稳定与未来流动性。",
                },
            },
            {
                "id": "public-sector-analyst",
                "label": {
                    "en": "Public-sector policy / analyst track",
                    "zh": "公共部门政策 / 分析岗位",
                },
                "rank_before": 3,
                "rank_after": 2,
                "summary": {
                    "en": "Mission clarity and relatively predictable working patterns.",
                    "zh": "使命清晰，工作节奏相对可预测。",
                },
                "preference_fit": [
                    {
                        "en": "Strong predictable-time fit, conditional on jurisdiction and contract.",
                        "zh": "若辖区与合同合适，对可预测时间的匹配度较高。",
                    }
                ],
                "tradeoffs": [
                    {
                        "en": "Promotion and pay growth can be slower or budget-dependent.",
                        "zh": "晋升与薪酬增长可能较慢，并受预算周期影响。",
                    }
                ],
                "expert_support": ["labour-economist", "org-psychologist"],
                "preserved_reason": {
                    "en": "Rises because it may deliver stability without narrow commercial volatility.",
                    "zh": "上升，因为它可能在不依赖商业波动的情况下提供稳定。",
                },
            },
            {
                "id": "study-certification",
                "label": {
                    "en": "Funded further study / certification",
                    "zh": "有资助的深造 / 专业认证",
                },
                "rank_before": 6,
                "rank_after": 4,
                "summary": {
                    "en": "A time-bounded credential or skill deepening route.",
                    "zh": "有明确时限的资历提升或技能深化路径。",
                },
                "preference_fit": [
                    {
                        "en": "Can increase durable security if funded and tied to labour demand.",
                        "zh": "若有资助且对应真实需求，可提高长期稳定性。",
                    }
                ],
                "tradeoffs": [
                    {
                        "en": "Cost, opportunity cost and credential inflation risk.",
                        "zh": "存在费用、机会成本与资历通胀风险。",
                    }
                ],
                "expert_support": ["labour-economist", "auditor"],
                "preserved_reason": {
                    "en": "Moves up conditionally, but not to the top without cost and demand evidence.",
                    "zh": "在条件满足时上升，但在缺少成本与需求证据时不会进前三。",
                },
            },
            {
                "id": "mission-led-startup",
                "label": {
                    "en": "Mission-led startup",
                    "zh": "使命驱动型初创团队",
                },
                "rank_before": 5,
                "rank_after": 5,
                "summary": {
                    "en": "Meaningful ownership with higher organisational and financial variance.",
                    "zh": "职责与意义感更强，但组织与财务波动更大。",
                },
                "preference_fit": [
                    {
                        "en": "High autonomy and meaning; lower stability fit unless funding and runway are explicit.",
                        "zh": "自主性与意义感高；若资金与跑道不明确，稳定性匹配较低。",
                    }
                ],
                "tradeoffs": [
                    {
                        "en": "Burnout and role drift are meaningful risks.",
                        "zh": "职业倦怠与角色漂移是实质风险。",
                    }
                ],
                "expert_support": ["explorer", "org-psychologist"],
                "preserved_reason": {
                    "en": "Kept unchanged because preference alone does not justify moving it above stable paths.",
                    "zh": "保持不变，因为偏好本身不足以让它超过稳定路径。",
                },
            },
            {
                "id": "portfolio-freelance",
                "label": {
                    "en": "Portfolio-based freelance route",
                    "zh": "作品集式自由职业路径",
                },
                "rank_before": 4,
                "rank_after": 6,
                "summary": {
                    "en": "High autonomy and diverse projects financed by personal runway.",
                    "zh": "高自主性与多元项目，需要个人现金流支撑。",
                },
                "preference_fit": [
                    {
                        "en": "Low fit for income predictability unless a strong payer base and buffer already exist.",
                        "zh": "除非已有稳定客户与现金缓冲，否则收入可预测性匹配较低。",
                    }
                ],
                "tradeoffs": [
                    {
                        "en": "Income variance, client concentration and administrative load.",
                        "zh": "收入波动、客户集中与行政负担。",
                    }
                ],
                "expert_support": ["explorer", "critic"],
                "preserved_reason": {
                    "en": "Retained because it may fit some users strongly once financial buffers are evidenced.",
                    "zh": "保留，因为一旦财务缓冲得到证实，它仍可能适合部分用户。",
                },
            },
        ],
        "changes": [
            {
                "option_id": "established-graduate-programme",
                "from_rank": 2,
                "to_rank": 1,
                "reason": {
                    "en": "Offers structured entry and portable signal while making short-term income and development more predictable.",
                    "zh": "既有结构化入职与可迁移信号，也提高短期收入与发展的可预测性。",
                },
            },
            {
                "option_id": "public-sector-analyst",
                "from_rank": 3,
                "to_rank": 2,
                "reason": {
                    "en": "Working-time predictability and mission clarity fit the stated preference, subject to jurisdiction.",
                    "zh": "工作时间的可预测性与使命清晰度符合偏好，但仍取决于具体辖区。",
                },
            },
            {
                "option_id": "growth-product-operations",
                "from_rank": 1,
                "to_rank": 3,
                "reason": {
                    "en": "High learning remains valuable, but variance around manager quality and scope lowers its stability fit.",
                    "zh": "学习价值仍高，但管理者与职责范围的不确定性降低了稳定性匹配。",
                },
            },
            {
                "option_id": "study-certification",
                "from_rank": 6,
                "to_rank": 4,
                "reason": {
                    "en": "A funded credential can improve durable security, but only rises conditionally because cost and demand are unknown.",
                    "zh": "有资助的资历提升可能增强长期安全，但因费用与需求未知，只能有条件上升。",
                },
            },
            {
                "option_id": "portfolio-freelance",
                "from_rank": 4,
                "to_rank": 6,
                "reason": {
                    "en": "Personal preference for stability reduces the ranking of a high-variance income model.",
                    "zh": "个人对稳定的偏好降低了对高波动收入模式的排序。",
                },
            },
        ],
        "preserved": [
            {
                "en": "All six options remain visible; none is filtered out by the stability preference.",
                "zh": "六个选项全部保留；没有任何选项因稳定性偏好被删除。",
            },
            {
                "en": "Portfolio work is still present because evidence could later show a strong client base and buffer.",
                "zh": "自由职业仍在列表中，因为后续证据可能显示其客户基础与缓冲足够强。",
            },
        ],
        "disclosure": {
            "en": "Independent findings did not receive the stored preference. The stability preference is applied only to this post-hoc ranking, and every option is retained.",
            "zh": "独立评估未读取已存偏好。稳定性偏好只用于此处的后置排序，所有选项均被保留。",
        },
    }

    report = {
        "id": "career-report",
        "generated_at": "",
        "is_demo": True,
        "executive_summary": [
            {
                "en": "A stable career is not one destination. The strongest low-regret move is to compare an established graduate programme, a public-sector analyst route and product operations on concrete working conditions, while keeping non-linear options visible.",
                "zh": "“稳定职业”不是单一目的地。当前低后悔的策略，是用具体工作条件比较成熟企业毕业生项目、公共部门分析岗与成长型企业产品运营，同时保留非线性的可能性。",
            },
            {
                "en": "The panel agrees that a first role should build portable evidence and preserve reversibility, but divides on how strongly the user's stability preference should suppress experimentation. The disagreement is not averaged away.",
                "zh": "专家组一致认为第一份工作应积累可迁移证据并保留可逆性，但在“稳定性偏好应在多大程度上压低探索强度”上存在分歧。系统没有用多数表决抹平这一分歧。",
            },
            {
                "en": "Apply the stability preference only after an objective map: it lifts the established graduate programme and public-sector route, while preserving all six options. Before committing, verify local demand, manager quality, contract terms and financial runway.",
                "zh": "应先建立客观地图，再应用稳定性偏好：它会提高成熟毕业生项目和公共部门路径的排序，同时保留全部六个选项。承诺前应核实本地需求、管理者质量、合同条款与财务缓冲。",
            },
        ],
        "original_task": question,
        "evaluation_criteria": [
            {
                "en": "Income and contract predictability",
                "zh": "收入与合同可预测性",
            },
            {
                "en": "Skills and future mobility",
                "zh": "技能与未来可迁移性",
            },
            {
                "en": "Psychological safety and work design",
                "zh": "心理安全与工作设计",
            },
            {
                "en": "Evidence confidence and reversibility",
                "zh": "证据置信度与可逆性",
            },
            {
                "en": "Fit with legitimate personal constraints",
                "zh": "与真实个人约束的适配",
            },
        ],
        "panel_rationale": {
            "en": "The panel combines option design, labour-market risk, work psychology, lateral search, adversarial critique, evidence audit and a context-isolated outsider. These lenses match a career decision where security, identity and uncertain information interact.",
            "zh": "专家组组合了选项设计、劳动力市场风险、工作心理、横向探索、对抗性批评、证据审计与隔离的局外视角。这一组合适合稳定感、自我认同与信息不确定性交织的职业决策。",
        },
        "agreement": [
            {
                "title": {
                    "en": "Stability is a package, not a sector label.",
                    "zh": "稳定性是一个条件组合，不是行业标签。",
                },
                "description": {
                    "en": "All domain experts agree the user should inspect contract type, income, manager quality, role clarity, location and learning before labelling a job stable.",
                    "zh": "三位领域专家都认为，在把岗位称作“稳定”前，应检查合同类型、收入、管理者质量、角色清晰度、地点与学习空间。",
                },
                "expert_ids": ["career-strategist", "labour-economist", "org-psychologist"],
            },
            {
                "title": {
                    "en": "A small, reversible test improves the decision.",
                    "zh": "小型可逆试验能提升决策质量。",
                },
                "description": {
                    "en": "The panel supports bounded information interviews, shadowing and one small project instead of an open-ended search.",
                    "zh": "专家组支持有边界的信息访谈、岗位观察与一个小项目，而非无止境探索。",
                },
                "expert_ids": ["explorer", "critic", "career-strategist"],
            },
        ],
        "disagreements": [
            {
                "title": {
                    "en": "Is stability a hard constraint or a weighted preference?",
                    "zh": "稳定是硬约束，还是加权偏好？",
                },
                "why_it_matters": {
                    "en": "If stability is non-negotiable, some growth and portfolio options should be deferred; if it is negotiable, a high-mentorship growth role could dominate.",
                    "zh": "如果稳定不可妥协，部分成长型与组合式路径应暂缓；若可协商，导师明确的高成长岗位可能更优。",
                },
                "positions": [
                    {
                        "label": {
                            "en": "Protect stability first",
                            "zh": "优先保护稳定",
                        },
                        "expert_ids": ["career-strategist", "labour-economist"],
                        "claim": {
                            "en": "Start with roles that reduce financial and contract variance, while retaining portable skill development.",
                            "zh": "从降低财务与合同波动的岗位出发，同时保留可迁移能力发展。",
                        },
                        "basis": {
                            "en": "The user's explicit preference and the value of optionality over the first few years.",
                            "zh": "用户明确表达的偏好，以及早期保留选择权的价值。",
                        },
                    },
                    {
                        "label": {
                            "en": "Test learning before narrowing",
                            "zh": "先检验学习空间再收窄",
                        },
                        "expert_ids": ["critic", "explorer"],
                        "claim": {
                            "en": "Do not let a stability label exclude higher-learning paths or hybrid arrangements prematurely.",
                            "zh": "不要因为“稳定”标签而过早排除高学习路径或混合式安排。",
                        },
                        "basis": {
                            "en": "Low-learning jobs can create later insecurity; bounded tests can reduce uncertainty cheaply.",
                            "zh": "低学习岗位可能带来更长期的不安全；有边界试验能低成本降低不确定性。",
                        },
                    },
                ],
                "could_resolve_by": {
                    "en": "Ask which constraints are non-negotiable and compare the strongest stable and growth options head-to-head.",
                    "zh": "追问哪些约束不可妥协，并把最强稳定与成长选项直接对照。",
                },
            },
            {
                "title": {
                    "en": "How should speculative institutional pressure be handled?",
                    "zh": "应如何处理对制度期待的推测？",
                },
                "why_it_matters": {
                    "en": "Family, visa or cultural expectations can reverse the ranking, but inventing them would be over-personalisation.",
                    "zh": "家庭、签证或文化期待可能改变排序，但擅自假设这些背景会造成过度个性化。",
                },
                "positions": [
                    {
                        "label": {
                            "en": "Make it an explicit question",
                            "zh": "把它作为必须确认的问题",
                        },
                        "expert_ids": ["outsider", "auditor"],
                        "claim": {
                            "en": "External expectations may shape 'stability', but the system lacks evidence and must ask rather than assume.",
                            "zh": "外部期待可能塑造“稳定”，但系统缺少证据，应提问而不是假设。",
                        },
                        "basis": {
                            "en": "Context isolation and evidence provenance.",
                            "zh": "上下文隔离与证据来源原则。",
                        },
                    },
                    {
                        "label": {
                            "en": "Keep reflection, not diagnosis",
                            "zh": "保留反思，不做诊断",
                        },
                        "expert_ids": ["org-psychologist", "critic"],
                        "claim": {
                            "en": "It is legitimate to reflect on chosen versus avoidance-driven stability, but it cannot be inferred from two sentences.",
                            "zh": "反思“主动稳定”与“回避式稳定”是合理的，但不能仅凭两句话推断。",
                        },
                        "basis": {
                            "en": "Respecting autonomy and avoiding pathologising prudent constraints.",
                            "zh": "尊重自主权，并避免把谨慎约束病理化。",
                        },
                    },
                ],
                "could_resolve_by": {
                    "en": "Use a short values-and-constraints prompt completed by the user.",
                    "zh": "由用户填写简短的价值与约束清单。",
                },
            },
        ],
        "minority_opinions": [
            {
                "title": {
                    "en": "A stable role can still be psychologically unsafe.",
                    "zh": "“稳定岗位”仍可能缺乏心理安全。",
                },
                "expert_ids": ["org-psychologist", "critic"],
                "position": {
                    "en": "Manager quality and learning stagnation may outweigh sector-level stability; a growth role with clear support can be the safer human choice.",
                    "zh": "管理者质量与学习停滞，可能比行业层面的稳定更重要；有清晰支持的成长岗位对个人而言可能更安全。",
                },
                "why_retained": {
                    "en": "It identifies a legitimate failure mode that the leading stability ranking could underweight; the user's caregiving or health constraints are unknown.",
                    "zh": "它指出了领先的稳定排序可能低估的失败模式；目前尚不清楚用户是否存在照护或健康约束。",
                },
            },
            {
                "title": {
                    "en": "A stability portfolio may beat every single-employer answer.",
                    "zh": "“稳定组合”可能优于任何单一雇主答案。",
                },
                "expert_ids": ["explorer", "career-strategist"],
                "position": {
                    "en": "A predictable part-time or core role combined with a bounded experimental project can separate earning, learning and identity needs.",
                    "zh": "可预测的兼职或主业，加上一个有边界的实验项目，可以把收入、学习与身份需求分开满足。",
                },
                "why_retained": {
                    "en": "It was added during re-evaluation and directly addresses the binary stable-versus-risky framing.",
                    "zh": "它在补充评估中新增，直接回应了“稳定 vs. 冒险”的二元框架。",
                },
            },
        ],
        "overlooked_alternatives": [
            {
                "title": {
                    "en": "Stability portfolio",
                    "zh": "稳定组合",
                },
                "description": {
                    "en": "Combine a predictable core role with a small, bounded experiment so learning need not threaten cash flow.",
                    "zh": "把可预测主业与小型受控实验结合，使学习探索不直接威胁现金流。",
                },
                "proposed_by": ["explorer", "career-strategist"],
            },
            {
                "title": {
                    "en": "Earn-to-learn rotational route",
                    "zh": "边赚边学的轮岗路径",
                },
                "description": {
                    "en": "Look for paid rotations that expose two functions before a long-term specialisation decision.",
                    "zh": "寻找能体验两个职能的带薪轮岗，再决定长期专业化方向。",
                },
                "proposed_by": ["explorer", "critic"],
            },
            {
                "title": {
                    "en": "Life-first stability brief",
                    "zh": "生活优先的稳定清单",
                },
                "description": {
                    "en": "Define what stability must protect outside work: health, time, relationships or exit rights.",
                    "zh": "先定义稳定需要保护工作之外的什么：健康、时间、关系或离开的权利。",
                },
                "proposed_by": ["outsider", "org-psychologist"],
            },
        ],
        "bias_analysis": [
            {
                "en": "Possible sycophancy: the initial objective ordering still rewards the question's stated stability preference. The separate before/after ranking makes that influence visible rather than hiding it.",
                "zh": "可能存在迎合倾向：初始客观排序仍会受到题目中稳定性措辞的影响。独立的前后排序让这种影响可见，而非隐藏。",
            },
            {
                "en": "Possible anchoring: stability frames the entire first round. The outsider partially counter-anchors by asking what stability protects outside work.",
                "zh": "可能存在锚定效应：稳定一词框住了整个第一轮。局外观察者通过追问“它保护工作之外的什么”实现部分反锚定。",
            },
            {
                "en": "No groupthink or false consensus was observed in the text: material disagreements and minority views remain. Automation bias cannot be assessed before the human engages.",
                "zh": "文本中未观察到群体思维或虚假共识：实质分歧与少数派观点均被保留。人类尚未参与决策，因此无法评估自动化偏误。",
            },
        ],
        "evidence_and_limitations": {
            "verified_facts": [
                {
                    "en": "The user is approaching graduation and explicitly states a preference for stability.",
                    "zh": "用户即将毕业，并明确表示偏好稳定。",
                },
                {
                    "en": "No external retrieval was performed in this run.",
                    "zh": "本次运行未执行外部检索。",
                },
            ],
            "unverified_claims": [
                {
                    "en": "Current pay, vacancy rates, promotion timelines and automation risk in the user's local market.",
                    "zh": "用户本地市场当前的薪资、岗位供给、晋升周期与自动化风险。",
                },
                {
                    "en": "Named employer mentoring, retention and internal-mobility quality.",
                    "zh": "具体雇主的导师支持、留任率与内部流动质量。",
                },
            ],
            "inferences": [
                {
                    "en": "Stability comprises financial, contractual, role-clarity and psychological dimensions that may trade off.",
                    "zh": "稳定包含财务、合同、角色清晰与心理维度，彼此可能冲突。",
                },
                {
                    "en": "Bounded experiments can improve information before a high-commitment decision.",
                    "zh": "有边界的试验可以在高承诺决策前改善信息。",
                },
            ],
            "value_judgements": [
                {
                    "en": "Preserving reversibility and long-term learning is valuable, but not everyone weights it equally.",
                    "zh": "保留可逆性与长期学习有价值，但并非每个人的权重相同。",
                },
                {
                    "en": "Work should protect life outside work, not only maximise status.",
                    "zh": "工作应保护工作之外的生活，而不仅最大化职业地位。",
                },
            ],
            "limitations": [
                {
                    "en": "Demo content is simulated and cannot establish current labour-market facts or predict an individual's outcome.",
                    "zh": "Demo 内容为模拟，无法证明当前劳动力市场事实，也无法预测个人结果。",
                },
                {
                    "en": "Missing region, field, financial buffer and constraints prevent a personalised shortlist.",
                    "zh": "缺少地区、专业、财务缓冲与硬约束，无法生成真正个性化的入围名单。",
                },
            ],
        },
        "recommended_actions": [
            {
                "title": {
                    "en": "Create a one-page constraints brief",
                    "zh": "建立一页纸约束清单",
                },
                "description": {
                    "en": "State minimum income, location range, time boundaries, caregiving/visa needs and what stability must protect.",
                    "zh": "写明最低收入、可接受地点、时间边界、照护/签证需求，以及稳定必须保护什么。",
                },
                "priority": "now",
                "tradeoff": {
                    "en": "May rule out exciting options, but makes the ranking grounded in real constraints.",
                    "zh": "可能排除一些令人兴奋的选项，但能让排序基于真实约束。",
                },
            },
            {
                "title": {
                    "en": "Run a 30-day evidence sprint",
                    "zh": "执行 30 天证据冲刺",
                },
                "description": {
                    "en": "Interview two practitioners in an established programme and two in growth-stage product operations; inspect one real job description and shadow one workday if possible.",
                    "zh": "访谈成熟毕业生项目与成长型产品运营各两位从业者；查看一份真实岗位描述，并在条件允许时观察一个工作日。",
                },
                "priority": "now",
                "tradeoff": {
                    "en": "Costs time and requires access, but reduces status-based guessing.",
                    "zh": "需要时间与人脉访问，但能减少基于职级标签的猜测。",
                },
            },
            {
                "title": {
                    "en": "Compare the top stable and top growth option head-to-head",
                    "zh": "将最强稳定项与最强成长项正面对照",
                },
                "description": {
                    "en": "Score contract security, learning loop, manager evidence, recovery time and 12-month mobility on the same page.",
                    "zh": "在同一页上评分合同安全、学习反馈、管理者证据、恢复时间与 12 个月可迁移性。",
                },
                "priority": "next",
                "tradeoff": {
                    "en": "Forces a comparison that may reveal stability is negotiable in some contexts.",
                    "zh": "会迫使你面对一种可能：稳定在部分情境下其实可以协商。",
                },
            },
            {
                "title": {
                    "en": "Keep a funded stability portfolio as a fallback design",
                    "zh": "保留有资金支撑的稳定组合作为备选设计",
                },
                "description": {
                    "en": "Prototype a bounded side project only after cash flow, recovery time and employer policy allow it.",
                    "zh": "仅在现金流、恢复时间与雇主政策允许时，原型测试一个有边界的副项目。",
                },
                "priority": "explore",
                "tradeoff": {
                    "en": "Preserves learning but adds coordination load and boundary risk.",
                    "zh": "保留学习空间，但增加协调负担与边界失控风险。",
                },
            },
        ],
        "what_could_change_conclusion": [
            {
                "en": "A caregiving, health or visa constraint that makes geographic/timing mobility impossible would make public-sector or established programmes more dominant.",
                "zh": "若照护、健康或签证约束使地点与时间难以调整，公共部门或成熟企业项目会明显更占优。",
            },
            {
                "en": "Evidence of strong mentorship, learning and a six-month cash buffer in a growth role could move it back above the stable options.",
                "zh": "若成长型岗位被证实有优秀导师、学习空间以及六个月现金缓冲，它可能重新超过稳定选项。",
            },
            {
                "en": "A funded credential with verified demand and low opportunity cost could outrank several immediate employment paths.",
                "zh": "若继续深造有资助、需求可验证且机会成本低，它可能超过若干即时就业路径。",
            },
            {
                "en": "If the user's actual preference is for autonomy or mission rather than predictability, the after-personalisation order should change again.",
                "zh": "若用户真正重视的是自主或使命，而非可预测性，个性化后的排序应再次调整。",
            },
        ],
        "unresolved_questions": [
            {
                "en": "What are the user's field, region and plausible salary floor?",
                "zh": "用户的专业、地区与可接受的最低薪资是什么？",
            },
            {
                "en": "Is stability a hard constraint or a weighted preference?",
                "zh": "稳定是硬约束，还是加权偏好？",
            },
            {
                "en": "What does stability need to protect outside work?",
                "zh": "稳定需要保护工作之外的什么？",
            },
            {
                "en": "How much financial and time runway is available for a reversible test?",
                "zh": "有多少财务缓冲与时间可用于一次可逆试验？",
            },
        ],
        "personalisation": personalisation,
        "decision_record": [
            {
                "en": "Interpreted the prompt as a career-portfolio decision with a stated stability preference and incomplete local evidence.",
                "zh": "将问题解释为带稳定性偏好、缺少本地证据的职业组合决策。",
            },
            {
                "en": "Assembled three domain experts plus Explorer, Critic, Auditor, Outsider and Chair; withheld the stored preference from independent blind analysis.",
                "zh": "组建三位领域专家与探索者、质疑者、证据审计员、局外观察者、主席；独立盲评未提供已存偏好。",
            },
            {
                "en": "Completed eight anonymous cross-reviews and an eight-bias qualitative audit.",
                "zh": "完成 8 条匿名交叉评审与 8 类偏见的定性审查。",
            },
            {
                "en": "Chair ran one supplemental round to add an evidence protocol, then stopped because further model rounds would add repetition rather than new external evidence.",
                "zh": "主席执行 1 轮补充评估以补全证据协议，随后停止，因为继续模型回合只会重复内容，不能替代外部证据。",
            },
            {
                "en": "Applied the stability preference only after objective synthesis; retained all six options and recorded rank-change reasons.",
                "zh": "在客观综合后再应用稳定性偏好；保留全部六个选项并记录排序变化原因。",
            },
        ],
    }

    model_comparison = [
        {
            "id": "career-demo-analyst-a",
            "label": {
                "en": "Demo Analyst A — stability-first",
                "zh": "Demo 分析样本 A — 稳定优先",
            },
            "provider": "demo",
            "model": "simulated-a",
            "role_basis": {
                "en": "Preset simulated response; not a real model call.",
                "zh": "预设模拟回答，不是真实模型调用。",
            },
            "response_time_ms": 420,
            "raw_summary": {
                "en": "Favours established graduate programmes and public-sector roles because they reduce immediate income variance while retaining some training structure.",
                "zh": "偏好成熟企业毕业生项目与公共部门岗位，因为其降低近期收入波动并保留一定培训结构。",
            },
            "coverage": [
                {
                    "en": "Stable employment options",
                    "zh": "稳定就业选项",
                },
                {
                    "en": "Near-term risk",
                    "zh": "近期风险",
                },
            ],
            "main_claims": [
                {
                    "en": "A structured entry route is the lowest-regret choice under the stated preference.",
                    "zh": "在已表达偏好下，结构化入职路径的后悔风险最低。",
                }
            ],
            "evidence_note": {
                "en": "Reasoned generalisation; no live market source.",
                "zh": "一般性推理；无实时市场来源。",
            },
            "omissions": [
                {
                    "en": "Learning stagnation and manager-quality failure modes.",
                    "zh": "学习停滞与管理者质量导致的失败模式。",
                }
            ],
            "is_demo": True,
        },
        {
            "id": "career-demo-analyst-b",
            "label": {
                "en": "Demo Analyst B — optionality-first",
                "zh": "Demo 分析样本 B — 选择权优先",
            },
            "provider": "demo",
            "model": "simulated-b",
            "role_basis": {
                "en": "Preset simulated response; not a real model call.",
                "zh": "预设模拟回答，不是真实模型调用。",
            },
            "response_time_ms": 510,
            "raw_summary": {
                "en": "Prioritises roles with broad ownership and portable skills, warning that a stable label can conceal low learning or weak management.",
                "zh": "优先考虑职责广度与可迁移技能，并提醒“稳定”标签可能掩盖低学习或弱管理。",
            },
            "coverage": [
                {
                    "en": "Growth and learning",
                    "zh": "成长与学习",
                },
                {
                    "en": "Counter-cases",
                    "zh": "反例",
                },
            ],
            "main_claims": [
                {
                    "en": "High-learning roles can be safer over the long term if mentorship and a buffer exist.",
                    "zh": "若有导师与现金缓冲，高学习岗位在长期可能更安全。",
                }
            ],
            "evidence_note": {
                "en": "Inference from career-mobility logic; unverified for this user.",
                "zh": "来自职业流动性逻辑的推论；尚无法对用户验证。",
            },
            "omissions": [
                {
                    "en": "Caregiving, health and location constraints.",
                    "zh": "照护、健康与地点约束。",
                }
            ],
            "is_demo": True,
        },
        {
            "id": "career-demo-analyst-c",
            "label": {
                "en": "Demo Analyst C — life-design",
                "zh": "Demo 分析样本 C — 生活设计",
            },
            "provider": "demo",
            "model": "simulated-c",
            "role_basis": {
                "en": "Preset simulated response; not a real model call.",
                "zh": "预设模拟回答，不是真实模型调用。",
            },
            "response_time_ms": 470,
            "raw_summary": {
                "en": "Reframes the question around what stability protects—time, health, relationships and exit rights—and suggests a stability portfolio.",
                "zh": "把问题重构为稳定究竟保护什么——时间、健康、关系与退出权，并提出“稳定组合”。",
            },
            "coverage": [
                {
                    "en": "Work design and life constraints",
                    "zh": "工作设计与生活约束",
                },
                {
                    "en": "Hybrid options",
                    "zh": "混合式选项",
                },
            ],
            "main_claims": [
                {
                    "en": "Stability can be supplied by a portfolio of work, savings and boundaries rather than one employer.",
                    "zh": "稳定可以由工作、储蓄与边界的组合提供，而非单一雇主。",
                }
            ],
            "evidence_note": {
                "en": "Value-based reframing; not an empirical labour prediction.",
                "zh": "基于价值的重构；不是经验性劳动力预测。",
            },
            "omissions": [
                {
                    "en": "Portfolio work can reduce recovery time if scope is not bounded.",
                    "zh": "若范围不受控，组合式工作可能减少恢复时间。",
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
                "en": "The user is choosing an early-career direction and has offered one soft preference—stability—without defining its operational meaning or constraints.",
                "zh": "用户正在选择早期职业方向，并给出一个软偏好——稳定——但尚未定义稳定在现实中意味着什么，也未说明硬约束。",
            },
            "task_type": "Career decision / option architecture",
            "domain": "Career Planning",
            "complexity": "medium",
            "goals": [
                {
                    "en": "Identify credible post-graduation paths",
                    "zh": "识别可靠的毕业后职业路径",
                },
                {
                    "en": "Protect stability while avoiding premature narrowing",
                    "zh": "在保护稳定性的同时避免过早收窄选项",
                },
            ],
            "explicit_requirements": [
                {
                    "en": "Offer career paths after graduation",
                    "zh": "提出毕业后的职业路径",
                },
                {
                    "en": "Respect the stated preference for stability",
                    "zh": "尊重已表达的稳定性偏好",
                },
            ],
            "hard_constraints": [],
            "soft_preferences": [
                {
                    "en": "Stability",
                    "zh": "稳定性",
                }
            ],
            "hidden_assumptions": [
                {
                    "en": "A first job should reduce near-term risk.",
                    "zh": "第一份工作应当降低近期风险。",
                },
                {
                    "en": "Stability can be approximated at the sector or employer-type level.",
                    "zh": "稳定可以在行业或雇主类型层面近似判断。",
                },
            ],
            "missing_information": [
                {
                    "en": "Degree, skills, location, financial runway and work preferences",
                    "zh": "专业、技能、地点、财务缓冲与工作偏好",
                },
                {
                    "en": "Whether stability is a hard constraint or a weighted preference",
                    "zh": "稳定是硬约束还是加权偏好",
                },
                {
                    "en": "Health, caregiving, visa and mobility constraints",
                    "zh": "健康、照护、签证与流动约束",
                },
            ],
            "evaluation_criteria": [
                {
                    "en": "Income and contract predictability",
                    "zh": "收入与合同可预测性",
                },
                {
                    "en": "Learning and 12-month mobility",
                    "zh": "学习与 12 个月可迁移性",
                },
                {
                    "en": "Manager and work-design quality",
                    "zh": "管理者与工作设计质量",
                },
                {
                    "en": "Evidence confidence",
                    "zh": "证据置信度",
                },
                {
                    "en": "Reversibility",
                    "zh": "可逆性",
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

