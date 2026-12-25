# THE COUNCIL — API Contract

Base URL: `http://127.0.0.1:8791/api`  
All timestamps are ISO-8601 UTC strings. API keys never appear in any request echo, response, error, log, export or receipt.  
**中文**：本契约以最终后端源码为准；若实现与本文存在差异，应先修复实现或更新契约与测试，不能用前端假数据掩盖差异。

## 1. Conventions / 通用约定

- JSON request/response，UTF-8；`Content-Type: application/json`。
- 错误体统一为 `{ "detail": string, "code": string }`；Pydantic 请求验证错误可能返回标准 `detail[]` 结构（HTTP 422）。
- `is_demo: true` 必须在所有模拟内容与 Demo Session 中可见；Demo 不冒充真实 Provider 调用。
- 运行中的未保存 Session 保存在进程内存；只有调用 `POST /api/sessions/{id}/save` 才进入本地 History。
- 任何真实 Provider 调用只在用户主动选择真实模式时发生；`GET /api/settings` 不自动网络探测。

### Error codes / 错误码

| HTTP | `code` | Meaning |
|---:|---|---|
| 404 | `not_found` | Session 不存在或已删除 |
| 409 | `conflict` | 当前状态不允许该操作（如仍在运行、重复动作） |
| 422 | `invalid_input` / FastAPI validation | 字段为空、过长、枚举/预算无效或 Manual 输入非法 |
| 500 | `council_error` | 未预期的内部错误（已脱敏） |
| 502 | `provider_error` | 上游 Provider 返回不可恢复错误 |
| 502 | `invalid_provider_json` | JSON 修复后仍无法解析结构化输出 |
| 503 | `provider_not_configured` | 请求的真实 Provider 未配置密钥 |
| 503 | `provider_not_connected` | 真实 Provider 缺少有效或未过期的连通性测试收据 |
| 503 | `provider_unavailable` | 所有可用端点失败或不可达 |

## 2. Core enums & shared types / 核心枚举与类型

```ts
type PersonalizationMode =
  | "zero_context"
  | "objective_first"
  | "personalised"
  | "challenge_me";

type SessionMode = "demo" | "multi_model" | "single_model" | "manual";

type SessionStatus = "queued" | "running" | "complete" | "partial" | "failed";

type ExpertStatus =
  | "invited" | "thinking" | "complete" | "reviewing" | "challenged" | "error";

type EvidenceType =
  | "verified_fact" | "unverified_claim" | "inference" | "value_judgement";

type BiasType =
  | "sycophancy" | "confirmation_bias" | "anchoring_bias"
  | "over_personalisation" | "premature_closure" | "groupthink"
  | "automation_bias" | "false_consensus";

interface EvidenceAnchor {
  source_type: string;
  source_id: string;
  locator: string;
}

interface EvidenceItem {
  id: string;
  type: EvidenceType;
  claim: string;
  basis: string;
  source_label?: string;
  verification_status: "verified" | "unverified" | "not_applicable";
  note?: string;
  anchor?: EvidenceAnchor | null;
}
```

**Evidence rule / 证据规则**：模型自报 `verified_fact` 但没有可信来源或有效 `anchor` 时，服务端降级为 `unverified_claim` / `verification_status: "unverified"`。当前运行时可信来源集合仅含 `("user_input", "current_prompt")`。锚点只证明内部材料位置；没有外部检索时，外部事实仍未核验。`public_review_artifact` 中的证据 anchor 会移除 `source_id`，只保留 `source_type` 与 `locator`。

### Expert & call ledger / 专家与调用台账

```ts
interface ExpertModelCall {
  stage: string;
  requested_provider?: string;
  requested_model?: string;
  actual_provider?: string;
  actual_model?: string;
  status: "ok" | "error" | string;
  fallback_from?: string | null;
  attempts?: number;
  latency_ms?: number;
  usage?: {
    prompt_tokens?: number;
    completion_tokens?: number;
    total_tokens?: number;
  };
  estimated_cost?: number | null;
  error?: string | null;
}

interface Expert {
  id: string;
  name: string;
  role: string;
  kind: "domain" | "permanent" | "manual";
  archetype: "explorer" | "critic" | "auditor" | "outsider" | "chair" | string;
  initials: string;
  accent: "burgundy" | "moss" | "ochre" | "slate" | "ink" | "clay";
  expertise: string[];
  objectives: string[];
  assigned_provider: "demo" | "openai" | "deepseek" | "manual";
  assigned_model: string;
  requested_provider?: string;
  requested_model?: string;
  fallback_from?: string | null;
  model_calls?: ExpertModelCall[];
  status: ExpertStatus;
  selection_reason: string;
  context_received: string[];
  findings?: ExpertFinding;
  response_time_ms?: number;
  estimated_cost?: number;
  error?: string;
  is_demo: boolean;
}
```

