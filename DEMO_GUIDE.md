# 10-Minute Demo Guide / 十分钟课堂演示脚本

> **Thesis / 主张**：多 AI Agent 是否可能帮助人更独立地思考？演示展示一套可审查的**分歧流程**，而不是证明“Agent 越多越聪明”。  
> **EN** — Demonstrate an auditable disagreement workflow for the question “Can multiple AI agents help humans think more independently?” Do not claim unverified effectiveness.

## Before class / 课前检查（约 2 分钟）

```bash
COUNCIL_NO_BROWSER=1 ./scripts/start.sh
```

- App：<http://127.0.0.1:5173>；API 文档：<http://127.0.0.1:8791/docs>。
- 离线运行逻辑图：直接在 Safari 或 Chrome 打开 `runtime-logic-map.html`，无需联网或服务器。
- 零 API Key 也可完整演示：Home 默认使用 **Demo**，全部内容明确标注为模拟。
- 真实 Provider 默认不会调用；Settings 只显示后端配置与最近测试收据，只有主动点击测试才发 provider 级 `/models` 连通性请求，只有主动选择真实模式才可能产生模型调用费用。
- 若时间紧，提前完成 Case 01 和 Case 02 并点击 **保存本次运行 / Save this run**；未保存运行只留在内存，不会出现在 History。

## 0:00–0:50 — 问题与评分地图 / Frame the problem

1. 展示首页主问题：生成式 AI 越了解用户，越可能因历史对话、偏好与迎合而提前缩小探索范围。  
2. 用一句中文说明系统原则：**独立判断 → 观点多样 → 批判评审 → 人的自主 → 可解释 → 用户授权个性化 → 证据导向决策**。  
3. 现场打开 `runtime-logic-map.html`，切换 1–2 个场景（全景架构、七阶段闭环），指出它是**可点击、可播放轨迹、可导出 SVG/PNG**的真实实现地图，不是装饰图。  
4. 明确两个边界：人物均为 AI 模拟专业角色；Demo 内容为预设模拟，不是真实模型调用。

**Coverage checklist**：Capabilities（核心问题与产品承诺）；Practical utility（为什么不是普通聊天框）。

## 0:50–2:20 — Case 01：职业选择 / Career Decisions

1. 在 Home 点击 **CASE 01 — Career Decisions**：  
   *“I prefer stability, but what career paths should I consider after graduating?”*
2. 保持：
   - 运行模式：**Demo**；
   - 个性化模式：默认 **先客观，后排序 / Objective First**；
   - **附加已保存背景到本次运行**默认关闭；若要展示个性化，再明确开启并说明只影响本次运行；
   - 最大补充轮数：2。
3. 点击 **召开一次议会 / Convene a council**，在 Chamber 观察七阶段：
   - Task Interpretation；
   - Dynamic Expert Assembly；
   - Independent Blind Review；
   - Anonymous Cross Review；
   - Bias & Blind Spot Audit；
   - Adaptive Re-evaluation；
   - Final Synthesis。
4. 说明圆桌：默认 8 席 = 3 位动态领域专家 + Explorer / Critic / Auditor / Outsider / Chair；连线只在真实评审关系产生后出现。点击一位专家，展示角色目标、模型归属、独立发现、证据类型、不确定性和 `ContextManifest`。  
5. 指出 **保存本次运行** 按钮：未保存运行仅在内存；点击保存后才进入 History。

**Speaking point / 讲解点**：Objective First 先冻结候选集，再由程序核对前后集合相等、hash 与恢复项；不是只靠一句“请不要删选项”的提示词。若界面的校验字段显示异常，应如实说明测试失败，不要口头保证。

**Coverage checklist**：Core technology（动态组队 + 上下文隔离）；Technical complexity（并发独立调用与状态机）。

## 2:20–3:30 — 匿名评审、偏见与报告 / Review & personalisation

1. 进入 **Review**，展示：
   - 匿名打乱后的交叉评审及其真实 `stance / flags`；
   - 8 类偏见：sycophancy、confirmation、anchoring、over-personalisation、premature closure、groupthink、automation bias、false consensus；
   - 每项判断带文本依据或明确 `insufficient_evidence`，不显示虚构百分比；
   - Chair 的补充决策、重复请求去重、预算与 `stop_record`。
2. 进入 **Report**，展开：
   - **Before Personalisation / After Personalisation**：哪些排序因偏好改变、为什么、哪些初始选项保留；
   - Areas of Agreement / Disagreement；
   - Minority Opinions 及保留理由；
   - Overlooked Alternatives；
   - Evidence and Limitations；
   - What Could Change the Conclusion。
3. 强调 Objective First 中偏好只影响排序，**不得删除初始合理选项**；系统保留所有选项并解释名称变化。

