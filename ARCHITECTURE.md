# Architecture / 架构说明

## 1. Design goals / 设计目标

**中文**：系统优先保证**本地所有权、可解释、可失败、显式授权与可扩展**。浏览器只负责交互与呈现；密钥、模型调用、Agent 状态与编排全部在 FastAPI 后端。任何真实调用失败、fallback、部分成功或缺失价格都如实进入结构化记录，Demo 永不伪装为真实模型，多 Agent 也从不预设必然更优。  
**EN** — Optimise for local ownership, inspectability, truthful failure, explicit consent and extension. The browser never holds credentials or controls provider calls; orchestration and structured evidence live in FastAPI.

## 2. Runtime topology / 运行拓扑

```text
React 19 + TypeScript + Vite + Tailwind 4 + Framer Motion  (127.0.0.1:5173)
  ├─ /api/* ── Vite proxy ──▶ FastAPI + Pydantic  (127.0.0.1:8791)
  │                             ├─ CouncilService / asyncio background workflow
  │                             ├─ 7-stage state machine + bounded chair loop
  │                             ├─ Context Firewall + public/private review boundary
  │                             ├─ ProviderRegistry
  │                             │    ├─ DemoEngine (local, simulated)
  │                             │    ├─ OpenAI httpx adapter ── HTTPS
  │                             │    ├─ DeepSeek httpx adapter ── HTTPS
  │                             │    └─ Manual importer (fixed user text; no generation)
  │                             ├─ Normalizers + integrity checks + call ledger
  │                             └─ CouncilStore
  │                                  ├─ in-memory running sessions
  │                                  └─ SQLite WAL, saved sessions + preferences
  └─ bundled CSS/icons; no runtime CDN, analytics or remote fonts
```

**Why this stack / 技术选择理由**

- **FastAPI + Pydantic + asyncio**：I/O 密集型并行模型调用；请求/响应强类型校验；OpenAPI 可审查。
- **React + Vite + TypeScript + Tailwind 4 + Framer Motion**：高密度编辑型界面、路由懒加载、响应式光暗主题与降低动态效果支持。
- **SQLite + JSON payload + WAL**：符合本地单用户产品，保留完整嵌套 Session 便于重开与审计；偏好独立存储。单进程锁足够本地演示，不伪装成多租户数据库。
- **统一 `LLMProvider.generate_json()`**：先实现 OpenAI-compatible 与 DeepSeek；Anthropic / Gemini / 本地模型仍是扩展方向，不能只加一个类就宣称已支持。

## 3. Frontend / 前端

核心页面位于 `src/pages/`：

| Route | Page | Responsibility |
|---|---|---|
| `/` | `HomePage` | 任务输入、Demo 案例、运行模式、四种背景模式、逐次 `use_saved_context` 开关、轮数与预算 |
| `/chamber/:id` | `ChamberPage` | 轮询 Session、七阶段轨、真实关系圆桌、专家抽屉、调用台账、上下文清单、席位编辑、显式保存 |
| `/review/:id` | `ReviewPage` | 匿名交叉评审、8 类偏见、分歧、自适应决策、Compare Models 显式解盲、Manual 评分、特殊动作 |
| `/report/:id` | `ReportPage` | 综合报告、证据分层、少数派、Before/After、身份揭示、Markdown 与打印 |
| `/history` | `HistoryPage` | 仅列显式保存记录；重开、重命名、删除、清空 |
| `/preferences` | `PreferencesPage` | 编辑偏好/背景/约束/优先级/立场与资料级授权 |
| `/settings` | `SettingsPage` | Provider 配置、模型目录、参数、价格可用性与主动连通性测试 |
| `/manual` | `ManualPage` | 粘贴多平台回答、结构比较、人工评分入口与可选自动评审 |

`src/lib/api.ts` 是唯一网络入口。`SessionHeader` 提供显式 **保存本次运行**；未保存运行只留内存，不进入 History。专家圆桌仅把 `session.relations` 映射为 SVG 连线，因此连接线来自真实评审记录，不是装饰。