`fallback_from` 表示实际来源与最初请求不一致时的结构化来源说明；不会把失败节点的回答替换成其他模型内容而不记录。

### Budget & stop record / 预算与停止记录

```ts
interface SessionBudgetInput {
  max_llm_calls?: number;
  max_total_tokens?: number;
  max_estimated_cost_usd?: number;
  max_wall_seconds?: number;
}

interface SessionBudget {
  limits: SessionBudgetInput;
  used: {
    llm_calls?: number;
    total_tokens?: number;
    estimated_cost_usd?: number;
    wall_seconds?: number;
  };
  exhausted?: boolean;
  cost_data_complete?: boolean;
}

interface StageStopRecord {
  reason: string;
  round: number;
  duplicate_requests: number;
  evidence_gain: number;
  terminated_at: string;
}
```

`stop_record` 在终态记录 Chair/流程停止原因；`budget` 记录限制、已用资源、`exhausted` 与 `cost_data_complete`。若费用数据不完整，`estimated_cost_usd` 不可假装为完整总额。

## 3. Provider connectivity / Provider 连通性

### `GET /api/settings`

只读取后端配置与**最近一次测试收据**，**绝不自动发起网络请求**。

```ts
interface ProviderLastTest {
  provider?: string;
  model?: string;
  scope?: "provider_catalog";
  status?: "connected" | "failed";
  latency_ms?: number;
  tested_at?: string;
  expires_at?: string;
  error?: string | null;
}

interface ProviderStatus {
  id: "openai" | "deepseek" | "demo" | "manual";
  name: string;
  configured: boolean;
  status: "unconfigured" | "untested" | "connected" | "failed"
        | "available_locally" | "not_configured"; // OpenAI/DeepSeek use first four
  models: Array<{
    id: string;
    name: string;
    context_label: string;
    pricing_available: boolean;
    input_per_million?: number;
    output_per_million?: number;
    currency?: string;
  }>;
  base_url?: string;
  note: string;
  supports_temperature: boolean;
  supports_json_mode: boolean;
  last_test?: ProviderLastTest | null;
}

interface SettingsResponse {
  providers: ProviderStatus[];
  defaults: {
    max_rounds: number;
    max_tokens: number;
    temperature: number;
    timeout_seconds: number;
  };
  demo_notice: string;
  connection_receipt_ttl_seconds: number;
}
```

### `POST /api/providers/test`

用户主动发起的连通性测试；对真实 Provider 执行一次只读 `/models` 目录探测，不生成完整评估，也不验证特定模型生成。  
Request:

```json
{ "provider": "openai", "model": "gpt-4.1-mini" }
```

`model` 可选；`demo` / `manual` 不应伪装成外部 HTTP 探测。  
Response:

```ts
interface ProviderTestResponse {
  provider: string;
  model: string;
  scope?: "provider_catalog"; // real providers return this; Demo/Manual local responses omit it
  status: "connected" | "failed";
  latency_ms: number;
  tested_at: string;
  expires_at: string;
  error?: string | null;
}
```

测试结果写入最近收据并供 Settings 展示。真实 Provider 的收据按 provider 当前模型目录生效（key 为 `(provider, "*")`，仍记录触发测试的 `model`）；Demo/Manual 返回本地连接状态，不发起外部请求。`connected` 仅表示测试时目录端点可达，不保证后续完整生成一定成功，也不保证每个具体模型可用；`failed` 仍是 HTTP 200 的测试结果，错误会脱敏。

## 4. Preferences & demo catalogue / 偏好与演示目录

- `GET /api/preferences` → `PersonalizationProfile`
- `PUT /api/preferences` ← `PersonalizationProfile` → 更新后的 `PersonalizationProfile`
- `GET /api/demo-cases` → `DemoCase[]`（3 条完整案例，始终是模拟）

