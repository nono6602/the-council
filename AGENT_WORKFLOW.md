# Agent Workflow / 多智能体工作流程

THE COUNCIL 的“自主性”被明确限定在七阶段、0–2 轮补充预算、调用/Token/费用/时间上限与可中止流程内。系统展示**可审查的问题解释、选角理由、证据类型、文本依据与决策记录**，不要求或展示模型隐藏 chain-of-thought。

**中文边界**：专家全部是 AI 模拟专业角色；Demo 是预设模拟；当前没有外部检索、网页浏览、工具执行、跨会话长期记忆或开放式自循环。

## 1. Course theory mapping / 课程理论映射

| 关键词 | 当前实现 | 对应阶段 / 位置 | 明确边界 |
|---|---|---|---|
| **AI Agent** | 每个席位有目标、职责、独立上下文、结构化输出、状态与可追溯关系 | Stage 2–7；`Expert` / `ExpertFinding` | 模拟专业角色，不是真人 |
| **Autonomy** | Chair 在预算内选择补充、加专家、请求澄清、向用户提问或停止 | Stage 6；`AdaptiveDecision` / `stop_record` | 有界自主，不是无休止运行 |
| **Reactivity** | 对任务、发现、评审 flags、证据缺口、预算、Provider 错误和用户动作作响应 | 全流程事件与动作 | 轮询运行，不是常驻自主进程 |
| **Proactivity** | Explorer 主动寻找遗漏；Chair 主动识别分歧/弱证据并请求补充 | Stage 0/4/6；`what_missing` / `adaptive_decisions` | 仅在指定阶段和授权预算内发生 |
| **Social Ability** | 匿名交叉评审、不同角色协作、Chair 整理争议与综合 | Stage 4–7；`cross_reviews` / `relations` | 4 位常驻评审轮转抽样，非所有专家两两互评 |
| **Delegation** | 动态选角、Provider/模型分配、有界 fallback | Stage 2–3；`ProviderRegistry` / `model_calls` | 失败可见，不用其他输出冒充 |
| **Collaboration** | 独立起草 → 匿名质询 → 偏见审计 → 自适应补充 → 综合 | Stage 3–7 | 不通过多数票或平均化消解分歧 |
| **Human Agency** | 逐次 `use_saved_context` 授权、显式保存、个性化控制、Compare Models、保留少数派与反证条件 | Home / Preferences / History / Report | 系统不替用户作最终决定 |
| **Agentic Loop** | **Plan**（解释+组队）→ **Research**（分析当前输入与证据条件）→ **Draft & Criticize**（独立盲评+匿名评审+审计）→ **Refine**（补充与综合） | 七阶段主循环 | 这里的 Research 没有外部检索；无工具执行、长期记忆或开放式自循环 |

**EN** — The course-theory labels are used analytically, not as claims of general intelligence. The workflow is a bounded, structured multi-agent decision-support loop with explicit human control and truthfulness constraints.

## Stage 0 — Permanent review roles / 常驻评审角色

这些角色拥有不同的目标函数、输入范围与输出约束，不是只换名字的重复 prompt：

| Role | Objective | Distinct behaviour | 边界 |
|---|---|---|---|
| **Explorer / 探索者** | 扩大可能性空间 | 跨领域替代方案、组合式设计、忽略假设 | 不是“随便加想法”，需给依据与不确定性 |
| **Critic / 质疑者** | 压力测试 | 最强反证、逻辑漏洞、失败模式与反例 | 不能为唱反调制造虚假分歧 |
| **Auditor / 证据审计员** | 约束认识论 | 分类事实/未核实/推论/价值判断；检查来源缺口 | 无外部检索时必须说明无法核验 |
| **Outsider / 局外观察者** | 反锚定 | 隔离所有用户历史、个人背景与既有立场 | 只获得当前任务与共同标准 |
| **Chair / 主席** | 程序与综合 | 判断是否补充、整理争议、保留少数派并综合 | 不投票、不参加第一轮盲评池 |

## Stage 1 — Task Interpretation / 问题解释