## 4. Backend modules / 后端模块

```text
server/app/
  main.py            FastAPI routes, CORS, error mapping, export, provider test
  config.py          env settings, model catalogs, optional price tables
  schemas.py         Pydantic request contracts
  providers.py       LLMProvider, OpenAI-compatible adapter, registry, JSON repair/retry
  prompts.py         role- and stage-specific prompts and JSON schemas
  normalizers.py     validated normalization, evidence/types, safe failure objects
  orchestrator.py    CouncilService: async stages, isolation, actions, integrity checks
  manual.py          pasted responses, structural heuristics, Manual sessions
  storage.py         SQLite WAL store and explicit-save history
  export.py          Markdown reconstruction
  demo_data.py       case catalogue + generic Demo fallback
  demo_*.py          three rich simulated case datasets
```

具体函数名以最终源码为准；任何静态文档或架构图若与代码不一致，应以源码与测试更新。

### Request lifecycle / 请求生命周期

1. `POST /api/sessions` 验证 `CreateSessionRequest`，默认 `use_saved_context=false`；只有显式 `true` 且模式允许时，存档资料才进入本次运行。  
2. 运行中 Session 在进程内存中创建并启动受管 `asyncio.Task`，立即返回 `queued` / `running`。  
3. 浏览器轮询 `GET /api/sessions/{id}`；阶段、事件、专家状态、关系、调用台账与预算用量持续更新。  
4. 用户点击保存后，`POST /api/sessions/{id}/save` 才将记录写入本地 SQLite 并设定 `is_saved=true`、`saved_at`。  
5. `GET /api/sessions` 只返回显式保存记录。`DELETE /api/sessions/{id}` 取消任务并删除该条内存/保存记录；`DELETE /api/sessions` 只清空 SQLite 中已保存历史（`{deleted:n}`），不中止正在运行的内存任务。  
6. 运行失败或降级不伪造结果：存在失败节点、已记录 fallback、失败 probe、阶段降级或个人化重排失败时标为 `partial`；所有独立席位失败才标为 `failed`；保存记录若在进程重启时未完成，启动时明确标记失败而非假装继续。

## 5. Data model / 数据模型

规范 TypeScript 形状见 `src/types.ts`，REST 细节见 `API_CONTRACT.md`。核心实体：

- **Session**：问题、模式、状态、阶段、时间、专家、关系、评审、偏见、自适应、报告、保存状态、预算、停止记录与身份揭示。
- **Expert / model_calls**：AI 模拟专业角色、独立发现与上下文；Session 与 Expert 均保留调用台账，每条含 `stage`、`requested_provider`、`requested_model`、`actual_provider`、`actual_model`、`status`、`fallback_from`、`latency_ms`、`estimated_cost`、`error`。
- **EvidenceItem**：`verified_fact | unverified_claim | inference | value_judgement`，内部可选 anchor `{source_type, source_id, locator}`；公开评审载荷只保留其中的 `source_type / locator`。
- **Relation / CrossReview**：真实评审边与匿名映射还原后的评审；用于圆桌与报告。
- **BiasAudit**：8 类定性 finding，每项 assessment、文本依据与 uncertainty。
- **AdaptiveDecision / SupplementalRound**：Chair 的 `continue / add_expert / request_followup / ask_user / finish` 决策与执行结果。
- **ContextManifest**：每个阶段给谁什么、扣留什么、为什么。
- **Report**：Executive Summary、Agreement、Disagreement、Minority、Alternatives、Bias、Evidence & Limitations、Actions、What Could Change；以及 `identity_reveal`。
- **SessionBudget / stop_record**：`limits` 与 `used`；停止原因、轮次、重复请求数、证据增量与终止时间。

## 6. Context isolation & consent / 上下文隔离与授权

每个角色的独立 system/user prompt 只包含当前问题、共同标准、该角色目标与经过授权的上下文。第一轮不读取其他专家回答；Outsider 永远隔离个人背景与历史。

### Four personalisation modes / 四种模式