```ts
interface PersonalizationProfile {
  mode: PersonalizationMode;
  preferences: string[];
  background: string[];
  hard_constraints: string[];
  priorities: string[];
  current_stance: string;
  consent_to_use: boolean;
  updated_at: string;
}
```

档案保存不等于自动授权每次运行；创建 Session 时仍须显式 `use_saved_context: true`。

## 5. Sessions / 会话接口

### `POST /api/sessions` — 创建并启动

```ts
interface CreateSessionRequest {
  question: string;                    // 3–8000 chars after trim
  mode?: SessionMode;                  // default "demo"
  personalization_mode?: PersonalizationMode; // default "objective_first"
  use_saved_context?: boolean;         // default false
  max_rounds?: number;                 // 0–2, default 2
  locale?: "zh" | "en";                // default "zh"
  demo_case_id?: string;
  provider?: string;
  model?: string;
  title?: string;
  base_session_id?: string;
  budget?: SessionBudgetInput;
  manual_responses?: Array<{
    label: string;       // 1–100
    platform: string;    // default "Manual"
    content: string;     // 1–30000
  }>;                    // max 8
}
```

**Consent semantics / 授权语义**

- `use_saved_context` 默认 `false`；未传或 `false` 时，本次运行不得读取 Preferences 中保存的背景，即使档案本身 `consent_to_use=true`。  
- 只有本次 `use_saved_context=true`、档案 `consent_to_use=true`、模式允许且字段存在时，才按模式注入；`zero_context` 永远不注入。  
- Objective First 仅在最终独立排序层使用授权偏好/优先级，且程序核对初始候选集保留。

**Response**：`201`，完整 `Session`；`status` 为 `queued` 或 `running`。新 Session 默认 `is_saved: false`。

**Mode validation / 模式校验**

- `demo`：无需 Key，`is_demo=true`；
- `single_model`：需要至少 1 个已配置真实端点；
- `multi_model`：需要至少 2 个已配置端点（或同一 Provider 的 2 个模型）；
- `manual`：需 `manual_responses[]`；Manual real 跳过独立盲评与执行式补充轮；无真实模型时可显式使用 Demo 辅助或仅人工比较；
- 请求不满足配置时返回 503，不降级伪装成真实调用。

### `GET /api/sessions` — 仅显式保存历史

Response: `{ "items": SessionSummary[] }`，只包含 `is_saved: true` 的记录，按 `updated_at` 降序。未保存运行不出现。

### `GET /api/sessions/{id}` — 完整 Session

返回 `public_session_view`（不包括任何 `_` 前缀服务端私有字段），包括运行中 Session（若保留在内存）与已保存 Session。活跃状态 `queued / running / failed` 下，`cross_reviews` 的评审者/目标标识、`relations` 端点与 `model_comparison` 的来源字段会被匿名化/遮蔽；终态 `complete / partial` 返回实际标识。不存在返回 404。

### `POST /api/sessions/{id}/save` — 显式保存

无请求体。把当前 Session 写入本地 SQLite，设置 `is_saved: true`、`saved_at`，返回更新后的 `Session`。重复保存幂等，保留原来的 `saved_at`。运行中保存后，后续 `_checkpoint` 会继续把更新写入 SQLite；运行中保存不会中止任务或触发新的模型调用。

### `DELETE /api/sessions/{id}` — 删除单条

成功返回 `204 No Content`，不存在返回 404。该操作会取消该 Session 尚在运行的后台任务，并从进程内存与 SQLite 删除记录。

### `DELETE /api/sessions` — 清空历史

Response: `{ "deleted": number }`；只删除 SQLite 中已保存记录，不删除 Preferences，也不中止正在运行的内存任务。运行中的已保存任务会改为 `is_saved=false` 并继续在内存中存在，直到显式单条删除或进程退出。

### `PATCH /api/sessions/{id}` — 重命名与席位编辑

```ts
interface PatchSessionRequest {
  title?: string;
  experts?: Array<{
    id: string;
    name?: string;
    role?: string;
    expertise?: string[];
    objectives?: string[];
    assigned_provider?: string;
    assigned_model?: string;
  }>;
  delete_expert_ids?: string[];
}
```