**Inputs**：当前问题、显式要求、适用模式下的本次授权背景、硬约束与评价标准；Objective First 的解释阶段只告知“已授权但被扣留”，不把档案内容本身送给模型。  
**Outputs**：任务类型、领域、复杂度、目标、显式要求、硬约束、软偏好、隐含假设、缺失信息与评价标准。

**中文**：系统先解释任务，再决定需要哪些专业视角；缺失信息保持缺失，不擅自补全用户意图。旧历史偏好不会因“系统记得”而自动进入本次运行。

**Autonomy**：模型可自主识别领域与知识缺口，但该阶段不调用外部搜索，也不扩展用户未授权的事实来源。

## Stage 2 — Dynamic Expert Assembly / 动态组队

系统把动态领域专家与五位常驻角色组合成议会；默认结构为：

- 3 位领域专家：随职业、媒体文化、AI/HCI、公共政策、教育、健康、创意、技术架构等任务变化；
- Explorer、Critic、Auditor、Outsider、Chair：跨任务保留不同批判职责。

**Recorded fields**：Name、professional role、expertise、assigned/requested model、evaluation objectives、status、selection reason、context received、findings、evidence、uncertainties 与 recommendations。

用户可新增、删除或修改专家职责与模型分配；Chair 不可删除，至少保留 3 席。编辑只影响后续调用或重审，不伪装为修改已经发生的调用。

**Reactivity / Delegation**：多模型模式下，各席位可分配到不同真实端点；模型比较另发相同任务与标准的标准化 probe，减少角色差异对模型比较的干扰。

## Stage 3 — Independent Blind Review / 独立盲评

**Isolation rules / 隔离规则**

- 默认 7 位非主席角色并行执行第一轮；每位使用独立 system/user prompt 与独立 Provider 调用；
- 第一轮不读取其他专家回答；Chair 不进入非主席盲评池；
- 默认不提供任何历史偏好；仅当 `use_saved_context=true` 且模式为 `personalised` / `challenge_me`（或 Objective First 的排序层）时，按授权范围注入；
- 每个角色的 prompt payload 独立构造，不共享可变对话上下文；
- Demo 模式按统一模板依次展示，但始终标记为模拟。

**Required structured output**

```text
summary
key_points[]
evidence[] {type, claim, basis, source_label?, verification_status, anchor?}
uncertainties[]
recommendations[]
assumptions[]
```

**Evidence rule / 证据规则**

- 内部 anchor 结构固定为 `{source_type, source_id, locator}`；公开匿名评审载荷只保留 `source_type / locator`；
- 当前运行时可信来源集合仅含 `("user_input", "current_prompt")`；没有可信来源或锚点的 `verified_fact` 必须降级为未核实，不把模型自报当事实证明；
- 无外部检索时，系统不能确认外部统计、文献或新闻；报告必须标明未核实；
- 模型返回的推论与价值判断保持各自标签。

**Failure behavior**：单席失败记录为 `error` 与 `model_calls[].error`，不会被其他模型内容替代；其他成功席位继续。fallback 成功时该席位保留 `complete`、实际模型与 `fallback_from`，但会话因降级标为 `partial`；全部独立席位失败才标为 `failed`。

## Stage 4 — Anonymous Cross Review / 匿名交叉评审

### Two-layer anonymity / 双层隔离

1. **`public_review_artifact`**：数组条目含 `artifact_id`、`round`、`created_at`、`anonymous_id`、`order`、`response`；`order` 为随机化后的展示序号，`response` 移除姓名、角色、Provider、模型与调用元数据，证据 anchor 仅保留 `source_type / locator`。  
2. **`_private_identity_map`**：服务端私有 alias → expert 映射（含 `seat`、真实身份、Provider/Model 与 fallback）；普通 `public_session_view` 递归剔除 `_` 前缀字段。  
3. 评审完成后，服务端内部把匿名目标映射回 expert ID，写入 `cross_reviews` 与 `relations`；当普通响应仍处于 `queued / running / failed` 时，`public_session_view` 移除 `identity_reveal`，遮蔽评审者/目标、关系端点、`provider_summary`、`model_comparison`（Manual 粘贴项除外）、`model_calls`、事件/错误以及专家 `requested_* / actual_* / fallback_from / model_calls`，终态 `complete / partial` 才返回实际 ID。`experts[].assigned_provider / assigned_model` 按设计保留，Manual 的 `manual` 与平台标签也保留，所以不能宣称运行中绝对零品牌暴露。  
4. 只有在用户显式调用 **Compare Models**（`GET /api/sessions/{id}/compare-models`）或终态揭示时返回身份映射；最终 Report 另附 `identity_reveal` 说明揭示时间、原因与映射。端点本身不检查终态，运行中显式调用可返回解盲结果，但后续普通轮询仍保持遮罩；UI 将其作为显式复盘动作。