| Mode | Blind assessment | Post-synthesis / behaviour |
|---|---|---|
| `zero_context` | 仅当前问题与标准 | 不读取存档背景 |
| `objective_first`（默认） | 扣留档案与个人偏好 | 冻结候选集后，仅以授权偏好重排，并逐项解释变化 |
| `personalised` | 仅显式授权且本次附加的字段 | 偏好与背景可参与判断，不由一个模糊“记忆”自动注入 |
| `challenge_me` | 授权背景 + 当前立场作为反证目标 | Critic/Chair 主动寻找相反证据与替代方案 |

### Consent chain / 授权链

1. 用户在 Preferences 编辑档案并可设置 `consent_to_use`；  
2. 每次新运行 `use_saved_context` 默认 `false`，必须由用户在本次任务中显式附加；  
3. `zero_context` 或未授权时拒绝注入，`ContextManifest` 记录 `items_given / items_withheld / reason`；  
4. 运行不追溯修改旧快照；任何个性化差异在报告与图中可审计。  

**EN** — Consent is scoped to a run, not inferred from stored data. Stored profile changes do not rewrite historical runs.

## 7. Objective First integrity / 客观优先的程序化保留

Objective First 不是只靠提示词“请不要删除选项”：

1. 客观阶段形成 `objective_candidate_set`；  
2. 保存 `baseline_option_ids` 与 `baseline_hash`；  
3. 个性化排序后得到 `after_option_ids` 与 `after_hash`；  
4. 编排器计算 `set_equal`、恢复缺失/被丢弃的 baseline 项（`restored_option_ids`），记录无法解释的移除（`removed_unknown_ids`）；  
5. 结果记录 `verified_preserved_count` 与 `total`，报告展示 Before/After 与变化原因。  

若程序核对失败，属于产品错误，必须暴露，不能用漂亮的提示文案掩盖。

## 8. Two-layer anonymity & reveal / 双层匿名与解盲

- **`public_review_artifact`**：数组条目含 `artifact_id`、`round`、`created_at`、`anonymous_id`、`order`、`response`；`order` 是随机化后的展示序号，`response` 不含姓名、角色、Provider、模型或调用元数据，其证据 anchor 已剥离 `source_id`。  
- **`_private_identity_map`**：服务端私有 alias → expert 映射（含 `seat`、身份、Provider/Model 与 fallback）；普通 `public_session_view` 递归剔除所有 `_` 前缀字段。  
- Review 输出后由服务端内部还原目标 expert ID，写入 `cross_reviews` 与 `relations`；在 `queued / running / failed` 的普通响应中，`public_session_view` 会移除 `identity_reveal`，遮蔽评审者/目标、关系端点、`provider_summary`、`model_comparison`（Manual 粘贴项除外）、`model_calls`、事件/错误与专家 `requested_* / actual_* / fallback_from / model_calls`。唯一明确的席位配置例外是 `experts[].assigned_provider / assigned_model`；Manual 的 `manual` 来源和平台标签也保留。因此不能把运行态描述为绝对零品牌暴露。终态 `complete / partial` 才返回实际 ID 与 `identity_reveal`。  
- **`GET /api/sessions/{id}/compare-models`**：用户显式请求才返回 `{session_id, status, revealed_at, identity_map, model_comparison}`；接口本身不要求会话已终态（运行中显式调用可返回解盲结果，但后续普通 GET 仍保持遮罩），UI 将它作为显式复盘动作。  
- **最终 Report**：含 `identity_reveal: {revealed_at, reason, mapping}`，表明最终展示时的身份揭示；不能把“运行中公开了映射”与“最终揭示”混为一谈。  
- 单次随机化减轻品牌锚定，但不能替代正式研究中的多次反事实随机化。

## 9. Provider, connectivity & failure model / Provider、连通性与失败

### Connectivity gate / 连通性门禁

