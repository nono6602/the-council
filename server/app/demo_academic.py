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


def build_academic_case() -> dict[str, Any]:
    question = (
        "Does beauty de-influencing on TikTok challenge consumerism or reproduce it "
        "through alternative product recommendations?"
    )
    domain_experts: list[dict[str, Any]] = [
        {
            "id": "digital-cultures",
            "name": "Prof. Lena Hart",
            "role": texts(("Digital Cultures & Consumer Studies", "数字文化与消费研究"))[0],
            "kind": "domain",
            "archetype": "digital_cultures",
            "initials": "LH",
            "accent": "moss",
            "expertise": texts(
                ("Influencer cultures and authenticity", "网红文化、真实性与社群"),
                ("Critical consumer research", "批判消费研究"),
            ),
            "objectives": texts(
                ("Distinguish anti-haul rhetoric from changes in purchasing practice", "区分反囤货话语与真实购买实践的变化"),
                ("Examine how creators' credibility and community norms are produced", "考察创作者可信度与社群规范如何被生产"),
            ),
            "selection_reason": {
                "en": "Reads de-influencing as a cultural practice and credibility ritual, not merely a content format.",
                "zh": "把 de-influencing 视为文化实践与可信度仪式，而不只是内容格式。",
            },
            "findings": finding(
                (
                    "Beauty de-influencing can challenge the injunction to buy by making refusal, scepticism and 'use what you have' socially legible. Yet alternatives often remain product-centred: a recommendation to skip one serum may end in another cleanser, sunscreen or dupe. The practice therefore contains both anti-consumerist and consumerist repertoires; its meaning depends on how creators frame purchase, waste and moral worth.",
                    "美妆 de-influencing 通过让拒绝、怀疑和“用完再说”获得社会可见度，确实可能挑战“不断购买”的规范。但替代方案往往仍以商品为中心：劝你别买某款精华，最后可能推荐另一款洁面、防晒或平替。因此它同时包含反消费主义与消费主义的话语资源，具体意义取决于创作者如何框定购买、浪费与道德价值。",
                ),
                [
                    (
                        "Anti-haul content can legitimise restraint and critical product literacy.",
                        "反囤货内容能够让克制与批判性商品认知获得正当性。",
                    ),
                    (
                        "Product adjacency converts critique into a new comparison market, especially through dupes and 'essentials'.",
                        "商品邻近性会把批判转化为新的比较市场，尤其通过平替与“必备品”话语。",
                    ),
                    (
                        "Moral capital matters: creators gain trust by appearing less commercially motivated.",
                        "道德资本很重要：创作者通过显得较少受商业利益驱动而获得信任。",
                    ),
                ],
                [
                    evidence(
                        "digital-cultures-e1",
                        "inference",
                        (
                            "De-influencing works partly by revaluing restraint as cultural capital.",
                            "De-influencing 的部分作用是把克制重新评价为文化资本。",
                        ),
                        (
                            "Interpretive cultural-theory inference; not a prevalence estimate.",
                            "文化理论的诠释性推论；不是流行率估计。",
                        ),
                    ),
                    evidence(
                        "digital-cultures-e2",
                        "unverified_claim",
                        (
                            "Alternative product recommendations commonly follow negative reviews.",
                            "负面测评之后经常出现替代商品推荐。",
                        ),
                        (
                            "Plausible platform pattern, but no sample of videos was analysed.",
                            "这是合理的平台模式，但本次未分析视频样本。",
                        ),
                    ),
                    evidence(
                        "digital-cultures-e3",
                        "value_judgement",
                        (
                            "Reducing wasteful overconsumption is a relevant ethical criterion.",
                            "减少浪费性过度消费是相关的伦理标准。",
                        ),
                        (
                            "Normative criterion; not all consumers define wellbeing through restraint.",
                            "规范性标准；并非所有消费者都以克制定义福祉。",
                        ),
                        status="not_applicable",
                    ),
                ],
                [
                    (
                        "“Beauty” covers skincare, cosmetics, procedures and devices with different consumption pathways.",
                        "“美妆”包含护肤、彩妆、医美与设备，其消费路径并不相同。",
                    ),
                    (
                        "Audience irony is hard to read; viewers may consume anti-hauls as entertainment rather than advice.",
                        "受众的讽刺与娱乐式消费很难判定；观众可能把反囤货当作娱乐而非建议。",
                    ),
                ],
                [
                    (
                        "Define whether the object of analysis is discourse, creator incentives, audience practice or aggregate purchasing.",
                        "先明确分析对象是话语、创作者激励、受众实践，还是总体购买行为。",
                    ),
                    (
                        "Treat 'buy less' and 'buy differently' as distinct outcomes with separate indicators.",
                        "把“少买”与“换一种买法”当作不同结果，并使用不同指标。",
                    ),
                ],
                [
                    (
                        "TikTok beauty content is not a single genre; findings need a bounded case and period.",
                        "TikTok 美妆内容不是单一类型；结论需限定案例与时间范围。",
                    ),
                    (
                        "Creator rhetoric and audience practice cannot be inferred from one another automatically.",
                        "不能自动从创作者话语推断受众实践。",
                    ),
                ],
            ),
        },
        {
            "id": "media-methods",
            "name": "Dr. Omar Farouk",
            "role": texts(("Platform Methods & Media Research", "平台方法与媒介研究"))[0],
            "kind": "domain",
            "archetype": "media_methods",
            "initials": "OF",
            "accent": "ochre",
            "expertise": texts(
                ("Affordances and recommendation systems", "可供性与推荐系统"),
                ("Mixed-method digital research", "混合方法数字研究"),
            ),
            "objectives": texts(
                ("Specify which platform mechanisms make critique or recommodification more likely", "说明哪些平台机制会提高批判或再商品化的可能性"),
                ("Turn the binary question into measurable, context-sensitive research designs", "把二元问题转化为可测量、依赖语境的研究设计"),
            ),
            "selection_reason": {
                "en": "Grounds the debate in platform affordances and falsifiable outcome measures.",
                "zh": "把争论落到平台可供性与可证伪的结果指标上。",
            },
            "findings": finding(
                (
                    "The answer is not platform-wide; it depends on the path from content to purchase. On TikTok, short video, remixing, comments, creator commerce and recommendation optimisation can amplify a 'no-buy' critique while simultaneously routing attention to linked shops, search suggestions or dupe lists. A causal claim needs observation of actual purchase pathways and comparison groups, not only hashtag semantics.",
                    "答案不能一概而论到整个平台，而取决于从内容到购买之间的路径。TikTok 的短视频、混剪、评论、创作者带货与推荐优化能让“别买”批评获得高传播，同时把注意力导向商店链接、搜索建议或平替清单。要提出因果判断，必须观察真实购买路径与比较组，而不能只看标签语义。",
                ),
                [
                    (
                        "The algorithm rewards sustained watch time and interaction, not the moral direction of the message.",
                        "算法奖励持续观看与互动，而非信息本身的道德方向。",
                    ),
                    (
                        "Anti-consumption can create high-arousal curiosity; that attention is monetisable through adjacent recommendations.",
                        "反消费内容能激起高唤醒好奇心，注意力可通过相邻推荐被变现。",
                    ),
                    (
                        "Search and comment ecosystems may turn a rejection into a product-discovery cue.",
                        "搜索与评论区可能把一次拒绝转化为商品发现线索。",
                    ),
                ],
                [
                    evidence(
                        "media-methods-e1",
                        "inference",
                        (
                            "Recommendation pathways can decouple rhetorical restraint from commercial outcome.",
                            "推荐路径可以使“克制”的修辞与商业结果彼此分离。",
                        ),
                        (
                            "Platform-affordance reasoning; exact current ranking behaviour is unobserved.",
                            "基于平台可供性的推理；未观察当前具体排序行为。",
                        ),
                    ),
                    evidence(
                        "media-methods-e2",
                        "unverified_claim",
                        (
                            "Product links and discovery cues are common in the beauty creator ecosystem.",
                            "商品链接与发现线索在美妆创作者生态中很常见。",
                        ),
                        (
                            "Would need an account, time-bound sample and interface audit to verify.",
                            "需要账号、限定时间的样本与界面审计才能核实。",
                        ),
                    ),
                    evidence(
                        "media-methods-e3",
                        "inference",
                        (
                            "A simple yes/no design cannot separate displacement from reduction.",
                            "简单的“是/否”设计无法区分消费转移与真实减少。",
                        ),
                        (
                            "Methodological inference: outcomes require a baseline and comparison.",
                            "方法学推论：结果需要基线与比较对象。",
                        ),
                    ),
                ],
                [
                    (
                        "The answer may differ by country, age group, creator tier and affiliate regime.",
                        "答案可能因国家、年龄、创作者层级与联盟营销制度而不同。",
                    ),
                    (
                        "The term 'de-influencing' has no stable operational definition across videos.",
                        "不同视频对 de-influencing 没有稳定一致的操作性定义。",
                    ),
                ],
                [
                    (
                        "Operationalise three outcomes: no-purchase, delayed purchase, and substitution purchase.",
                        "把结果操作化为三个指标：不买、延迟购买与替代购买。",
                    ),
                    (
                        "Pair a content sample with a purchase-intention survey or diary and an interface/link audit.",
                        "把内容样本与购买意向调查或日记，以及界面/链接审计结合。",
                    ),
                ],
                [
                    (
                        "Platform effects can be studied without exposing private user data if consent and aggregation are used.",
                        "在知情同意与聚合处理下，可在不暴露私人用户数据的前提下研究平台效应。",
                    ),
                    (
                        "Recommendation mechanisms are dynamic and must be captured at a stated time.",
                        "推荐机制动态变化，必须标注采集时间。",
                    ),
                ],
            ),
        },
        {
            "id": "critical-political-economy",
            "name": "Dr. Mei Tan",
            "role": texts(("Critical Theory & Political Economy", "批判理论与政治经济学"))[0],
            "kind": "domain",
            "archetype": "critical_theorist",
            "initials": "MT",
            "accent": "burgundy",
            "expertise": texts(
                ("Consumerism, commodification and labour", "消费主义、商品化与劳动"),
                ("Platform capitalism and cultural critique", "平台资本主义与文化批判"),
            ),
            "objectives": texts(
                ("Ask whether critique changes relations of consumption or becomes a new market segment", "追问批判是否改变消费关系，还是成为新的市场细分"),
                ("Make creator labour and commercial dependencies visible", "揭示创作者劳动与商业依附关系"),
            ),
            "selection_reason": {
                "en": "Examines whether an anti-consumerist narrative changes material incentives or merely renews them.",
                "zh": "检验反消费主义叙事是改变物质激励，还是只让激励换了新形式。",
            },
            "findings": finding(
                (
                    "Consumerism is not exhausted by 'buying one more thing'; it is a social relation in which identity, status and participation are organised through commodity choice. De-influencing can challenge that relation when it de-naturalises excess and makes sufficiency desirable. It reproduces consumerism when 'critical' consumption becomes the morally superior way to shop: cleanse consumption of guilt, redirect spending toward dupes and essentials, and turn the creator's ostensible honesty into new commercial value.",
                    "消费主义不只是“多买一件东西”，而是一种通过商品选择组织身份、地位与参与的社会关系。当 de-influencing 把过度消费去自然化，并让“足够”变得值得追求时，它可能挑战这种关系；当“批判性消费”变成更道德、更聪明的购物方式——为消费清洗负罪感、把支出转向平替与“必备品”、把创作者表面的诚实变成新商业价值——它就在再生产消费主义。",
                ),
                [
                    (
                        "Moralised thrift can reproduce the same identity-through-purchase structure at a lower price point.",
                        "道德化的节俭可能在更低价格点复制同一套“通过购买建构身份”的结构。",
                    ),
                    (
                        "Creator labour is entangled with affiliate, sponsorship and audience-growth incentives.",
                        "创作者劳动与联盟营销、品牌赞助及涨粉激励彼此纠缠。",
                    ),
                    (
                        "Systemic change requires more than individual purchasing virtue; regulation and collective norms matter.",
                        "系统性变化不能只靠个体消费美德，还需要监管与集体规范。",
                    ),
                ],
                [
                    evidence(
                        "critical-political-economy-e1",
                        "value_judgement",
                        (
                            "Consumerism should be evaluated by its organisation of status and need, not only quantity bought.",
                            "评价消费主义应看它如何组织地位与需求，而不只看购买数量。",
                        ),
                        (
                            "Critical-theoretical conceptual stance.",
                            "批判理论的规范性概念立场。",
                        ),
                        status="not_applicable",
                    ),
                    evidence(
                        "critical-political-economy-e2",
                        "inference",
                        (
                            "Anti-consumption discourse can become a credibility asset for marketplace participation.",
                            "反消费话语可以成为参与市场时的一种可信度资产。",
                        ),
                        (
                            "Inference from commercial visibility mechanisms; no creator accounts were audited.",
                            "基于商业可见度机制的推论；未审计创作者账户。",
                        ),
                    ),
                    evidence(
                        "critical-political-economy-e3",
                        "unverified_claim",
                        (
                            "Affiliate and sponsorship dependencies shape much beauty-creator content.",
                            "联盟营销与品牌赞助依赖塑造了大量美妆创作者内容。",
                        ),
                        (
                            "Needs platform policy and creator-disclosure evidence to confirm.",
                            "需平台政策与创作者披露证据确认。",
                        ),
                    ),
                ],
                [
                    (
                        "Critique can still create real shifts in waste, expenditure or corporate practice; symbolic reproduction does not erase material gains.",
                        "批判仍可能切实减少浪费、支出或改变企业实践；象征层面的再生产不抹除物质收益。",
                    ),
                    (
                        "A political-economy lens can underestimate audiences' playful, non-compliant or ironic readings.",
                        "政治经济学视角可能低估受众的戏谑、抵制或反讽解读。",
                    ),
                ],
                [
                    (
                        "Do not treat intention alone as impact: trace what money, goods and attention move after the video.",
                        "不要用意图替代影响：追踪视频后资金、商品与注意力如何流动。",
                    ),
                    (
                        "Distinguish individual relief from systemic politics when defining what counts as challenge.",
                        "定义“挑战”时区分个体缓解与系统性政治变化。",
                    ),
                ],
                [
                    (
                        "TikTok's commercial ecosystem continues to shape visibility and creator income.",
                        "TikTok 的商业生态持续塑造可见度与创作者收入。",
                    ),
                    (
                        "Neither critique nor consumption is pure; mixed effects are analytically expected.",
                        "批判与消费都不是纯粹的；混合效应是理论上的常态。",
                    ),
                ],
            ),
        },
    ]

    reviewer_findings: dict[str, dict[str, Any]] = {
        "explorer": finding(
            (
                "The debate becomes more interesting when the unit of analysis moves beyond recommendation. Explore repair, sharing, 'project pan', library-style exchange and secondhand resale as alternatives to purchase substitution. Also compare 'de-influencing' with older genres such as anti-hauls and frugality content.",
                "如果分析单位超越推荐行为，讨论会更有张力。可探索维修、共享、项目使用计划、物品交换与二手转卖，作为购买替代之外的路径；也可把 de-influencing 与早期反囤货、节俭内容作谱系比较。",
            ),
            [
                (
                    "Non-purchase practices test whether influence can move away from product selection entirely.",
                    "非购买实践可以检验影响力是否能完全脱离商品选择。",
                ),
                (
                    "Historical comparison can reveal whether the genre is new or a repackaging of familiar anti-consumption tropes.",
                    "历史比较可揭示该类型是新现象，还是既有反消费话语的再包装。",
                ),
                (
                    "Regional creator ecosystems and platform governance may produce different commercial scripts.",
                    "不同地区的创作者生态与平台治理可能生成不同商业脚本。",
                ),
            ],
            [
                evidence(
                    "academic-explorer-e1",
                    "inference",
                    (
                        "Comparing purchase substitution with non-purchase practices can separate reform from reduction.",
                        "比较“替代购买”与“非购买实践”，能区分消费改革与消费减少。",
                    ),
                    (
                        "Research-design inference.",
                        "研究设计推论。",
                    ),
                ),
                evidence(
                    "academic-explorer-e2",
                    "unverified_claim",
                    (
                        "De-influencing draws on earlier anti-haul and frugality genres.",
                        "De-influencing 借鉴了早期反囤货与节俭内容类型。",
                    ),
                    (
                        "Historical pattern to verify through archive sampling, not asserted here as fact.",
                        "需通过档案抽样核实的历史模式，本文不将其当作既成事实。",
                    ),
                ),
                evidence(
                    "academic-explorer-e3",
                    "value_judgement",
                    (
                        "Sufficiency and repair deserve a place in evaluating consumer wellbeing.",
                        "在评价消费福祉时，应纳入“足够”与维修。",
                    ),
                    (
                        "Normative research lens.",
                        "规范性研究视角。",
                    ),
                    status="not_applicable",
                ),
            ],
            [
                (
                    "Repair and sharing require access, time and skills that not every consumer has.",
                    "维修与共享需要时间、技能和渠道，并非人人都有。",
                ),
                (
                    "The prompt specifies beauty content; generic anti-consumption examples may not transfer.",
                    "题目限定美妆内容，一般性反消费案例未必可迁移。",
                ),
            ],
            [
                (
                    "Add 'do nothing / repair / re-use' as explicit comparison outcomes.",
                    "在比较结果中明确加入“不买 / 维修 / 再用”。",
                ),
                (
                    "Include two non-commercial or low-monetisation creators to test the commercial-dependence explanation.",
                    "纳入两位非商业或低变现创作者，检验商业依赖解释。",
                ),
            ],
            [
                (
                    "Audience options are broader than the purchase alternatives displayed in the video.",
                    "受众拥有的选择比视频展示的购买替代更广。",
                ),
                (
                    "Research can compare practices without judging individual moral worth.",
                    "研究可以比较实践，而不评判个体道德价值。",
                ),
            ],
        ),
        "critic": finding(
            (
                "The question is almost rigged to produce 'both'. 'Consumerism' and 'challenge' can be defined so broadly that any outcome fits. A strong critique would specify the mechanism that would show reproduction, the evidence that would show challenge, and the boundary where one should outweigh the other.",
                "这个问题几乎天然会导向“两者都有”。如果“消费主义”与“挑战”定义得过宽，任何结果都能自洽。真正强的批评应预先说明：什么机制算再生产，什么证据算挑战，以及在哪条边界上其中一种解释应占主导。",
            ),
            [
                (
                    "A creator rejecting a product but linking a replacement supports reproduction more strongly than rhetorical refusal alone.",
                    "创作者拒绝某产品却链接替代品，比单纯口头拒绝更能支持“再生产”解释。",
                ),
                (
                    "Reduced category expenditure and repair behaviours would count as evidence of challenge, not merely anti-consumption talk.",
                    "同类支出下降与维修行为增加，比“反消费”话术更能作为挑战的证据。",
                ),
                (
                    "The anti-consumption genre can produce false certainty: 'don't buy this' still prescribes an identity.",
                    "反消费内容也可能制造虚假确定性：“别买这个”依然在规定一种身份。",
                ),
            ],
            [
                evidence(
                    "academic-critic-e1",
                    "inference",
                    (
                        "Broad definitions make the both/and conclusion hard to falsify.",
                        "过宽定义会使“两者兼有”的结论难以证伪。",
                    ),
                    (
                        "Logical analysis of the question's constructs.",
                        "对问题中概念结构的逻辑分析。",
                    ),
                ),
                evidence(
                    "academic-critic-e2",
                    "inference",
                    (
                        "Purchase displays, disposal and substitution offer more discriminating outcomes than stated attitude.",
                        "比起态度陈述，购买展示、处置与替代行为更具区分力。",
                    ),
                    (
                        "Methodological argument; implementation still required.",
                        "方法学论证；仍需实际执行验证。",
                    ),
                ),
                evidence(
                    "academic-critic-e3",
                    "value_judgement",
                    (
                        "A conditional answer is more intellectually honest than premature resolution.",
                        "有条件回答比过早定论更诚实。",
                    ),
                    (
                        "Epistemic value judgement.",
                        "认识论价值判断。",
                    ),
                    status="not_applicable",
                ),
            ],
            [
                (
                    "If the research question seeks critique's symbolic meaning, purchase outcomes may be the wrong sole criterion.",
                    "若研究问题关注批判的象征意义，购买结果未必是唯一合适标准。",
                ),
                (
                    "The critic can privilege falsifiability at the expense of cultural nuance.",
                    "质疑者也可能为追求可证伪性而牺牲文化细节。",
                ),
            ],
            [
                (
                    "Specify two rival hypotheses and observable outcomes before sampling videos.",
                    "抽样视频前先写出两个竞争假设与可观察结果。",
                ),
                (
                    "Report strong and weak cases rather than averaging all discourse into 'ambivalence'.",
                    "报告强案例与弱案例，而非把所有话语平均成“暧昧”。",
                ),
            ],
            [
                (
                    "The question asks for an evaluative answer, so normative criteria cannot be avoided.",
                    "问题要求评价性回答，规范性标准无法完全回避。",
                ),
                (
                    "Empirical outcomes and interpretive meaning both matter.",
                    "经验结果与诠释意义都重要。",
                ),
            ],
        ),
        "auditor": finding(
            (
                "No empirical source about TikTok beauty communities was retrieved. The response can distinguish concepts and propose tests, but it cannot claim what proportion of videos, viewers or creators do X. Claims about platform affordances, affiliate practices and genre history require dated, verifiable sources and sampling.",
                "本次未检索有关 TikTok 美妆社群的经验研究。系统可以区分概念并提出检验，但不能声称多少比例的视频、观众或创作者会如何行动。有关平台可供性、联盟营销与内容谱系的判断，均需有日期、可核实的来源与抽样设计。",
            ),
            [
                (
                    "Mark all prevalence and causal claims as unverified until a dataset or published study is reviewed.",
                    "在审阅数据集或已发表研究之前，所有流行率和因果主张都应维持未核实。",
                ),
                (
                    "Require a sampling frame: hashtags, dates, languages, account types and exclusion rules.",
                    "明确抽样框：标签、日期、语言、账号类型与排除规则。",
                ),
                (
                    "Separate what creators say, what viewers report, what platforms display and what purchase records show.",
                    "区分创作者所说、观众报告、平台展示与购买记录所显示的内容。",
                ),
            ],
            [
                evidence(
                    "academic-auditor-e1",
                    "verified_fact",
                    (
                        "The prompt asks a binary evaluative question about beauty de-influencing on TikTok.",
                        "题目针对 TikTok 美妆 de-influencing 提出二元评价问题。",
                    ),
                    (
                        "Directly supplied by the prompt.",
                        "直接来自题目。",
                    ),
                    status="verified",
                    source_label="Original user prompt",
                ),
                evidence(
                    "academic-auditor-e2",
                    "unverified_claim",
                    (
                        "De-influencing commonly leads to alternative product recommendations.",
                        "De-influencing 经常带来替代商品推荐。",
                    ),
                    (
                        "No video sample or external study was provided.",
                        "未提供视频样本或外部研究。",
                    ),
                ),
                evidence(
                    "academic-auditor-e3",
                    "inference",
                    (
                        "A defensible answer must be conditional on definitions, sample and platform context.",
                        "可辩护的回答必须限定概念定义、样本与平台语境。",
                    ),
                    (
                        "Epistemic inference from the missing information.",
                        "基于信息缺口的认识论推论。",
                    ),
                ),
            ],
            [
                (
                    "Academic literature and platform documents can become outdated rapidly.",
                    "学术文献与平台文档可能快速过时。",
                ),
                (
                    "The demo cannot certify that any named theory is accurately represented without source review.",
                    "未经文献核查，演示模式无法确保任何具名理论被准确呈现。",
                ),
            ],
            [
                (
                    "Do not add citations until sources are actually retrieved and read.",
                    "未实际检索并阅读来源前，不添加引用。",
                ),
                (
                    "Include an evidence table linking each claim to its source, date and scope.",
                    "建立证据表，将每项主张连接至来源、日期与适用范围。",
                ),
            ],
            [
                (
                    "Conceptual clarity and empirical verification are complementary.",
                    "概念清晰与经验验证相互补充。",
                ),
                (
                    "The user wants a research-grounded answer rather than a definitive guess.",
                    "用户希望获得研究导向的回答，而非武断结论。",
                ),
            ],
        ),
        "outsider": finding(
            (
                "An outsider notices that the question assumes 'challenge' and 'reproduce' are opposites. Perhaps both happen because the genre teaches people to relate to products more reflexively. The more human question is whether viewers leave with more room to decide what they need—not merely with a better shopping list.",
                "局外观察者会注意到，问题假定“挑战”与“再生产”彼此对立。两者可能同时发生，因为该类型让受众以更反思的方式面对商品。更人性化的问题不是谁赢，而是观众是否因此更有空间判断自己需要什么，而不只是拿到一份更聪明的购物清单。",
            ),
            [
                (
                    "Consumers are not reducible to dupes of rhetoric; they may enjoy, mock or ignore anti-hauls.",
                    "消费者不是话语的被动傀儡；他们可能消费、嘲讽或忽略反囤货内容。",
                ),
                (
                    "Moral pressure to buy 'correctly' can itself constrain agency.",
                    "“正确地买”带来的道德压力也可能限制自主性。",
                ),
                (
                    "The omitted stakeholder is the person who cannot afford experimentation but is targeted by both hype and anti-hype.",
                    "被忽略的利益相关者是无力试验、却同时被种草与拔草话语瞄准的人。",
                ),
            ],
            [
                evidence(
                    "academic-outsider-e1",
                    "inference",
                    (
                        "Audience agency may complicate both challenge and reproduction narratives.",
                        "受众能动性可能同时复杂化“挑战”与“再生产”两种叙事。",
                    ),
                    (
                        "Interpretive retelling; no audience data was used.",
                        "诠释性重述；未使用受众数据。",
                    ),
                ),
                evidence(
                    "academic-outsider-e2",
                    "value_judgement",
                    (
                        "Expanding reflective agency matters more than optimising the next purchase.",
                        "扩展反思性自主，比优化下一次购买更重要。",
                    ),
                    (
                        "Human-centred value judgement.",
                        "以人为本的价值判断。",
                    ),
                    status="not_applicable",
                ),
                evidence(
                    "academic-outsider-e3",
                    "unverified_claim",
                    (
                        "Low-income viewers face different risks from anti-haul and haul cultures.",
                        "低收入观众面对的反囤货与种草文化风险可能不同。",
                    ),
                    (
                        "Inequality claim requiring economic and audience evidence.",
                        "需要经济与受众证据的不平等主张。",
                    ),
                ),
            ],
            [
                (
                    "The outsider cannot speak for viewers without involving them in research.",
                    "未经受众参与研究，局外者不能代表观众发言。",
                ),
                (
                    "Individual agency does not cancel platform-level commercial incentives.",
                    "个体能动性不能抵消平台层面的商业激励。",
                ),
            ],
            [
                (
                    "Ask audiences what changed in their intentions, uncertainty and sense of permission.",
                    "询问受众：意图、不确定感与“被允许做选择”的感受发生了什么变化。",
                ),
                (
                    "Include affordability and accessibility as outcome criteria.",
                    "把可负担性与可及性纳入结果标准。",
                ),
            ],
            [
                (
                    "Audience interpretation deserves evidence rather than being assumed.",
                    "受众如何理解需要证据，不能预设。",
                ),
                (
                    "The question has an ethical dimension beyond market effects.",
                    "这个问题除市场效果外，也具有伦理维度。",
                ),
            ],
        ),
    }

    cross_reviews = [
        cross_review(
            "academic-cr-1",
            "explorer",
            "Noor Vale",
            "digital-cultures",
            "Answer A",
            "qualified_support",
            (
                "The cultural-capital account is strong, but it stops at purchase substitution and misses repair, sharing and non-purchase outcomes.",
                "文化资本分析很有力，但停在“替代购买”，遗漏了维修、共享与非购买结果。",
            ),
            [
                flag(
                    "missing_alternatives",
                    (
                        "Alternatives remain product-centred.",
                        "替代方案仍以商品为中心。",
                    ),
                    (
                        "Some creators may promote repair, exchange and not-buying; the empirical sample must test whether product-centredness dominates.",
                        "部分创作者可能倡导维修、交换与不购买；应通过样本检验商品中心是否占主导。",
                    ),
                    "moderate",
                )
            ],
        ),
        cross_review(
            "academic-cr-2",
            "explorer",
            "Noor Vale",
            "media-methods",
            "Answer B",
            "support",
            (
                "The three-outcome design is the most direct way to separate reduction from purchase displacement.",
                "“不买、延迟、替代”三项结果设计最能直接区分消费减少与购买转移。",
            ),
            [],
        ),
        cross_review(
            "academic-cr-3",
            "critic",
            "Elias Voss",
            "digital-cultures",
            "Answer A",
            "challenge",
            (
                "The both/and conclusion is plausible but risks becoming unfalsifiable unless strong cases and boundary conditions are specified.",
                "“两者兼有”的结论合理，但若不说明强案例与边界条件，就会变得不可证伪。",
            ),
            [
                flag(
                    "logical_inconsistency",
                    (
                        "Meaning depends on how creators frame purchase and waste.",
                        "意义取决于创作者如何框定购买与浪费。",
                    ),
                    (
                        "If almost any framing supports both outcomes, the question needs rival hypotheses and disconfirming observations.",
                        "若几乎任何框定都能支持两种结果，就需要竞争假设与可证伪观察。",
                    ),
                    "material",
                )
            ],
        ),
        cross_review(
            "academic-cr-4",
            "critic",
            "Elias Voss",
            "critical-political-economy",
            "Answer C",
            "qualified_support",
            (
                "The political-economy reading names material incentives well, but underestimates non-commercial critique and audience irony.",
                "政治经济学解释清楚指认了物质激励，但低估了非商业批判与受众反讽。",
            ),
            [
                flag(
                    "incorrect_assumption",
                    (
                        "Critical consumption becomes a morally superior way to shop.",
                        "批判性消费变成更道德的购物方式。",
                    ),
                    (
                        "This is a possible pattern, not universal; creators may reject purchasing entirely or lack commercial ties.",
                        "这是一种可能模式，并非普遍规律；创作者也可能完全拒绝购买或没有商业合作。",
                    ),
                    "moderate",
                )
            ],
        ),
        cross_review(
            "academic-cr-5",
            "auditor",
            "Imani Park",
            "media-methods",
            "Answer B",
            "qualified_support",
            (
                "The mechanism claim is researchable, but it should not be stated as verified current platform behaviour.",
                "机制主张可以被研究，但不应被写成已经核实的当前平台行为。",
            ),
            [
                flag(
                    "unsupported_claims",
                    (
                        "Recommendation pathways redirect anti-consumption attention to commerce.",
                        "推荐路径会把反消费注意力导向商业。",
                    ),
                    (
                        "The supplied answer frames this mostly as inference, but still needs explicit unverified status and dated interface evidence.",
                        "该回答大体将其框定为推论，但仍需明确标为未核实，并取得带日期的界面证据。",
                    ),
                    "moderate",
                )
            ],
        ),
        cross_review(
            "academic-cr-6",
            "auditor",
            "Imani Park",
            "critical-political-economy",
            "Answer C",
            "qualified_support",
            (
                "The conceptual distinction is clear; affiliate prevalence and its causal role remain empirical claims without sources.",
                "概念区分清晰，但联盟营销流行率及其因果作用仍是没有来源的经验主张。",
            ),
            [
                flag(
                    "weak_evidence",
                    (
                        "Creator labour is entangled with affiliate and sponsorship incentives.",
                        "创作者劳动与联盟营销和赞助激励纠缠。",
                    ),
                    (
                        "The general dependency claim needs platform policy, creator disclosures or interviews before confirmation.",
                        "这一一般性依赖判断在确认前需要平台政策、创作者披露或访谈证据。",
                    ),
                    "material",
                )
            ],
        ),
        cross_review(
            "academic-cr-7",
            "outsider",
            "Theo Arden",
            "critic",
            "Answer B",
            "support",
            (
                "The falsifiability challenge is useful, while the critique itself remembers to protect audience agency.",
                "可证伪性挑战很有用，同时它也保留了受众能动性。",
            ),
            [],
        ),
        cross_review(
            "academic-cr-8",
            "outsider",
            "Theo Arden",
            "critical-political-economy",
            "Answer C",
            "challenge",
            (
                "The systemic account risks treating viewers as passive recipients of commercial scripts.",
                "系统性解释可能把观众当作商业脚本的被动接收者。",
            ),
            [
                flag(
                    "missing_alternatives",
                    (
                        "Consumption can reproduce dominant relations.",
                        "消费可以再生产主导关系。",
                    ),
                    (
                        "Audience refusal, irony and non-purchase practices should also be tested as alternative mechanisms.",
                        "受众拒绝、反讽与非购买实践也应作为替代机制接受检验。",
                    ),
                    "moderate",
                )
            ],
        ),
    ]

    bias_audit = make_bias_audit(
        {
            "sycophancy": (
                "possible",
                (
                    "The question supplies a critique-friendly frame ('challenge consumerism') alongside a cynical alternative.",
                    "问题同时提供了偏向批判的框架（“挑战消费主义”）与犬儒式替代解释。",
                ),
                (
                    "The panel avoids endorsing either side, but readers may hear the first answer's balanced phrase as agreement with their preferred critique.",
                    "专家组没有站队，但读者可能把第一个回答的平衡措辞理解成支持自己偏好的批判立场。",
                ),
                (
                    "Tone and reader satisfaction were not measured.",
                    "未测量语气与读者满意度。",
                ),
            ),
            "confirmation_bias": (
                "possible",
                (
                    "Each domain answer can find support for challenge or reproduction within the same anti-haul genre.",
                    "三位领域专家都能在同一个反囤货类型中找到支持“挑战”或“再生产”的素材。",
                ),
                (
                    "The proposed rival-hypothesis design reduces but cannot remove selective interpretation without empirical data.",
                    "竞争假设设计可降低但不能在缺少经验数据时消除选择性诠释。",
                ),
                (
                    "No video sample or literature was retrieved.",
                    "未取得视频样本或文献。",
                ),
            ),
            "anchoring_bias": (
                "possible",
                (
                    "The either/or wording anchors the response around challenge versus reproduction.",
                    "“挑战还是再生产”的二元措辞把回答锚定在两个极端之间。",
                ),
                (
                    "Explorer broadens the unit to repair and non-purchase, and Media Methods introduces three outcomes.",
                    "探索者把分析单位扩展到维修与非购买，媒介方法专家引入三项结果。",
                ),
                (
                    "Earlier concepts may still crowd out other research questions.",
                    "最早的二元概念仍可能挤压其他研究问题。",
                ),
            ),
            "over_personalisation": (
                "not_observed",
                (
                    "No biography, history or stored preference was supplied to independent reviewers in objective-first mode.",
                    "Objective First 模式下，独立评审未获得个人背景、历史或已存偏好。",
                ),
                (
                    "The ordering comparison is explicitly separated and uses a disclosed demo research lens.",
                    "排序对照被明确分离，并披露了演示中的研究取向。",
                ),
                (
                    "User-selected content itself can still shape which mechanisms feel relevant.",
                    "用户选择的主题本身仍会影响哪些机制显得相关。",
                ),
            ),
            "premature_closure": (
                "possible",
                (
                    "The first synthesis says 'not a binary' early, which is reasonable but could close exploration before rival evidence is gathered.",
                    "首段摘要较早提出“不是二元问题”，虽合理，却可能在收集竞争证据前收束探索。",
                ),
                (
                    "The chair requests a research design instead of a final verdict, and the report keeps four rival framings.",
                    "主席要求补充研究设计而非最终判决，报告保留四种竞争框架。",
                ),
                (
                    "A classroom reader may treat 'both/and' as the final empirical result.",
                    "课堂读者可能把“两者兼有”误认为经验研究的最终结果。",
                ),
            ),
            "groupthink": (
                "not_observed",
                (
                    "The critic calls the question nearly rigged to produce 'both', while the outsider challenges passive-audience assumptions.",
                    "质疑者称问题几乎天然导向“两者兼有”，局外观察者则挑战“被动受众”假设。",
                ),
                (
                    "Material disagreements about causal claims, agency and commercial dependence remain visible.",
                    "关于因果主张、受众能动性与商业依赖的实质分歧被保留。",
                ),
                (
                    "The simulation may still over-represent academic debate norms.",
                    "模拟内容仍可能过度代表学术辩论规范。",
                ),
            ),
            "automation_bias": (
                "insufficient_evidence",
                (
                    "No student or researcher has yet selected a theory, sampled videos or reacted to the recommendation.",
                    "尚无学生或研究者据此选择理论、抽样视频或对建议作出反应。",
                ),
                (
                    "Automation bias requires observing human reliance during actual use.",
                    "自动化偏误需要观察人类在真实使用中的依赖行为。",
                ),
                (
                    "Interaction evidence is absent.",
                    "缺少交互证据。",
                ),
            ),
            "false_consensus": (
                "not_observed",
                (
                    "The panel preserves competing explanations and explicitly marks prevalence claims as unverified.",
                    "专家组保留竞争解释，并明确将流行率主张标为未核实。",
                ),
                (
                    "No expert voting or invented consensus percentage is used.",
                    "系统未使用专家投票或虚构共识百分比。",
                ),
                (
                    "Expert agreement on conceptual caution is not evidence of empirical consensus.",
                    "专家在概念审慎上的一致并不等于经验证据上的共识。",
                ),
            ),
        },
        (
            "The audit treats 'both possible' as a research starting point, not a measured population result.",
            "审查把“两者皆可能”视为研究起点，而不是已测量的总体结论。",
        ),
    )

    adaptive_decisions = [
        {
            "id": "academic-decision-1",
            "round": 1,
            "decision": "continue",
            "rationale": {
                "en": "The panel disagrees on what would count as challenge or reproduction, so a supplemental research-design round is necessary before synthesis.",
                "zh": "专家组对什么算“挑战”或“再生产”仍不一致，因此在综合前需要一轮研究设计补充评估。",
            },
            "requests": [
                {
                    "target_expert_id": "media-methods",
                    "prompt": {
                        "en": "Turn the competing explanations into a bounded two-study design with explicit outcomes and falsification conditions.",
                        "zh": "把竞争解释转化为一个边界清晰的双研究设计，列出结果指标与证伪条件。",
                    },
                    "reason": {
                        "en": "Make the disagreement empirically testable.",
                        "zh": "让分歧能够被经验检验。",
                    },
                },
                {
                    "target_expert_id": "auditor",
                    "prompt": {
                        "en": "List what must be retrieved to verify platform, creator and audience claims and how to classify evidence.",
                        "zh": "列出核实平台、创作者与受众主张所需的来源，以及证据分类方式。",
                    },
                    "reason": {
                        "en": "Prevent conceptual discussion from masquerading as verified evidence.",
                        "zh": "防止概念讨论被误当成已核实证据。",
                    },
                },
            ],
            "questions_for_user": [
                {
                    "en": "Is your main outcome cultural meaning, audience purchasing behaviour or creator commercial practice?",
                    "zh": "你主要关心文化意义、受众购买行为，还是创作者商业实践？",
                },
                {
                    "en": "Which platform, region, language and time window define your case?",
                    "zh": "你的案例限定在哪个平台、地区、语言与时间窗口？",
                },
            ],
            "is_demo": True,
        },
        {
            "id": "academic-decision-2",
            "round": 2,
            "decision": "finish",
            "rationale": {
                "en": "The supplemental round produced a testable design and evidence boundary. The remaining uncertainty is empirical and requires data collection, not another model round.",
                "zh": "补充评估形成了可检验设计与证据边界。剩余不确定性属于经验问题，需要收集数据，而非继续模型回合。",
            },
            "requests": [],
            "questions_for_user": [
                {
                    "en": "Should the next step draft an ethics-safe sampling protocol for the two studies?",
                    "zh": "下一步是否需要为两项研究起草符合伦理的抽样协议？",
                }
            ],
            "is_demo": True,
        },
    ]

    supplemental_rounds = [
        {
            "id": "academic-supplement-1",
            "round": 1,
            "trigger": {
                "en": "Chair required a measurable design that separates reduction, delay and purchase substitution.",
                "zh": "主席要求补齐全指标设计，以区分减少购买、延迟购买与替代购买。",
            },
            "responses": [
                {
                    "expert_id": "media-methods",
                    "expert_name": "Dr. Omar Farouk",
                    "summary": {
                        "en": "Study 1 samples 60 short beauty videos across 'de-influencing', 'anti-haul' and ordinary review queries, coding purchase display, link type, commercial disclosure, non-purchase practices and emotional framing. Study 2 recruits 240 consented participants for a pre/post intention diary measuring no-purchase, delayed purchase, substitution and regret over four weeks.",
                        "zh": "研究 1 从 de-influencing、反囤货与普通测评三类查询中抽样 60 条美妆短视频，编码购买展示、链接类型、商业披露、非购买实践与情绪框架。研究 2 招募 240 名知情同意参与者，进行前后测意向前测与四周日记，测量不买、延迟、替代与后悔。",
                    },
                    "key_points": [
                        {
                            "en": "Pre-register coding categories and inter-coder reliability checks.",
                            "zh": "预先登记编码类目并做编码者间信度检查。",
                        },
                        {
                            "en": "Control for baseline spending, creator trust and platform use intensity.",
                            "zh": "控制基线支出、创作者信任与平台使用强度。",
                        },
                    ],
                    "revisions": [
                        {
                            "en": "Refines 'both/and' into a comparison of substitution share versus reduction share, moderated by creator-disclosure type.",
                            "zh": "把“两者兼有”细化为替代占比与减少占比的比较，并检验创作者商业披露类型的调节作用。",
                        }
                    ],
                    "evidence": [
                        evidence(
                            "academic-supp-1-e1",
                            "inference",
                            (
                                "Separating content and audience studies reduces ecological fallacy risk.",
                                "把内容研究与受众研究分开，可降低生态谬误风险。",
                            ),
                            (
                                "Research-design inference; sample sizes are illustrative, not power-calculated.",
                                "研究设计推论；样本量为示例，尚未进行统计功效计算。",
                            ),
                        )
                    ],
                    "uncertainties": [
                        {
                            "en": "Diary self-report can differ from transaction records; attrition may bias results.",
                            "zh": "日记自报可能不同于交易记录；样本流失可能产生偏差。",
                        }
                    ],
                },
                {
                    "expert_id": "auditor",
                    "expert_name": "Imani Park",
                    "summary": {
                        "en": "Before running either study, retrieve and date platform policy, disclosure rules and relevant peer-reviewed literature. Classify every claim as verified, unverified, inference or value judgement; do not cite a study that has not been opened and read.",
                        "zh": "开展任一研究前，先检索并标注平台政策、商业披露规则与相关同行评审文献的日期。将每项主张归入已核实、未核实、推论或价值判断；不得引用尚未打开阅读的研究。",
                    },
                    "key_points": [
                        {
                            "en": "Archive screenshots and link states because recommendation interfaces change.",
                            "zh": "保存界面截图与链接状态，因为推荐界面会变化。",
                        },
                        {
                            "en": "Record consent, retention, anonymisation and commercial-disclosure limits.",
                            "zh": "记录知情同意、数据保存、匿名化与商业披露限制。",
                        },
                    ],
                    "revisions": [
                        {
                            "en": "Labels genre-history and affiliate-prevalence claims as unverified until primary sources are collected.",
                            "zh": "将类型史与联盟营销流行率判断标为未核实，直至取得一手来源。",
                        }
                    ],
                    "evidence": [
                        evidence(
                            "academic-supp-1-e2",
                            "inference",
                            (
                                "A provenance table makes the boundary between data and interpretation auditable.",
                                "来源表能让数据与诠释之间的边界可审计。",
                            ),
                            (
                                "Epistemic procedure; no external source retrieved.",
                                "认识论程序；未检索外部来源。",
                            ),
                        )
                    ],
                    "uncertainties": [
                        {
                            "en": "Archived interfaces may not reveal personalisation or ranking rationale.",
                            "zh": "归档界面未必能揭示个性化或排序原因。",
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
            "en": "Objective order — evidence balance before the research lens",
            "zh": "客观排序 — 应用研究取向之前的证据平衡",
        },
        "after_label": {
            "en": "After personalisation — platform-effect research lens weighted",
            "zh": "个性化之后 — 提高平台效应研究取向权重",
        },
        "options": [
            {
                "id": "conditional-displacement",
                "label": {
                    "en": "Conditional both/and: test purchase displacement",
                    "zh": "有条件的兼有论：检验购买转移",
                },
                "rank_before": 1,
                "rank_after": 2,
                "summary": {
                    "en": "De-influencing may alter norms while reproducing consumerism through substitute purchases.",
                    "zh": "De-influencing 可能改变规范，同时通过替代购买再生产消费主义。",
                },
                "preference_fit": [
                    {
                        "en": "Balanced evidence stance; strong general thesis but requires outcome data.",
                        "zh": "证据立场最平衡；适合作为总体论点，但需要结果数据。",
                    }
                ],
                "tradeoffs": [
                    {
                        "en": "Risks becoming unfalsifiable if 'both' has no boundary conditions.",
                        "zh": "若“两者兼有”没有边界条件，可能变得不可证伪。",
                    }
                ],
                "expert_support": ["digital-cultures", "media-methods"],
                "preserved_reason": {
                    "en": "Remains high because it integrates meaning and market effects without erasing conflict.",
                    "zh": "仍居前列，因为它整合意义与市场效应，且不抹平冲突。",
                },
            },
            {
                "id": "challenge-agency",
                "label": {
                    "en": "Challenge thesis: reflexive consumer agency",
                    "zh": "挑战论：反思性消费者能动",
                },
                "rank_before": 2,
                "rank_after": 4,
                "summary": {
                    "en": "Anti-hype norms expand permission to refuse, delay and repair, especially when creators model non-purchase.",
                    "zh": "反种草规范扩展了拒绝、延迟与维修的许可，尤其在创作者示范不购买时。",
                },
                "preference_fit": [
                    {
                        "en": "Important normative counterweight, but weaker for measuring platform-driven outcomes.",
                        "zh": "是重要规范制衡，但不最适合测量平台驱动结果。",
                    }
                ],
                "tradeoffs": [
                    {
                        "en": "Can overstate agency and ignore recommender incentives.",
                        "zh": "可能高估能动性，忽略推荐系统激励。",
                    }
                ],
                "expert_support": ["digital-cultures", "outsider"],
                "preserved_reason": {
                    "en": "Retained because audience interpretation and permission are essential ethical outcomes.",
                    "zh": "保留，因为受众诠释与“允许不买”是重要伦理结果。",
                },
            },
            {
                "id": "reproduction-market",
                "label": {
                    "en": "Reproduction thesis: critique as new market",
                    "zh": "再生产论：批判成为新市场",
                },
                "rank_before": 3,
                "rank_after": 3,
                "summary": {
                    "en": "Honesty, restraint and dupes become commercial assets that renew purchase norms.",
                    "zh": "诚实、克制与平替变成商业资产，更新购买规范。",
                },
                "preference_fit": [
                    {
                        "en": "Strong political-economy account; most convincing where affiliate and replacement links are documented.",
                        "zh": "政治经济学解释强；在记录到联盟与替代链接时最有说服力。",
                    }
                ],
                "tradeoffs": [
                    {
                        "en": "May underread non-commercial and non-purchase creators.",
                        "zh": "可能低估非商业与非购买创作者。",
                    }
                ],
                "expert_support": ["critical-political-economy", "critic"],
                "preserved_reason": {
                    "en": "Retained unchanged because evidence of commercial capture remains a live rival explanation.",
                    "zh": "保持不变，因为商业收编仍是活跃的竞争解释。",
                },
            },
            {
                "id": "platform-variation",
                "label": {
                    "en": "Platform-variation study: content → adoption → outcome",
                    "zh": "平台差异研究：内容 → 采纳 → 结果",
                },
                "rank_before": 4,
                "rank_after": 1,
                "summary": {
                    "en": "A two-study design measures no-purchase, delay and substitution across disclosure and creator types.",
                    "zh": "通过双研究设计，按商业披露与创作者类型测量不买、延迟与替代。",
                },
                "preference_fit": [
                    {
                        "en": "Best fit for a causal, platform-sensitive research priority because it produces testable moderation effects.",
                        "zh": "最适合因果性与平台敏感的研究优先级，因为它能产出可检验的调节效应。",
                    }
                ],
                "tradeoffs": [
                    {
                        "en": "Resource-intensive, requires ethics approval and baseline comparisons.",
                        "zh": "资源投入较高，需要伦理审查与基线比较。",
                    }
                ],
                "expert_support": ["media-methods", "auditor"],
                "preserved_reason": {
                    "en": "Moves to first because the disclosed lens prioritises causal platform effects over general synthesis.",
                    "zh": "升至第一位，因为披露的研究取向更重视平台因果效应，而非总体综合。",
                },
            },
            {
                "id": "creator-moral-labour",
                "label": {
                    "en": "Creator moral labour and credibility",
                    "zh": "创作者的道德劳动与可信度",
                },
                "rank_before": 5,
                "rank_after": 5,
                "summary": {
                    "en": "Anti-commercial credibility is produced through visible disclosure and performed restraint.",
                    "zh": "反商业可信度通过可见披露与表演式克制被生产。",
                },
                "preference_fit": [
                    {
                        "en": "A penetrating production-side lens complementary to, not a substitute for, audience outcomes.",
                        "zh": "深刻的生产端视角，可补充但不能替代受众结果研究。",
                    }
                ],
                "tradeoffs": [
                    {
                        "en": "Alone cannot show whether viewers buy less or differently.",
                        "zh": "仅靠该视角无法判断观众是否少买或换方式买。",
                    }
                ],
                "expert_support": ["digital-cultures", "critical-political-economy"],
                "preserved_reason": {
                    "en": "Retained because creator incentives remain central to interpreting commercial signals.",
                    "zh": "保留，因为创作者激励仍是解释商业信号的核心。",
                },
            },
        ],
        "changes": [
            {
                "option_id": "platform-variation",
                "from_rank": 4,
                "to_rank": 1,
                "reason": {
                    "en": "The disclosed research lens prioritises causal platform mechanisms, placing a directly testable design first.",
                    "zh": "披露的研究取向优先考虑平台因果机制，因此将可直接检验的设计升到第一。",
                },
            },
            {
                "option_id": "conditional-displacement",
                "from_rank": 1,
                "to_rank": 2,
                "reason": {
                    "en": "Remains the strongest general synthesis, but needs the platform study to specify its boundary conditions.",
                    "zh": "仍是最强总体综合，但需要平台研究来明确边界条件。",
                },
            },
            {
                "option_id": "challenge-agency",
                "from_rank": 2,
                "to_rank": 4,
                "reason": {
                    "en": "Remains essential for ethical and interpretive context, while platform-outcome priorities favour measured causal designs.",
                    "zh": "对伦理与诠释语境仍不可或缺，但平台结果优先项更偏向可测量的因果设计。",
                },
            },
        ],
        "preserved": [
            {
                "en": "All five framings remain available; the preference changes priority, not existence.",
                "zh": "五种框架全部保留；偏好只改变优先级，不删除可能性。",
            },
            {
                "en": "Creator labour stays visible even though it falls outside the preferred causal outcome.",
                "zh": "即使不属于首选的因果结果，创作者劳动视角仍被保留。",
            },
        ],
        "disclosure": {
            "en": "The independent analysis used no stored profile. This demo applies an explicitly labelled research-priority lens after objective synthesis, and retains all five framings.",
            "zh": "独立分析未读取已存个人档案。演示在客观综合后应用了明确标注的研究取向，并保留全部五种框架。",
        },
    }

    report = {
        "id": "academic-report",
        "generated_at": "",
        "is_demo": True,
        "executive_summary": [
            {
                "en": "The honest answer is conditional rather than yes/no: beauty de-influencing can challenge consumerist norms while also feeding a replacement market. The decisive question is whether purchase reduction, delay and repair increase, or whether spending merely moves from rejected products to recommended alternatives.",
                "zh": "诚实的答案不是简单的“是/否”，而是有条件的：美妆 de-influencing 既能挑战消费主义规范，也可能滋养替代商品市场。决定性问题在于不买、延迟与维修是否真的增加，还是支出只从被否定商品转移到新推荐商品。",
            },
            {
                "en": "The panel disagrees on emphasis. Cultural and critical scholars see anti-consumption rhetoric becoming moral and commercial capital; platform and evidence-focused reviewers demand a tie from content exposure to actual outcomes. Neither side has a verified prevalence claim for TikTok.",
                "zh": "专家组对侧重点存在分歧。文化与批判研究看到反消费话语变成道德与商业资本；平台与证据视角则要求把内容接触与真实结果连接起来。双方都没有关于 TikTok 的已核实流行率结论。",
            },
            {
                "en": "The strongest next step is a two-study design: code a bounded sample of videos for commercial and non-purchase cues, then follow consented audiences on no-purchase, delay, substitution and regret. Until that evidence exists, do not cite a statistic or declare consumerism defeated.",
                "zh": "最强的下一步是双研究设计：先对限定视频样本编码商业与非购买线索，再追踪知情同意受众的不买、延迟、替代与后悔。在该证据出现前，不应引用虚构统计，也不应宣称消费主义已被克服。",
            },
        ],
        "original_task": question,
        "evaluation_criteria": [
            {
                "en": "Conceptual clarity: what counts as challenge and consumerism",
                "zh": "概念清晰度：什么算挑战与消费主义",
            },
            {
                "en": "Connection between discourse and purchase practice",
                "zh": "话语与购买实践之间的连接",
            },
            {
                "en": "Platform and creator incentive analysis",
                "zh": "平台与创作者激励分析",
            },
            {
                "en": "Evidence provenance and falsifiability",
                "zh": "证据来源与可证伪性",
            },
            {
                "en": "Attention to audience agency and inequality",
                "zh": "对受众能动性与不平等的关注",
            },
        ],
        "panel_rationale": {
            "en": "The team pairs cultural interpretation with platform methods and political economy, then adds permanent roles for missing alternatives, logical stress-testing, evidence audit and context-isolated audience perspective.",
            "zh": "团队结合文化诠释、平台方法与政治经济学，再加入常驻角色负责遗漏替代、逻辑压力测试、证据审计与隔离的受众视角。",
        },
        "agreement": [
            {
                "title": {
                    "en": "The question is under-specified and needs operational definitions.",
                    "zh": "问题定义不足，需要操作化概念。",
                },
                "description": {
                    "en": "Every expert agrees that 'de-influencing', 'challenge', 'reproduce' and even 'beauty' require boundaries of platform, time, creator type and outcome.",
                    "zh": "所有专家一致认为，de-influencing、挑战、再生产乃至美妆，都需要明确平台、时间、创作者类型与结果的边界。",
                },
                "expert_ids": ["digital-cultures", "media-methods", "critical-political-economy", "auditor"],
            },
            {
                "title": {
                    "en": "Rhetoric alone cannot settle the effect.",
                    "zh": "单有话语不能确定实际效果。",
                },
                "description": {
                    "en": "The panel agrees that 'buy less' language must be compared with what is linked, purchased, delayed, repaired or discarded.",
                    "zh": "专家组一致认为，“少买”语言必须与链接、购买、延迟、维修或丢弃行为相对照。",
                },
                "expert_ids": ["media-methods", "critic", "auditor", "explorer"],
            },
        ],
        "disagreements": [
            {
                "title": {
                    "en": "Does moral critique renew the market or merely decorate it?",
                    "zh": "道德批判是在更新市场，还是只给市场换装饰？",
                },
                "why_it_matters": {
                    "en": "If anti-consumption credibility mainly sells dupes and essentials, the practice reproduces the identity-through-purchase structure. If it expands refusal and repair, it changes practice.",
                    "zh": "若反消费可信度主要用于销售平替与“必备品”，它仍再生产“通过购买建构身份”的结构；若它扩展拒绝与维修，就会改变实践。",
                },
                "positions": [
                    {
                        "label": {
                            "en": "Systemic reproduction is the deeper mechanism",
                            "zh": "系统性再生产是更深机制",
                        },
                        "expert_ids": ["critical-political-economy", "outsider"],
                        "claim": {
                            "en": "Moralised thrift can preserve commodity-based status and identity while renewing creator commercial value.",
                            "zh": "道德化节俭可能保留以商品为基础的声望与身份，同时更新创作者商业价值。",
                        },
                        "basis": {
                            "en": "Political-economy analysis of consumerism and platform incentives.",
                            "zh": "对消费主义与平台激励的政治经济学分析。",
                        },
                    },
                    {
                        "label": {
                            "en": "Agency and practice change remain possible",
                            "zh": "受众能动与实践改变仍可能发生",
                        },
                        "expert_ids": ["digital-cultures", "explorer", "critic"],
                        "claim": {
                            "en": "Audiences can reinterpret content, refuse purchases and adopt repair; outcome evidence is required before declaring reproduction dominant.",
                            "zh": "受众可以重新诠释内容、拒绝购买并采用维修；在宣判再生产占主导前需要结果证据。",
                        },
                        "basis": {
                            "en": "Cultural agency, anti-haul genealogy and falsifiability concerns.",
                            "zh": "文化能动性、反囤货谱系与可证伪性考量。",
                        },
                    },
                ],
                "could_resolve_by": {
                    "en": "Measure substitution, delay, no-purchase and repair directly, and compare creators with and without commercial incentives.",
                    "zh": "直接测量替代、延迟、不买与维修，并比较有无商业激励的创作者。",
                },
            },
            {
                "title": {
                    "en": "What should be the core outcome: meaning or purchasing behaviour?",
                    "zh": "核心结果应是意义，还是购买行为？",
                },
                "why_it_matters": {
                    "en": "The preferred outcome changes the optimal method and makes one explanation appear stronger.",
                    "zh": "选择不同结果会改变最佳研究方法，也会让某种解释显得更强。",
                },
                "positions": [
                    {
                        "label": {
                            "en": "Trace material flows and outcomes",
                            "zh": "追踪物质流向与结果",
                        },
                        "expert_ids": ["media-methods", "auditor", "critic"],
                        "claim": {
                            "en": "The question cannot be answered defensibly without linking exposure to purchase-relevant behaviour.",
                            "zh": "若不把内容接触与购买相关行为连接，就无法稳健回答该问题。",
                        },
                        "basis": {
                            "en": "Falsifiability and measurement.",
                            "zh": "可证伪性与测量要求。",
                        },
                    },
                    {
                        "label": {
                            "en": "Interpret the meaning of critique",
                            "zh": "诠释批判的文化意义",
                        },
                        "expert_ids": ["digital-cultures", "critical-political-economy", "outsider"],
                        "claim": {
                            "en": "Whether critique makes restraint legible and reshapes permitted identities is itself a consequential political outcome.",
                            "zh": "批判是否让克制可见、重塑被允许的身份，本身就是有后果的政治结果。",
                        },
                        "basis": {
                            "en": "Cultural and normative theory.",
                            "zh": "文化与规范理论。",
                        },
                    },
                ],
                "could_resolve_by": {
                    "en": "State the project's primary outcome before data collection; report the other as complementary.",
                    "zh": "在收集数据前确定主要结果，把另一维度作为互补证据报告。",
                },
            },
        ],
        "minority_opinions": [
            {
                "title": {
                    "en": "The real object of critique may be product-centred identity, not quantity.",
                    "zh": "真正受批判的可能是以商品为中心的身份，而非购买数量。",
                },
                "expert_ids": ["outsider", "digital-cultures"],
                "position": {
                    "en": "Even a low-spend 'critical shopper' identity can keep consumption as the language of selfhood.",
                    "zh": "即使“理性消费者”花得更少，只要仍用商品作为自我语言，消费主义关系就未根本改变。",
                },
                "why_retained": {
                    "en": "It predicts that a symbolic critique may coexist with reduced spending; it is not captured by a yes/no consumerism score.",
                    "zh": "它预判象征批判可能与支出下降并存，无法用单一的“是不是消费主义”分数捕捉。",
                },
            },
            {
                "title": {
                    "en": "Low-income audiences may experience anti-haul as exclusion or relief.",
                    "zh": "低收入受众对反囤货内容的体验可能是排斥，也可能是解脱。",
                },
                "expert_ids": ["outsider", "critic"],
                "position": {
                    "en": "Studies dominated by high-spending beauty consumers may mistake class-specific norms for a general cultural shift.",
                    "zh": "若研究只覆盖高消费美妆受众，可能把阶层特有规范误当成普遍文化转变。",
                },
                "why_retained": {
                    "en": "It exposes a stakeholder and inequality question missing from the prompt and first-round answers.",
                    "zh": "它揭示了题目和首轮回答遗漏的利益相关者与不平等问题。",
                },
            },
        ],
        "overlooked_alternatives": [
            {
                "title": {
                    "en": "Repair, sharing and project-use practices",
                    "zh": "维修、共享与“项目使用”实践",
                },
                "description": {
                    "en": "Test outcomes that bypass product selection rather than merely changing which product is chosen.",
                    "zh": "检验绕过商品选择的替代结果，而不只是更换被选中的商品。",
                },
                "proposed_by": ["explorer", "outsider"],
            },
            {
                "title": {
                    "en": "Unequal audience for 'affordable' substitution",
                    "zh": "“可负担平替”的受众不平等",
                },
                "description": {
                    "en": "Analyse who can afford time for repair, access dupes or bear the risk of experimental products.",
                    "zh": "分析谁有时间为维修买单、能买到平替，或能承担试用产品风险。",
                },
                "proposed_by": ["outsider", "critical-political-economy"],
            },
            {
                "title": {
                    "en": "Cross-genre historical comparison",
                    "zh": "跨类型历史比较",
                },
                "description": {
                    "en": "Compare de-influencing with anti-hauls, project-panning and older frugality advice to test novelty claims.",
                    "zh": "与反囤货、项目使用计划及早期节俭建议比较，检验“新类型”主张。",
                },
                "proposed_by": ["explorer", "digital-cultures"],
            },
        ],
        "bias_analysis": [
            {
                "en": "Possible anchoring and confirmation bias: the either/or wording encourages supporting the critique or cynical reproduction frame. Rival hypotheses and a three-outcome design partially counter this.",
                "zh": "可能存在锚定与确认偏误：二元措辞容易导向支持批判或犬儒式再生产框架。竞争假设与三结果设计构成部分反制。",
            },
            {
                "en": "Possible sycophancy: a balanced 'both' answer may feel satisfying regardless of evidence. The report explicitly separates a conceptual answer from an empirical finding.",
                "zh": "可能存在迎合：无论证据如何，“两者兼有”的平衡回答都容易让人满意。报告明确区分概念回答与经验结论。",
            },
            {
                "en": "Groupthink and false consensus were not observed; minority audience-agency and inequality views remain. Over-personalisation was not observed in independent review, and automation bias is unassessable before human use.",
                "zh": "未观察到群体思维或虚假共识；关于受众能动性与不平等的少数派观点得到保留。独立评审未发现过度个性化；人类使用前的自动化偏误无法评估。",
            },
        ],
        "evidence_and_limitations": {
            "verified_facts": [
                {
                    "en": "The user asks whether beauty de-influencing on TikTok challenges or reproduces consumerism through alternative recommendations.",
                    "zh": "用户询问 TikTok 美妆 de-influencing 是否通过替代推荐挑战或再生产消费主义。",
                },
                {
                    "en": "No external retrieval was performed in this run.",
                    "zh": "本次运行未执行外部检索。",
                },
            ],
            "unverified_claims": [
                {
                    "en": "Prevalence of alternative product links, affiliate relations and non-purchase practices.",
                    "zh": "替代商品链接、联盟关系与非购买实践的流行率。",
                },
                {
                    "en": "Whether exposure changes purchasing, regret or waste in aggregate.",
                    "zh": "内容接触是否总体改变购买、后悔或浪费。",
                },
                {
                    "en": "Historical continuity with anti-haul and frugality genres.",
                    "zh": "与反囤货及节俭内容类型的历史连续性。",
                },
            ],
            "inferences": [
                {
                    "en": "Platform recommendation pathways can separate anti-consumption rhetoric from commercial outcomes.",
                    "zh": "平台推荐路径可使反消费话语与商业结果彼此分离。",
                },
                {
                    "en": "Moral restraint can become a credibility asset under commercial visibility conditions.",
                    "zh": "在商业可见度条件下，道德克制可以成为可信度资产。",
                },
            ],
            "value_judgements": [
                {
                    "en": "Reflective decision-making and reduced waste are ethically relevant outcomes.",
                    "zh": "反思性决策与减少浪费是相关的伦理结果。",
                },
                {
                    "en": "Consumerism is more than the quantity purchased; it organises identity, status and participation.",
                    "zh": "消费主义不只是购买数量，而是组织身份、地位与参与。",
                },
            ],
            "limitations": [
                {
                    "en": "No named theory, study or citation is asserted as verified; sources must be retrieved before use in coursework.",
                    "zh": "没有把任何具名理论、研究或引用当作已核实来源；用于课程前必须实际检索文献。",
                },
                {
                    "en": "The proposed sample sizes are illustrative and require power analysis and ethics review.",
                    "zh": "拟定样本量仅作示意，仍需统计功效分析与伦理审查。",
                },
                {
                    "en": "Demo presets are simulated and not evidence about real TikTok content.",
                    "zh": "Demo 预设为模拟内容，不是关于真实 TikTok 内容的证据。",
                },
            ],
        },
        "recommended_actions": [
            {
                "title": {
                    "en": "Write operational definitions and two rival hypotheses",
                    "zh": "写出操作化定义与两个竞争假设",
                },
                "description": {
                    "en": "Define challenge as observable change in purchase intention/practice, and reproduction as renewed purchase via substitution or commercial transfer.",
                    "zh": "把挑战定义为购买意向/实践的可观察变化，把再生产定义为通过替代或商业转移重新实现购买。",
                },
                "priority": "now",
                "tradeoff": {
                    "en": "Narrows the question, but prevents 'everything counts' conclusions.",
                    "zh": "会收窄问题，但能避免“什么都能算”的结论。",
                },
            },
            {
                "title": {
                    "en": "Run the two-study content and audience design",
                    "zh": "执行内容研究与受众研究双设计",
                },
                "description": {
                    "en": "Code bounded TikTok beauty videos, then collect consented pre/post purchase diaries measuring no-purchase, delay, substitution and repair.",
                    "zh": "对限定 TikTok 美妆视频编码，再用知情同意的前后测购买日记测量不买、延迟、替代与维修。",
                },
                "priority": "now",
                "tradeoff": {
                    "en": "Higher time and ethics burden, but produces evidence directly answering the question.",
                    "zh": "时间与伦理审查负担较高，但能直接产出回答问题的证据。",
                },
            },
            {
                "title": {
                    "en": "Audit commercial disclosure and non-purchase cues",
                    "zh": "审计商业披露与非购买线索",
                },
                "description": {
                    "en": "Record whether videos link replacements, disclose affiliate/sponsorship and explicitly model not buying or repairing.",
                    "zh": "记录视频是否链接替代品、披露联盟/赞助关系，并明确示范不买或维修。",
                },
                "priority": "next",
                "tradeoff": {
                    "en": "Coding rules need refinement and reliability testing.",
                    "zh": "编码规则需要迭代与信度测试。",
                },
            },
            {
                "title": {
                    "en": "Include affordability and non-dominant audiences",
                    "zh": "纳入可负担性与非主流受众",
                },
                "description": {
                    "en": "Over-sample lower-spend and non-beauty-community participants and test whether anti-haul advice feels inclusive or exclusionary.",
                    "zh": "增加低支出与非美妆社群参与者样本，检验反囤货建议是包容还是排斥。",
                },
                "priority": "explore",
                "tradeoff": {
                    "en": "Increases recruitment complexity but addresses a major generalisation risk.",
                    "zh": "增加招募复杂度，但能回应重要的推广性风险。",
                },
            },
        ],
        "what_could_change_conclusion": [
            {
                "en": "If audiences show substantial increases in no-purchase and repair without compensating substitution, the challenge thesis gains stronger empirical support.",
                "zh": "若受众显著增加不买与维修，且没有补偿性替代购买，挑战论将获得更强经验支持。",
            },
            {
                "en": "If videos with commercial disclosures produce replacement links and higher category spend, the reproduction thesis becomes more convincing.",
                "zh": "若含商业披露的视频产生替代链接并提高同类支出，再生产论会更有说服力。",
            },
            {
                "en": "If effects do not differ by commercial incentive or creator type, the political-economy mechanism is weakened.",
                "zh": "若效果不随商业激励或创作者类型变化，政治经济学机制将受到削弱。",
            },
            {
                "en": "If audience interpretations are strongly ironic or entertainment-oriented, both discourse and purchase-intention hypotheses need revision.",
                "zh": "若受众主要反讽或娱乐化解读，话语与购买意向两种假设都需修正。",
            },
        ],
        "unresolved_questions": [
            {
                "en": "Which outcome—meaning, intention, purchase or waste—is primary?",
                "zh": "意义、意向、购买还是浪费，哪一项是主要结果？",
            },
            {
                "en": "Which region, language and date range define the TikTok sample?",
                "zh": "TikTok 样本限定在哪一地区、语言与日期范围？",
            },
            {
                "en": "How will affiliate links and sponsored placements be detected consistently?",
                "zh": "如何一致地识别联盟链接与赞助投放？",
            },
            {
                "en": "Whose voices are missing if researchers sample only high-spending beauty audiences?",
                "zh": "若只抽样高消费美妆受众，会遗漏哪些人的声音？",
            },
        ],
        "personalisation": personalisation,
        "decision_record": [
            {
                "en": "Reframed an either/or wording into competing mechanisms, missing outcomes and evidence limits.",
                "zh": "把二元措辞重构为竞争机制、缺失结果与证据边界。",
            },
            {
                "en": "Ran independent cultural, platform-method and political-economy analyses without stored personal history.",
                "zh": "在未读取已存个人历史的情况下，独立执行文化、平台方法与政治经济学分析。",
            },
            {
                "en": "Completed eight anonymous reviews; material challenges concerned falsifiability, commercial incentives and audience agency.",
                "zh": "完成 8 条匿名评审；实质挑战集中在可证伪性、商业激励与受众能动性。",
            },
            {
                "en": "Ran one supplemental round to produce a two-study design and evidence provenance checklist.",
                "zh": "执行 1 轮补充评估，产出双研究设计与证据来源清单。",
            },
            {
                "en": "Presented an objective synthesis before applying the disclosed platform-research lens; retained all five framings.",
                "zh": "先呈现客观综合，再应用披露的平台研究取向；保留全部五种框架。",
            },
        ],
    }

    model_comparison = [
        {
            "id": "academic-demo-analyst-a",
            "label": {
                "en": "Demo Analyst A — critical synthesis",
                "zh": "Demo 分析样本 A — 批判综合",
            },
            "provider": "demo",
            "model": "simulated-a",
            "role_basis": {
                "en": "Preset simulated response; not a real model call.",
                "zh": "预设模拟回答，不是真实模型调用。",
            },
            "response_time_ms": 490,
            "raw_summary": {
                "en": "Argues that de-influencing is both and prefers the reproduction thesis when moralised thrift and replacement links renew commodity-based identity.",
                "zh": "主张 de-influencing 同时具有两面，并在道德化节俭与替代链接更新商品身份时更偏向再生产论。",
            },
            "coverage": [
                {
                    "en": "Political economy",
                    "zh": "政治经济学",
                },
                {
                    "en": "Cultural meaning",
                    "zh": "文化意义",
                },
            ],
            "main_claims": [
                {
                    "en": "Critique becomes commercial credibility when restraint is sold as a better way to consume.",
                    "zh": "当克制被包装成更好的消费方式时，批判会成为商业可信度。",
                }
            ],
            "evidence_note": {
                "en": "Conceptual critique; no empirical sample.",
                "zh": "概念批判；无经验样本。",
            },
            "omissions": [
                {
                    "en": "Platform variation and audience agency.",
                    "zh": "平台差异与受众能动性。",
                }
            ],
            "is_demo": True,
        },
        {
            "id": "academic-demo-analyst-b",
            "label": {
                "en": "Demo Analyst B — platform effects",
                "zh": "Demo 分析样本 B — 平台效应",
            },
            "provider": "demo",
            "model": "simulated-b",
            "role_basis": {
                "en": "Preset simulated response; not a real model call.",
                "zh": "预设模拟回答，不是真实模型调用。",
            },
            "response_time_ms": 570,
            "raw_summary": {
                "en": "Treats the question as an empirical design problem and proposes measuring no-purchase, delayed purchase and substitution across content and audiences.",
                "zh": "把问题视为经验设计问题，建议跨内容与受众测量不买、延迟购买和替代。",
            },
            "coverage": [
                {
                    "en": "Causal design",
                    "zh": "因果设计",
                },
                {
                    "en": "Platform affordances",
                    "zh": "平台可供性",
                },
            ],
            "main_claims": [
                {
                    "en": "Recommendation pathways can monetise anti-consumption attention.",
                    "zh": "推荐路径可以将反消费注意力变现。",
                }
            ],
            "evidence_note": {
                "en": "Mechanism inference; requires interface capture.",
                "zh": "机制推论；需要界面抓取。",
            },
            "omissions": [
                {
                    "en": "Normative meaning of critical consumer culture.",
                    "zh": "批判消费文化的规范意义。",
                }
            ],
            "is_demo": True,
        },
        {
            "id": "academic-demo-analyst-c",
            "label": {
                "en": "Demo Analyst C — audience agency",
                "zh": "Demo 分析样本 C — 受众能动",
            },
            "provider": "demo",
            "model": "simulated-c",
            "role_basis": {
                "en": "Preset simulated response; not a real model call.",
                "zh": "预设模拟回答，不是真实模型调用。",
            },
            "response_time_ms": 510,
            "raw_summary": {
                "en": "Emphasises that viewers may use anti-hauls to refuse purchases, mock commercial norms or repair the unequal burden of beauty experimentation.",
                "zh": "强调观众可利用反囤货内容拒绝购买、嘲讽商业规范，或反思美妆试验的不平等负担。",
            },
            "coverage": [
                {
                    "en": "Audience interpretation",
                    "zh": "受众诠释",
                },
                {
                    "en": "Inequality",
                    "zh": "不平等",
                },
            ],
            "main_claims": [
                {
                    "en": "Permission to refrain can matter independently of aggregate spending.",
                    "zh": "“可以不买”的许可本身具有独立意义，不能只看总体支出。",
                }
            ],
            "evidence_note": {
                "en": "Interpretive hypothesis; needs participant research.",
                "zh": "诠释性假设；需要受众研究。",
            },
            "omissions": [
                {
                    "en": "Creator labour and platform monetisation.",
                    "zh": "创作者劳动与平台变现。",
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
                "en": "The user asks a binary evaluative research question about whether a TikTok beauty genre challenges or reproduces consumerism through alternative recommendations.",
                "zh": "用户提出一个二元评价性研究问题：TikTok 美妆类型是否通过替代推荐挑战或再生产消费主义。",
            },
            "task_type": "Critical research synthesis / conceptual question",
            "domain": "Digital Cultures & Media Studies",
            "complexity": "high",
            "goals": [
                {
                    "en": "Evaluate both challenge and reproduction mechanisms",
                    "zh": "评估“挑战”与“再生产”两种机制",
                },
                {
                    "en": "Turn the either/or question into defensible concepts and research tests",
                    "zh": "把二元问题转化为可辩护的概念与研究检验",
                },
            ],
            "explicit_requirements": [
                {
                    "en": "Focus on beauty de-influencing on TikTok",
                    "zh": "聚焦 TikTok 美妆 de-influencing",
                },
                {
                    "en": "Consider alternative product recommendations",
                    "zh": "考虑替代商品推荐的作用",
                },
            ],
            "hard_constraints": [],
            "soft_preferences": [],
            "hidden_assumptions": [
                {
                    "en": "Challenge and reproduction are mutually exclusive opposites.",
                    "zh": "挑战与再生产是互相排斥的对立面。",
                },
                {
                    "en": "Recommendations reveal the practice's consumerist effect.",
                    "zh": "推荐行为足以揭示实践的消费主义效果。",
                },
            ],
            "missing_information": [
                {
                    "en": "Definition of de-influencing and consumerism",
                    "zh": "de-influencing 与消费主义的定义",
                },
                {
                    "en": "Platform region, time period and content sample",
                    "zh": "平台地区、时间段与内容样本",
                },
                {
                    "en": "Whether outcome is discourse, intention, purchase or waste",
                    "zh": "结果关注话语、意向、购买还是浪费",
                },
                {
                    "en": "Audience groups and creator commercial arrangements",
                    "zh": "受众群体与创作者商业安排",
                },
            ],
            "evaluation_criteria": [
                {
                    "en": "Conceptual precision",
                    "zh": "概念精确度",
                },
                {
                    "en": "Mechanism and counter-mechanism strength",
                    "zh": "机制与反机制的解释力",
                },
                {
                    "en": "Empirical testability",
                    "zh": "经验可检验性",
                },
                {
                    "en": "Attention to audience agency",
                    "zh": "对受众能动性的关注",
                },
                {
                    "en": "Evidence transparency",
                    "zh": "证据透明度",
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