### Who reviews and what they inspect / 评审范围

- Explorer、Critic、Auditor、Outsider 四位常驻评审参与轮转；每位最多看 2 份匿名回答并避开自己；
- 顺序随机化，降低位置与品牌锚定；
- 检查 missing alternatives、unsupported claims、logical inconsistencies、contradictions、weak evidence、incorrect assumptions、excessive agreement、over-personalisation；
- 输出 `stance`（support / qualified_support / challenge）、摘要、文本目标与结构化 flags；
- 前端只画服务端真实写入的 `relations`，连接线不是装饰动画。

**Boundary**：抽样交叉评审不是所有专家 N×N 互评；单次随机化不能替代正式研究的跨运行随机化与盲评。

## Stage 5 — Bias and Blind Spot Audit / 偏见与盲点审查

固定检查八类模式：

1. Sycophancy / 迎合倾向
2. Confirmation bias / 确认偏误
3. Anchoring bias / 锚定效应
4. Over-personalisation / 过度个性化
5. Premature closure / 过早收敛
6. Groupthink / 群体思维
7. Automation bias / 自动化偏误
8. False consensus / 虚假共识

每项返回 `assessment`（`likely | possible | not_observed | insufficient_evidence`）、文本依据、解释与不确定性。证据不足时保留 `insufficient_evidence`；**不得生成没有依据的精确偏见百分比**。该审计本身由模型完成，可能漏报或误报，不能替代人类评审。

## Stage 6 — Adaptive Re-evaluation / 自适应补充评估

Chair 读取独立发现、匿名评审、偏见审计、当前轮次与预算，选择：

- `continue`：要求特定角色补充分析；
- `add_expert`：针对知识缺口加入新角色；
- `request_followup`：请求澄清或反证；
- `ask_user`：向用户提出会改变结论的必要问题；
- `finish`：结束并保留未解决分歧。

**Bounded autonomy / 有界自主**

- 默认最多 2 轮，用户可设 0–2；可选预算限制 `max_llm_calls`、`max_total_tokens`、`max_estimated_cost_usd`、`max_wall_seconds`；
- 重复请求被检测/去重，`stop_record` 记录 `reason`、`round`、`duplicate_requests`、`evidence_gain`、`terminated_at`；
- 当证据增益不足、预算耗尽或缺口只能由外部事实/用户回答补足时，Chair 应停止，不制造重复内容；
- 补充调用会读取既有发现/评审摘要，**不是重新回到 Stage 3 盲评**；
- Manual real 模式跳过执行式补充轮，仅保留固定回答的评审与综合。

**Proactivity** 的边界即在于此：主动请求补充是允许的，但始终受预算与必要性约束，不能无限自治。

## Stage 7 — Final Synthesis / 综合报告

Chair 综合独立发现、匿名评审、偏见审计、补充轮与授权偏好，**不采用多数票**：

- 共识只写在有共同依据之处；
- 分歧保留为不同立场、依据、影响与可解决条件；
- **少数派硬规则**：有依据的少数派观点与未解决分歧应保留并说明理由，不能因多数同意而删除或伪装为虚假共识；
- 列出 overlooked alternatives、evidence & limitations、recommended actions、unresolved questions 与 what could change the conclusion；
- 区分 verified facts、unverified claims、inferences、value judgements；
- 给出简明 decision record 与过程依据，不展示隐藏内部思维链；
- 最终 `identity_reveal` 标明 alias 映射、Fallback 来源与揭示原因。