- `GET /api/settings` 只读取配置、模型目录与最近测试收据；真实 Provider 状态为 `unconfigured | untested | connected | failed`，Demo/Manual 为本地 `available_locally`，**不会自动联网探测**。  
- `POST /api/providers/test` 接受 `{provider, model?}`，返回 `{provider, model, scope?: "provider_catalog", status:"connected"|"failed", latency_ms, tested_at, expires_at, error?}`。对真实 Provider 执行的是目录级 `/models` 只读探测并写带 TTL 的 provider 收据（响应含 `scope:"provider_catalog"`）；Demo/Manual 只返回本地连接状态，不带该字段且不联网。  
- 收据按 provider 的当前模型目录生效，不是逐模型生成验证；测试不等于完整生成成功，进入真实任务后仍可能因配额、模型、JSON 或网络失败。

### Reliability path / 可靠性路径

- 请求优先 JSON mode；HTTP 400 拒绝 `response_format` 时一次无 JSON mode 重试；畸形 JSON 触发一次严格修复提示。  
- 429、timeout、transport error 与 5xx 做有界退避重试；401/403 等认证错误不无限重试。  
- 允许 fallback 时记录 `fallback_from`、requested/actual provider/model；`model_calls` 逐条保留成功、失败、延迟与成本。  
- 错误统一脱敏；API Key 不出现在响应、日志或错误中。  
- 单节点失败不被其他模型内容冒充；fallback 成功后该席位仍为 `complete`，同时保留 `fallback_from` 与原始失败调用，并因降级而把会话标为 `partial`。任何失败节点、失败 probe、阶段降级或个人化重排降级也都触发 `partial`。  
- 所有独立端点都失败则 `failed`；Demo 与 Manual 的真实性边界独立标识。

### Budget & stop / 预算与停止

`CreateSessionRequest.budget` 可选限制 `max_llm_calls`、`max_total_tokens`、`max_estimated_cost_usd`、`max_wall_seconds`。运行记录 `limits` / `used`；终止记录 `stop_record: {reason, round, duplicate_requests, evidence_gain, terminated_at}`。自适应补充默认最多 2 轮；重复请求被去重，达到预算或没有证据增益时停止。

## 10. Evidence & minority guardrails / 证据与少数派护栏

- 证据必须带类型；内部事实锚点使用 `{source_type, source_id, locator}`。当前后端可信来源集合仅含 `("user_input", "current_prompt")`。  
- 模型自报 `verified_fact` 但无可信来源/anchor 时降级为未核实；系统不能伪称已做外部核验；公开匿名评审中的 anchor 只保留 `source_type / locator`。  
- 当前没有网页检索、文件抓取或工具执行；`user_prompt` 等内部锚点只表明材料来自用户输入。  
- Report 必须区分 verified facts、unverified claims、inferences、value judgements。  
- 综合不以多数票决定；有依据的少数派保留在 `minority_opinions` 并说明保留理由。  
- 模型审计是定性判断而非人类真值；可评估 `insufficient_evidence`，不输出虚构偏见百分比。

## 11. Storage, security & privacy / 存储、安全与隐私

- `.env` 在 `.gitignore`；仅 `.env.example` 作为模板。  
- API Keys 只在后端 `config.py` 读取，用于 Authorization header，不进入前端、localStorage、SQLite、日志、receipt 或导出。  
- 普通未保存运行只在内存；显式保存后才进入 `sessions` 表，个人档案在 `preferences` 表，均为 JSON payload + WAL。保存的服务端快照可包含 `_private_identity_map` 与服务端恢复/解盲状态以支持后续 Compare Models；该本地 SQLite 文件未加密，普通 API 响应始终剔除私有键。  
- CORS 使用 allow-list；Pydantic 限制字段长度、枚举和数量；无任意文件系统路径或 shell 执行 API。  
- Markdown 导出与历史记录不含密钥；用户仍应自行保护 `data/council.db` 与本地备份。  
- 无遥测、无分析脚本、无远程字体；离线 `runtime-logic-map.html` 可在 `file://` 下完整使用。

## 12. Course theory in the architecture / 课程理论架构映射