**Coverage checklist**：Backbone algorithms（偏好隔离、受约束重排、少数派保留）。

## 3:30–4:50 — Case 02：学术研究 / TikTok de-influencing

1. 返回 Home，点击 **CASE 02 — Academic Research**：  
   *“Does beauty de-influencing on TikTok challenge consumerism or reproduce it through alternative product recommendations?”*
2. 运行后直接打开 Report，重点展示不同学科视角如何产生不同解释：平台政治经济、消费文化、创作者劳动与真实感、修辞与批判。  
3. 指向 Evidence and Limitations：
   - `verified_fact`、`unverified_claim`、`inference`、`value_judgement` 被明确区分；
   - 本题没有提供平台数据或文献，因此平台统计与因果结论必须标为未核实；
   - 系统当前**没有外部检索**；内部锚点形状为 `{source_type, source_id, locator}`，当前只信任 `user_input/current_prompt`，公开匿名评审会去掉 `source_id`。模型自报且无可信来源的 `verified_fact` 会被降级，即使有内部锚点仍需要人工核验内容。

**Speaking point / 讲解点**：委员会的价值不是投票得到“唯一标准答案”，而是让定义、反例、证据缺口与解释路径可见。

**Coverage checklist**：Practical utility（传播学问题）；Evidence-based decision making。

## 4:50–6:10 — Case 03：AI 与人的自主性 / 自我批判

1. 返回 Home，运行 **CASE 03 — AI and Human Agency**：  
   *“Does increasingly personalised AI improve or restrict independent human decision-making?”*
2. 在 Report 中停留：
   - Disagreements：选择质量、感知自主与实际行为可能不同；
   - Minority Opinions：少数派为何未被多数意见抹平；
   - Bias Analysis：审查本身也是模型判断，可能漏报或提出合理但错误的担忧；
   - What Could Change the Conclusion：需要什么纵向或用户层面证据。
3. 借此说明系统把批判指向自身：过度个性化、自动化偏差、把流畅误当正确、虚假共识同样可能发生在这个产品里。

**Coverage checklist**：Critical Evaluation；Human Agency；认识论边界。

## 6:10–7:10 — 现场互动与显式控制 / Live interaction

任选 1–2 个动作，避免把流程讲成“万能自动改写”：

- **What am I missing?**：追加遗漏方向评估并记录为 `special_round`；不会自动重写报告所有原有章节。  
- **Challenge the Consensus**：要求反方挑战主流摘要，追加记录与分歧依据。  
- **Ask another expert**：动态加入新角色并按其独立职责评估。  
- **Remove my bias**：创建新的 `zero_context` 子会话，以 `base_session_id` 追溯母会话；不覆盖母报告。  
- **Follow-up**：针对某位专家或团队继续提问，追加到同一档案。  
- **Reopen discussion**：带入新信息追加重新审视记录，保留旧事件与旧报告。  
- **Compare Models**：只有在用户显式调用 `compare-models` 或最终揭示时，才把匿名 alias 与真实专家/模型解除映射；普通运行轮询不返回私有映射并遮罩模型比较/调用/事件来源。诚实的例外是 `experts[].assigned_provider / assigned_model` 仍可见（Manual 保留用户填写的平台标签），因此不要宣称运行态绝对零品牌暴露。

**中文提醒**：这些动作主要产生**追加记录与重审证据**；不要声称它们会自动重写全部综合报告。Manual real 模式跳过独立盲评，粘贴回答视为固定材料，自动补充轮也不是默认执行。

## 7:10–8:05 — 运行逻辑图、Settings 与边界 / Architecture map

1. 切回 `runtime-logic-map.html`：
   - 点击 **七阶段闭环** 并播放轨迹；
   - 点击 **Agent 与上下文**，指出 7 位非主席独立盲评、4 位常驻评审轮转、每人最多 2 份匿名回答、Chair 不投票；
   - 点击 **Provider 与错误**，说明统一 `LLMProvider`、JSON mode、修复、429/5xx/timeout 有限重试、脱敏错误、`fallback_from` 与 `partial`；
   - 点击 **个性化与授权**，指出逐次 `use_saved_context` 默认 false、Objective First 冻结候选集与 hash/restore；
   - 打开 **课程理论映射**，用 20 秒展示关键词—实现—边界。
2. 在应用 Settings 说明：Provider、模型目录、温度支持、价格可用性、最大 Token / 轮数；**连接状态是显式测试收据**，不是页面加载时偷偷联网探测，且测试只验证 provider 目录 `/models` 可达。  
3. 明确未实现：外部浏览/检索、工具执行、跨会话长期记忆、开放式自循环、Anthropic/Gemini 适配器（规划中）；本构建未用真实付费 Key 实测 OpenAI/DeepSeek。