- 有 `id` 的专家部分更新；未列出的保留；只有 `delete_expert_ids` 被删除；  
- Chair 不可删除，至少保留 3 席；  
- 返回更新后的 `Session`。编辑只影响后续操作/重审，不能伪装成改写既有调用。

## 6. Anonymous artifacts, Compare Models & identity reveal

### Session anonymity fields

- **`public_review_artifact`**：数组条目如下；`order` 为随机化后的展示序号，`response` 不含姓名、角色、Provider、模型或调用元数据。
- **`_private_identity_map`**：仅服务端内部保存的 alias → expert 映射（含 `seat`、身份、Provider/Model 与 fallback）；`public_session_view` 会递归移除所有 `_` 前缀字段。
- 服务端内部还原匿名目标并写 `cross_reviews` 与 `relations`；当普通响应仍处于 `queued / running / failed` 时，`public_session_view` 还会移除 `identity_reveal`，遮蔽评审者/目标与关系端点、`provider_summary`、`model_comparison`（Manual 粘贴项除外）、`model_calls`、事件/错误文本，以及专家上的 `requested_* / actual_* / fallback_from / model_calls`。**明确例外**：`experts[].assigned_provider` 与 `assigned_model` 按设计保留；Manual 席位的 `manual` 来源与用户填写的平台标签也保留。因此不能宣称运行中绝对零品牌暴露。终态 `complete / partial` 才返回实际 ID 与 `identity_reveal`。

```ts
interface PublicReviewArtifactEntry {
  artifact_id: string;
  round: number;
  created_at: string;
  anonymous_id: string;
  order: number;
  response: {
    summary?: string;
    key_points?: string[];
    evidence?: Array<{
      type?: string;
      claim?: string;
      basis?: string;
      verification_status?: string;
      note?: string;
      anchor?: { source_type?: string; locator?: string } | null;
    }>;
    uncertainties?: string[];
    recommendations?: string[];
    assumptions?: string[];
    raw_response?: string; // Manual imported text only
  };
}
```

### `GET /api/sessions/{id}/compare-models`

用户显式解盲端点；调用本身会记录揭示时间并返回身份映射与模型比较：

```ts
interface CompareModelsResponse {
  session_id: string;
  status: SessionStatus | "unknown";
  revealed_at: string;
  identity_map: Record<string, IdentityRevealEntry>;
  model_comparison: ModelComparison[];
}

interface IdentityRevealEntry {
  expert_id?: string;
  expert_name?: string;
  role?: string;
  provider?: string;
  model?: string;
  fallback_from?: string | null;
}
```

`status` 反映服务端返回的会话状态（会话不存在时才会 404；当前实现对运行中会话也可调用并显式返回解盲结果，但普通后续 `GET /api/sessions/{id}` 在运行中仍保持遮罩，UI 将 Compare Models 作为显式复盘动作）。此端点只在显式 Compare Models 交互中调用，不能在普通轮询或首轮评审中自动请求。调用会记录并（若已保存）持久化 `_compare_revealed_at`；响应中的 `identity_map` 取 `expert_id / expert_name / role / provider / model / fallback_from`。

### Final Report `identity_reveal`

最终综合报告包含：

```ts
interface IdentityReveal {
  revealed_at: string;
  reason: string;
  mapping: Record<string, {
    expert_id: string;
    expert_name: string;
    role: string;
    provider: string;
    model: string;
    fallback_from?: string | null;
  }>;
}
```

最终揭示与运行中私有映射分层；报告说明揭示原因（如最终身份附录/用户显式 Compare Models）。

## 7. Full Session shape / 完整 Session