| Course concept | Architectural mechanism | Boundary / 边界 |
|---|---|---|
| AI Agent | Role objective + isolated context + typed output + trace | AI-simulated expert roles; not human experts |
| Autonomy | Chair adaptive decisions inside 0–2 rounds and budgets | Bounded, not open-ended self-directed agent |
| Reactivity | Stage events respond to findings, review flags, errors and user actions | Polling lifecycle; no continuous daemon |
| Proactivity | Explorer missing-direction search; Chair gap-triggered follow-up | Explicit stages only |
| Social Ability | Anonymous cross-review, role handoffs and Chair synthesis | Rotating reviewers; not full N×N debate |
| Delegation | Dynamic roles, provider/model routing, bounded fallback | Visible failures; no silent impersonation |
| Collaboration | Independent drafts → critique → audit → supplement → synthesis | No majority vote |
| Human Agency | Per-run consent, explicit save, preferences, Compare Models | User remains decision-maker |
| Agentic Loop | Plan → analyse current material → Draft & Criticize → Refine | No external search, tools, long-term memory or open loop |

**中文边界**：这里的 “Research” 是对已给任务与证据条件的分析，不是外部资料检索；系统没有工具执行器、跨会话长期记忆或开放式自循环。

## 13. Manual comparison boundary / Manual 模式边界

- 用户粘贴的文本是固定输入，系统不声称这些回答由本应用生成。  
- Manual real 跳过独立盲评与执行式补充轮，把回答交给交叉评审、偏见审计与 Chair 综合；缺失的独立发现不会伪造。  
- Manual 结构启发式（词数、标记、覆盖提示）不是事实核验或准确率；人工评分独立记录。  
- 有真实 Provider 时可启动自动交叉评审；无 Key 时只可显式选择 Demo 辅助或人工比较。

## 14. Special actions / 特殊动作边界

- `what_missing`、`challenge_consensus`、`follow_up`、`reopen` 主要追加 `special_rounds` 或重审记录，**不会自动重写所有已有报告章节**。  
- `ask_expert` 新增专家与关系，并在后续调用中生效；不篡改过去调用。  
- `remove_bias` 创建新的 `zero_context` 子会话并由 `base_session_id` 追溯，不覆盖母报告。  
- **Compare Models** 是显式能力/端点（`compare_models` / `GET .../compare-models`），不是改写过往往事的 action。  
- `manual_rating` 写回人工评分字段，不冒充算法判断。

## 15. Trade-offs & extension path / 权衡与扩展路径

| Decision | Benefit | Cost / mitigation |
|---|---|---|
| JSON blob per saved session | Easy audit/reopen/schema evolution | No rich SQL indexing; summary built in process |
| Memory-first + explicit save | User controls history and privacy | Unsaved runs vanish on restart; UI must clearly show draft state |
| SQLite + process lock | Simple local reliability | Single-worker local; not multi-user deployment |
| Polling | Robust, simple, easy browser tests | Slight latency; no server push |
| Demo dataset | Reliable offline classroom flow | Must never count as empirical evidence |
| Model-mediated audit | Surfaces plausible bias | Can miss bias or over-flag; human review still needed |

Extension sequence:

1. Anthropic/Gemini/local `LLMProvider` adapters with explicit capability metadata and tests.  
2. Opt-in retrieval/tool layer with citations, retrieval logs and permission boundaries.  
3. Immutable run/version storage and migrations for long-term personal use.  
4. SSE/WebSocket progress while retaining polling fallback.  
5. Completion of real human evaluation study using `EVALUATION.md`; no unverified superiority claim.  

## 16. Known non-capabilities / 当前明确未实现

- 外部检索、真实网页浏览、实时数据库查询与事实自动核验；  
- 任意工具/代码执行、浏览器自动化或开放式自循环；  
- 长期跨会话 Agent 记忆（当前只有用户显式保存的 Session 与档案）；  
- 多用户认证、团队协作、云同步或公开部署；  
- 真实付费 Provider 的自动化验证（只做 mock 与离线导入）；  
- 自动人体验证结论或保证多 Agent 优越性。