## 8:05–8:50 — 课程理论与核心技术 / Theory and algorithms

按顺序口述：

1. **AI Agent**：有目标、上下文、结构化输出与状态记录。
2. **Autonomy**：在 0–2 轮与预算内选择补充、加专家、提问或停止；不无界运行。
3. **Reactivity**：响应实时任务、错误、评审 flags、预算与用户动作。
4. **Proactivity**：Chair 主动识别证据缺口并请求补充，Explorer 主动寻找遗漏。
5. **Social Ability**：匿名交叉评审、专家协作与 Chair 协调。
6. **Delegation**：动态选角、模型路由、有界 fallback，但失败节点可见。
7. **Collaboration**：独立发现 → 匿名评审 → 偏见审计 → 自适应补充 → 综合。
8. **Human Agency**：显式授权、显式保存、偏好控制、Compare Models、报告不替用户决定。
9. **Agentic Loop**：Plan（Interpret + Assemble）→ Research（隔离分析当前输入与证据条件，不联网检索）→ Draft & Criticize（独立起草 + 匿名质询 + 审计）→ Refine（补充与综合）。

**必须同时说出的边界**：这里所谓 “Research” 只是**分析现有输入与证据条件**，没有网页检索；系统不是开放式自主循环，没有工具执行、长期记忆或跨会话自我修改。

## 8:50–9:35 — Evaluation harness 与 Manual 比较

1. 打开 `EVALUATION.md` 或终端：
   ```bash
   ./scripts/evaluation-smoke.sh
   ```
   说明它固定 12 个任务、5 个条件（B0/B1/M1/M2/H1）、7 项 rubric，自动输出 JSON/Markdown。  
2. 诚实说明：目前运行的是**合成自检**，只证明工具链可运行；`empirical_claim_allowed=false`，不能证明 M2 优于 B0。真实研究需要配置 Provider、两独立盲评者、事实核验表和收据授权，且不预设多 Agent 更好。  
3. 若时间允许快速展示 Manual：粘贴两段来自不同平台的回答，结构词法指标仅作线索；人工评分由人填写。没有真实 Provider 时可明确使用 Demo 辅助；Manual real 不执行独立盲评。

## 9:35–10:00 — Q&A 与收束 / Close

推荐准备回答：

- **“为什么不投票？”** 多数票会抹平合理少数派；报告保留条件、反例与未解决分歧。  
- **“个人偏好会不会操纵结论？”** 默认逐次授权关闭；Objective First 先冻结候选集，再按程序核对集合、hash、恢复项与排序原因。  
- **“与普通单模型相比真的更好吗？”** 尚未证明；Demo 是模拟，真实比较必须用 `EVALUATION.md` 的预注册方法，可能存在成本、延迟与重复。  
- **“模型失败怎么办？”** 失败节点可见，记录 `status`、`fallback_from` 和 `error`；fallback 成功保留实际模型与 `fallback_from`，但会话仍标为 `partial`（同样适用于失败 probe、阶段降级或个人化重排降级）；全部独立节点失败才为 `failed`，绝不伪造回答。  
- **“系统会浏览并核验事实吗？”** 不会；无外部检索，缺来源 `verified_fact` 会降级，仍需人工核验。

收束句：**“THE COUNCIL 不替人决定；它让不同判断、证据缺口与偏好影响都可被检查。”**

## If a real provider fails / 真实 Provider 失败时

- 单节点失败保留为 `error`，其他成功节点保留；若发生 fallback 或失败 probe，则成功 fallback 节点为 `complete` 且会话标为 `partial`，不把其他模型输出填进失败席位。  
- 所有独立节点失败则 `failed`，不生成伪造综合。  
- 认证错误不循环重试；429/5xx/timeout 只做有界重试与有记录 fallback。  
- 课堂优先用 Demo，避免网络、额度与模型版本波动影响演示。

## Enable real providers / 启用真实 Provider

1. `cp .env.example .env`。  
2. 只在本机 `.env` 填入 `OPENAI_API_KEY` / `DEEPSEEK_API_KEY`，重启后端。  
3. 在 Settings 主动点击测试；测试会调用后端 `POST /api/providers/test`（provider 级 `/models` 探测）并显示收据状态、延迟与过期时间，不保证特定模型生成成功。  
4. 回到 Home 主动选择真实模式、投入与预算；费用由你授权触发。  
5. 密钥不进入前端、浏览器存储、SQLite、日志、收据或 Git；缺失价格表时费用显示不可用。

## Reset local data / 重置本地数据

先在 History 确认只删除本项目需要清除的已保存记录，或停止服务后备份并处理 `data/council.db`。不要删除无关项目数据。