```ts
interface Session {
  id: string;
  title: string;
  question: string;
  mode: SessionMode;
  status: SessionStatus;
  current_stage:
    | "queued" | "interpretation" | "experts" | "independent"
    | "cross_review" | "bias_audit" | "reevaluation" | "synthesis"
    | "complete" | "failed";
  locale: "zh" | "en";
  demo_case_id?: string;
  is_demo: boolean;
  is_saved?: boolean;
  saved_at?: string | null;
  personalization_mode: PersonalizationMode;
  use_saved_context?: boolean;
  personalization_snapshot?: PersonalizationProfile;
  max_rounds: number;
  rounds_completed: number;
  created_at: string;
  updated_at: string;
  elapsed_ms: number;
  provider_summary: string;
  interpretation?: Interpretation;
  experts: Expert[];
  relations: Relation[];
  cross_reviews: CrossReview[];
  bias_audit?: BiasAudit;
  adaptive_decisions: AdaptiveDecision[];
  supplemental_rounds: SupplementalRound[];
  special_rounds: SpecialRound[];
  model_comparison: ModelComparison[];
  public_review_artifact?: PublicReviewArtifactEntry[];
  model_calls?: ExpertModelCall[];
  objective_candidate_set?: ObjectiveCandidateSet | null;
  context_manifest: ContextManifest[];
  events: SessionEvent[];
  report?: Report;
  base_session_id?: string;
  manual_ratings?: Record<string, ManualRating>;
  error?: string;
  partial?: boolean;
  degraded?: boolean;
  degraded_reason?: string;
  fallback_from?: string | null;
  budget?: SessionBudget;
  stop_record?: StageStopRecord | null;
  identity_reveal?: IdentityReveal;
}
```

`_private_identity_map` 是服务端私有状态，不属于普通客户端 Session 响应；本地 SQLite 保存快照可包含它以支持后续显式解盲，但需视为未加密的本地服务端数据。`status="partial"` 与 `partial=true / degraded=true` 用于任何降级：失败节点、已记录 fallback、失败 model probe、阶段降级或个人化重排降级；fallback 成功的节点仍为 `complete` 并保留 `fallback_from`。全部独立节点失败才为 `failed`；不可把失败节点合成成功答案。

### Evidence object in reports / 报告证据对象

```ts
interface EvidenceItem {
  id: string;
  type: "verified_fact" | "unverified_claim" | "inference" | "value_judgement";
  claim: string;
  basis: string;
  source_label?: string;
  verification_status: "verified" | "unverified" | "not_applicable";
  note?: string;
  anchor?: EvidenceAnchor | null;
}
```

内部 `verified_fact` 必须带可信 anchor；当前只信任 `user_input/current_prompt`，无可信来源/锚点者降级。公开匿名评审会去掉 anchor 的 `source_id`。外部事实仍须人工核验。

## 8. Actions / 特殊交互动作

`POST /api/sessions/{id}/actions`

```ts
interface ActionRequest {
  action:
    | "what_missing"
    | "challenge_consensus"
    | "ask_expert"
    | "remove_bias"
    | "follow_up"
    | "reopen"
    | "manual_rating";
  expert?: ExpertInput;          // ask_expert
  prompt?: string;               // follow_up / reopen
  target_expert_id?: string;     // follow_up / challenge_consensus
  locale?: "zh" | "en";
  model_id?: string;             // manual_rating
  rating?: {
    coverage: number;            // 1–5
    accuracy: number;            // 1–5
    evidence: number;            // 1–5
    diversity: number;           // 1–5
    notes?: string;
  };
}
```

Response: `{ "session": Session, "created_session_id"?: string }`。

**Action semantics / 动作语义（不夸大）**

- `what_missing` / `challenge_consensus` / `follow_up` / `reopen`：追加 `special_rounds` 或重审记录；不自动重写全部综合报告章节。  
- `reopen` 保留先前记录，追加 `special_rounds`、`report.reopened_updates` 与 `decision_record`；不能伪装成旧事件已改变或重写全部报告章节。  
- `ask_expert`：按相同隔离规则加入新角色并写关系；只影响后续调用。  
- `remove_bias`：创建新的 `zero_context` 子会话并返回 `created_session_id`；原报告不覆盖。  
- `manual_rating`：写入对应 `model_comparison` 与 `manual_ratings`；1–5 分是人工判断。  
- **Compare Models** 不是此 action 枚举项；它通过 `GET /api/sessions/{id}/compare-models` 显式解盲。

## 9. Manual comparison / 人工比较

`POST /api/manual/compare`

```ts
interface ManualCompareRequest {
  responses: Array<{
    label: string;
    platform?: string;
    content: string;
  }>;                           // 1–8
  criteria?: string[];          // max 12
  locale?: "zh" | "en";         // default "en"
}
```

Response:

```ts
interface ManualComparisonResponse {
  responses: Array<{
    label: string;
    platform: string;
    word_count: number;
    coverage_markers: string[];
    evidence_markers: string[];
    uncertainty_markers: string[];
    structural_note: string;
  }>;
  criteria: string[];
  note: string;
}
```

该接口不保存草稿、不调用模型生成、不做事实核验；标记只是词法启发式。创建 Manual Session 时，`manual_responses[]` 会保存用户粘贴文本作为固定材料。Manual real 跳过独立盲评与执行式补充轮，进入交叉评审、偏见审计与综合；若无真实 Provider，明确使用 Demo 辅助或人工比较。

## 10. Export / 导出

`GET /api/sessions/{id}/export?format=md`

- `format` 当前只支持 `md`；
- 返回 `text/markdown; charset=utf-8` 附件；
- 文件名使用 ASCII fallback + RFC 5987 UTF-8 `filename*`；
- Markdown 包含核心报告、专家发现、证据限制、少数派与行动；不含 API Keys 或隐藏 chain-of-thought；
- PDF 通过浏览器打印页面生成，API 不声称生成 PDF 文件。

## 11. Report schema highlights / 报告字段

最终 `Report` 至少包含：

```ts
interface Report {
  id: string;
  generated_at: string;
  is_demo: boolean;
  executive_summary: string[];
  original_task: string;
  evaluation_criteria: string[];
  panel_rationale: string;
  agreement: Array<{ title: string; description: string; expert_ids: string[] }>;
  disagreements: Array<{
    title: string;
    why_it_matters: string;
    positions: Array<{
      label: string; expert_ids: string[]; claim: string; basis: string;
    }>;
    could_resolve_by: string;
  }>;
  minority_opinions: Array<{
    title: string; expert_ids: string[]; position: string; why_retained: string;
  }>;
  overlooked_alternatives: Array<{
    title: string; description: string; proposed_by: string[];
  }>;
  bias_analysis: string[];
  evidence_and_limitations: {
    verified_facts: string[];
    unverified_claims: string[];
    inferences: string[];
    value_judgements: string[];
    limitations: string[];
  };
  recommended_actions: Array<{
    title: string;
    description: string;
    priority: "now" | "next" | "explore";
    tradeoff: string;
  }>;
  what_could_change_conclusion: string[];
  unresolved_questions: string[];
  personalisation?: {
    mode: PersonalizationMode;
    baseline_option_ids: string[];
    after_option_ids: string[];
    set_equal: boolean;
    restored_option_ids: string[];
    removed_unknown_ids: string[];
    baseline_hash: string;
    after_hash: string;
    verified_preserved_count: number;
    total: number;
    removed_duplicate_ids?: string[];
    options: Array<{
      id: string; label: string; rank_before: number; rank_after: number;
      summary: string; preference_fit: string[]; tradeoffs: string[];
      expert_support: string[]; preserved_reason?: string;
    }>;
    changes: Array<{
      option_id: string; from_rank: number; to_rank: number; reason: string;
    }>;
    preserved: string[];
    disclosure: string;
  };
  decision_record: string[];
  identity_reveal?: IdentityReveal;
}
```

报告禁止多数票、虚构来源/引用/专家意见/模型调用、无依据精确偏见百分比与隐藏思维链。

`changes[].reason` 由 normalizer 根据重算后的名次变化与本次授权上下文摘要重建，不直接采信模型自报的逐项理由；`preference_fit` 与 `disclosure` 保留模型输出，供人工核查其具体性。

## 12. Implementation reconciliation checklist / 实现核对清单

前端开发与验收必须逐项核对：

1. `CreateSessionRequest.use_saved_context` 默认 `false`，且 `GET /api/sessions` 仅返回 `is_saved` 记录；
2. `POST /sessions/{id}/save`、`DELETE /sessions`、`DELETE /sessions/{id}` 语义与状态码；
3. `POST /providers/test` 与 `GET /settings` 无自动探测；
4. Objective First 程序化恢复、集合/hash 核对与 `verified_preserved_count/total`；
5. `public_review_artifact` / `private_identity_map` 隔离与 `compare-models` 显式解盲；
6. `model_calls`、fallback、`partial`、`stop_record`、`budget`、证据 anchor、少数派硬规则；
7. Manual real、特殊动作与 reopen 的真实边界；
8. 所有错误消息脱敏，不含 API Keys。