### Objective First retention / 客观优先保留核对

1. 冻结 `objective_candidate_set` 与 `baseline_option_ids` / `baseline_hash`；
2. 在客观结论形成后，才使用本次明确授权的偏好进行独立排序；
3. 程序核对 `after_option_ids`、`set_equal`、`after_hash`；
4. 如果排序结果遗漏基线项，按 `restored_option_ids` 恢复；无法解释的项记入 `removed_unknown_ids`；
5. 记录 `verified_preserved_count / total` 与 Before/After 变化原因。  

偏好可以改变名次，不能删除初始合理选项；程序校验失败不能被文案掩盖。

## Special actions / 特殊交互动作

| Action | Actual orchestration behaviour | 不夸大的边界 |
|---|---|---|
| **What am I missing?** | Explorer 主导追加遗漏评估，写入 `special_rounds` | 不自动重写全部原报告章节 |
| **Challenge the Consensus** | Critic 针对当前主流摘要追加反证与关系记录 | 不篡改原先独立发现 |
| **Ask another Expert** | 新增专家并按其隔离职责评估、建立关系；真实 Provider 同样要求有效连通性收据 | 只作用于新调用，不改过去输出 |
| **Remove my Bias** | 创建新的 `zero_context` 子会话，`base_session_id` 追溯母报告 | 原报告不被覆盖 |
| **Follow-up** | 针对专家/团队追加提问，写入 `special_rounds` | 不是静默改写结论 |
| **Reopen discussion** | 携带用户新信息追加 `special_rounds`、`report.reopened_updates` 与 `decision_record` | 保留原事件与原因，不伪装旧结果已改变或重写全部报告章节 |
| **Compare Models** | 显式 `compare_models` 端点解盲并返回原始回答/覆盖/证据/遗漏 | 运行中默认不暴露私有映射 |
| **Manual Rating** | 用户 1–5 评分写入对应模型/人工评分字段 | 不冒充算法客观评分 |

## Error and failure handling / 错误与失败处理

```text
validated request
   │
   ├─ provider not configured ─▶ 503; no fake answer
   ├─ timeout / 429 / 5xx ─▶ bounded retry ─▶ recorded fallback where allowed
   ├─ invalid JSON ─▶ strict repair once ─▶ structured fallback/failure
   ├─ one node fails ─▶ node error + model_call ledger; session may be partial
   └─ all nodes fail ─▶ session failed; no fabricated report
```

- 每个调用记录：`stage`、`requested_provider`、`requested_model`、`actual_provider`、`actual_model`、`status`、`fallback_from`、`latency_ms`、`estimated_cost`、`error`。  
- 专家保留 requested 字段与结构化 `fallback_from`；实际与请求来源可区分。  
- `partial`：存在失败节点、fallback、失败 probe、阶段降级或个人化重排降级时标为 `partial`；fallback 成功的节点仍为 `complete` 并保留 `fallback_from`。仍须明确显示缺口，不可宣称完整共识。全部独立节点失败才标为 `failed`。  
- 认证错误不循环重试；错误消息在持久化前移除疑似密钥。  
- 价格缺失时 `estimated_cost=null`，不猜测；总费用只有在调用成本完整时才汇总。  
- Demo 永不冒充真实 Provider；手动粘贴文本永不冒充自动生成。

## Human control & explainability / 人的控制与可解释性

用户可以查看：

- 本次任务解释与选角理由；
- `use_saved_context` 是否开启、哪些字段实际给了谁（`ContextManifest`）；
- 每个专家的独立发现、证据类型、锚点与不确定性；
- 匿名评审、偏见依据、自适应决定与预算/停止记录；
- Objective First 前后候选集、hash 与恢复核对；
- 模型调用台账、fallback/partial 与身份揭示；
- 最终报告、少数派与反证条件。

系统不展示也不要求隐藏 chain-of-thought；“Decision record” 是公开可审查的过程摘要。  

**Non-capabilities / 当前未实现**：外部检索、网页浏览、代码/工具执行、跨会话长期记忆、开放式自循环、自动验证外部主张、人类独立判断改善的实证结论。
