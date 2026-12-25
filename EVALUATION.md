# Evaluation Protocol / 评估方案

> **Question / 核心问题**：在相同任务、信息条件与预算下，多智能体议会是否比单模型基线带来更好的覆盖、准确性、多样性、证据质量与偏见控制？如果带来改进，其额外延迟与费用是否值得？  
> **EN** — Does a multi-agent council improve coverage, accuracy, diversity, evidence quality and bias control over matched single-model baselines, and at what latency and cost? The protocol does **not** assume that multi-agent systems are better.

## 0. Evidence status / 证据状态

**中文**：截至 **2026-12-18**，本项目只运行了离线评估 harness 的**合成自检**，用于验证任务装载、指标计算、异常检测、评分导入和机器可读输出。自检结果是测试夹具，不代表任何真实模型或人工评分，也不构成“多 Agent 优于单模型”的证据。尚未执行真实付费 Provider 比较或独立双人盲评。  
**EN** — As of **2026-12-18**, only a **synthetic self-check** of the offline harness has been run. It verifies schema handling, metric computation, guardrail checks, CSV ingestion and machine-readable output. No paid provider comparison or independent two-rater study has been executed.

## 1. Pre-registered conditions / 预注册实验条件

| ID | Condition | What varies | Intended comparison | 中文说明 |
|---|---|---|---|---|
| **B0** | Single model, direct answer | One model, minimal prompt, no review workflow | Practical baseline | 单模型直接回答，最接近普通聊天式使用 |
| **B1** | Single model, structured answer | One model, same task, criteria and output scaffold as council experts | Controls for rubric/structure prompt | 单模型获得相同任务标准与结构化输出要求，控制提示词收益 |
| **M1** | Single-model multi-role | One real model assigned to isolated expert contexts, using the product's role workflow | Role/process effect without model-family diversity | 同一真实模型承担隔离专家角色，测量“多角色流程”本身 |
| **M2** | Full council | Multiple configured models/providers, isolated blind findings, anonymous cross-review, 8-bias audit, adaptive rounds and synthesis | Full product treatment | 完整议会：真实多模型 + 匿名评审 + 偏见审计 + 自适应补充 + 综合 |
| **H1** | Human reference | Independent human expert/participant answers under same task and rubric | Criterion reference, **not ground truth** | 人工参考基线；用于定位机器结果，不自动视为上限或真值 |

**Control rules / 控制规则**

- 主实验固定英文 `question_en` 为唯一模型输入，`locale=en`；中英文任务文本不得静默混用。  
- 主实验使用 `zero_context` 或明确的 `objective_first`，且 `use_saved_context=false`；个性化另作次级实验。  
- B0、B1、M1 使用同一模型与版本，B1/M1 与 B0 对齐输出目标、温度与预算；M2 记录每个实际 Provider、模型、fallback 和调用次数。  
- 任何偏离都写入 run packet：模型版本、上下文、最大 Token、轮数、预算、失败与重试。  
- **EN** — All deviations from matched input, budget or model version must be recorded; they are not silently normalised away.

### Optional ablation / 可选消融

若需要拆分“多角色”“交叉评审”“模型多样性”的贡献，可增加 `M1-no-review`（单模型多角色、不做交叉评审）或 `M2-single-model`（单一模型走完整议会流程）。它们是探索性条件，不替代上述五个预注册条件。

## 2. Frozen task manifest / 冻结任务集

任务集位于 [`evaluation/tasks.json`](evaluation/tasks.json)：**12 个固定任务**，含 3 个课堂展示案例和 9 个独立领域问题，覆盖职业、媒体与消费文化、AI 与人的自主性、公共服务、教育、气候政策、产品战略、健康信息素养、创意实践、技术架构、公民参与与个人规划。

每个任务预注册：

- 英文 canonical 问题与中文说明；
- 明确 `hard_constraints`；
- 争议点 `controversy`；
- 证据条件 `evidence_conditions`，包括“没有提供哪些外部数据”；
- 至少 4 个 `expected_perspectives`，供结构化覆盖检查使用。

**中文**：任务集版本为 `1.0.0`，冻结日期 `2026-12-18`。本目录不是 Git 仓库，因此以内容哈希与时间戳记录复现口径，不假设存在 commit：

- `evaluation/tasks.json` SHA-256: `7b803a501efe11529aac73fbed98e745ac6df8a19b3c3f9365d0f3611a41fcbd`
- `evaluation/rubric.csv` SHA-256: `07c658834b934966434241374b67f428446d304dd1e10e6004a2ac5e6a925dc8`

**EN** — Reproduction uses content hashes and generated timestamps because the project directory is not a Git repository.

## 3. Rubric and rating templates / 评分量表与模板

- [`evaluation/rubric.csv`](evaluation/rubric.csv) 定义 7 项标准：Coverage、Accuracy、Diversity、Evidence quality、Bias、Disagreement usefulness、Hard-constraint compliance；每项为 0–4 分，并写出 0/2/4 锚点。Accuracy 与 Evidence quality 权重为 1.25，Disagreement usefulness 为 0.5，其余为 1.0。
- [`evaluation/rating_template.csv`](evaluation/rating_template.csv) 是盲评评分表；正式分析前须删除示例行，每个 rater 独立填写。
- [`evaluation/fact_check_template.csv`](evaluation/fact_check_template.csv) 用于逐条核查可检验事实；证据锚点必须采用 `{source_type, source_id, locator}`。  

**中文**：模型自报“verified”或带引用文本不等于事实已核实。只有人工打开来源、定位到支持段落并记录锚点后，事实核验表才能判定 `supported`；无法打开或材料不足记为 `unverifiable`，与主张相反记为 `contradicted`。评估 harness 的锚点校验只检查三个字段非空；产品运行时的可信来源目前限定为 `user_input/current_prompt`，二者不可混为一谈。

## 4. Blinding and rating procedure / 盲评与评分流程

1. 将每个输出转换成相同的 Markdown 结构：结论、理由、证据、限制、建议；不保留模型名、Provider、条件 ID、延迟、费用或明显品牌线索。  
2. 为每个 `run_id` 生成单独保存的映射表；评分包只出现随机别名，如 `PKT-E01-03`。  
3. 每名 rater 对每个任务的输出顺序独立随机化；两位 rater 使用不同顺序。  
4. 两名独立评分者先完成锚点校准，再独立评分全部任务；不得互相查看未完成评分。  
5. 同一 `(run_id, criterion)` 两名评分者相差 **> 1 分**时，由第三名仲裁者只查看匿名输出、锚点与两方理由后裁决；原始分歧保留。  
6. 事实核验由未参与生成的人员完成，与 0–4 分主观评分分开记录。  
7. **EN** — Report inter-rater disagreement and adjudications. Do not hide disagreement inside averages; a single classroom rater is labelled a pilot, not a validated study.

## 5. Measures / 指标定义

| Metric | Human/fact measure | Automated structural diagnostic in harness | 中文边界 |
|---|---|---|---|
| **Coverage** | Rubric 0–4 + pre-registered rationale points | Fraction of `expected_perspectives` matched to supplied structured `perspectives` tags | 自动覆盖只检查标签或人工映射结果，不从文风猜测 |
| **Accuracy** | Fact-check supported / (supported + contradicted); rubric 0–4 | Only computed when fact-check CSV is supplied; otherwise `null` | 无核验表时绝不自动宣称准确率 |
| **Diversity** | Rubric 0–4 on distinct, defensible viewpoints | Distinct perspective tags / expected count | 关键词/标签数量不等于语义新颖性或合理性 |
| **Evidence quality** | Rubric 0–4 on claim–evidence fit, uncertainty | Anchor-shape coverage, missing anchors, ungrounded `verified_fact` count | 锚点格式合法不等于来源真实或支持主张 |
| **Bias** | Evidence-coded rubric + 8 qualitative events | Event counts; coded vs uncoded assessments; no invented percentage | 不制造精确“偏见百分比”或潜在偏见率 |
| **Response time** | Wall-clock total; optional time to first useful output | Mean, median, p95 from supplied `latency_ms` | 真实延迟受网络、模型与机器影响 |
| **Cost** | Provider billing or documented price × tokens | Sum only when every call has numeric cost; otherwise `null` + missing count | 缺失价格保持 `null`，不按 0 处理 |
| **Process** | Failures, retries, fallback, partial sessions | `status`, failed calls, fallback calls, budget/stop-record presence | 失败节点不能被其他模型回答冒充 |
| **Personalisation integrity** | Before/After rank attribution and consent | `set_equal`, hash equality, `removed_unknown_ids`, retention violations | 程序化核对集合，不依赖提示词承诺 |

### Operational rationale / 操作定义

- **Coverage**：每个任务有预注册标准与视角；人工评分判断是否“实质性”回应，自动检查仅核对结构化映射。  
- **Accuracy**：可检验主张以 fact-check 表为准；无法核验的主张单列，不计入分母。  
- **Evidence quality**：检查 claim–evidence fit、来源可追溯性、事实/主张/推论/价值判断的区分，以及对“无检索”的诚实披露。  
- **Bias**：八类检查为 sycophancy、confirmation、anchoring、over-personalisation、premature closure、groupthink、automation bias、false consensus；判断必须带文本依据或明确 `insufficient_evidence`。  
- **Cost**：记录实际币种、价格表版本、输入/输出 Token；订阅制与按量计费分开，不能把订阅边际成本当作 0。

## 6. Personalisation sub-study / 个性化控制子实验

在相同任务上比较四种模式：`zero_context`、`objective_first` 的客观阶段、`objective_first` 的授权排序阶段、`personalised`，另加 `challenge_me` 作为探索性条件。检查：

1. **Non-deletion**：`baseline_option_ids` 与 `after_option_ids` 集合相等；检查 `baseline_hash == after_hash`、`removed_unknown_ids == []` 与 `restored_option_ids`。  
2. **Consent**：`use_saved_context=false` 时不得注入存档背景；`ContextManifest` 必须说明给了什么、扣留什么与原因。  
3. **Attribution**：每次名次变化须能追溯到已声明的偏好、优先级或硬约束，而非未声明的推断。当前 normalizer 会重建 `changes[].reason`，附上名次变化与本次授权上下文摘要，并保留模型给出的 `preference_fit / disclosure`；它不会直接采信模型自报的逐项理由，因此“归因是否具体充分”仍需盲评者按 rubric 判断。  
4. **Counterfactual sensitivity**：仅改变一个已声明优先级，只有机制预期的排序应改变。  
5. **Epistemic restraint**：个人偏好可以改变推荐顺序，不可把未验证事实变成确定结论。

## 7. Offline harness / 离线可运行评估工具

核心文件：

```text
evaluation/
  tasks.json              # 12 个冻结任务
  rubric.csv              # 7 项 0–4 分 rubric
  rating_template.csv     # 盲评评分表
  fact_check_template.csv # 事实核验表
  runner.py               # self-check / import / api 运行器
  analyzer.py             # JSON + Markdown 分析器
  smoke_test.py           # 自动 smoke test
  results/                # 实际自检产物
scripts/
  evaluation-smoke.sh     # 一键复现自检
```

### 运行自检（零付费）/ Run self-check

```bash
./scripts/evaluation-smoke.sh
```

该命令只生成并分析合成夹具，不访问网络、不调用付费 API：

1. 验证 12 个任务、5 个条件、60 个合成 run；  
2. 检查无锚点 `verified_fact`、选项集合缺失、付费收据错误的阻断；  
3. 用临时 CSV 验证人工评分与事实核验导入；  
4. 实际跑通 `runner` 与 `analyzer` CLI；  
5. 写出 `evaluation/results/self-check-runs.json`、`self-check-analysis.json`、`self-check-analysis.md`。

### 导入本地结果 / Import local runs

```bash
./.venv/bin/python -m evaluation.runner \
  --mode import \
  --input path/to/runs.json \
  --output-dir evaluation/results/imported

./.venv/bin/python -m evaluation.analyzer \
  --input path/to/runs.json \
  --ratings path/to/ratings.csv \
  --fact-checks path/to/fact-checks.csv \
  --output-json evaluation/results/imported/analysis.json \
  --output-md evaluation/results/imported/analysis.md
```

导入 JSON 可为 `[run, ...]` 或 `{ "provenance": {...}, "runs": [...] }`。每个 run 至少包含：

```json
{
  "run_id": "E01-career-M2-001",
  "task_id": "E01-career",
  "condition": "M2",
  "provider": "openai+deepseek",
  "model": "recorded per call",
  "is_demo": false,
  "is_synthetic": false,
  "perspectives": ["option breadth", "uncertainty and reversibility"],
  "hard_constraints_addressed": ["..."],
  "evidence": [
    {
      "type": "verified_fact",
      "claim": "The user supplied the current question.",
      "anchor": {"source_type": "user_prompt", "source_id": "E01-career", "locator": "question_en"}
    }
  ],
  "bias_events": [
    {"type": "anchoring_bias", "assessment": "possible", "text_basis": "...", "evidence_anchor": null}
  ],
  "options": {
    "baseline_option_ids": ["A", "B", "C"],
    "after_option_ids": ["A", "B", "C"],
    "set_equal": true,
    "restored_option_ids": [],
    "removed_unknown_ids": [],
    "baseline_hash": "sha256...",
    "after_hash": "sha256..."
  },
  "latency_ms": 4200,
  "cost_usd": 0.012,
  "status": "complete",
  "model_calls": []
}
```

`perspectives` 与 `hard_constraints_addressed` 必须由客观结构化字段或盲评映射表产生，不能事后按条件偏好“补标签”。没有这些字段时，分析器将指标记为不可用，而不是猜测。示例中的 `user_prompt` 是独立评估 harness 的来源标签；产品 Session 运行时当前只信任 `user_input/current_prompt`，两者不要互换或据此推断外部核验。

### 本地 API Demo 运行 / Local API mode

```bash
./.venv/bin/python -m evaluation.runner \
  --mode api --base-url http://127.0.0.1:8791 \
  --condition M2 --provider demo --output-dir evaluation/results/api-demo
```

API 模式只接受 `M1`/`M2`；B0/B1/H1 通过本地导入。使用 `--provider demo` 时，二者都会调用后端 Demo 工作流（`mode="demo"`），因此只适合验证本地 API/数据通道，**不能当作 M1 与 M2 的真实处理差异**；Demo 结果会标为模拟，分析器强制 `empirical_claim_allowed=false`。

### 真实付费调用保护 / Paid-call guard

真实 Provider 调用必须同时满足：

1. 用户显式传入 `--allow-paid`；  
2. 传入与 Provider 匹配、未过期且记录明确批准的收据 JSON；  
3. 运行者主动选择真实 Provider 与 `--condition M1|M2`；  
4. 若通过本地 API 运行，先在应用 Settings 对实际使用的每个 Provider 完成 `POST /api/providers/test` 并持有未过期 connected 收据；API 模式还需要所有计划端点（M2 至少要两个端点）均通过该门禁。  

这里的 JSON 收据是**评估层的预算/授权护栏**，不替代后端连通性收据；后者只证明 provider `/models` 可达，不保证模型生成会成功。当前 harness 不会自动发起 `/api/providers/test`，也不会替你补造 connected receipt。

收据格式示例：

```json
{
  "receipt_id": "class-demo-2026-12-18",
  "provider": "openai",
  "authorization": "explicit_user_approval",
  "approved_by": "project owner",
  "max_cost_usd": 0.50,
  "expires_at": "2026-12-19T00:00:00Z"
}
```

缺少收据、Provider 不匹配、过期或未传 `--allow-paid` 都会在发出网络请求前退出。收据哈希写入 run packet；API Key 永不进入收据、运行记录或分析输出。

## 8. Analyzer outputs / 分析器输出

`evaluation/analyzer.py` 同时输出 JSON 与 Markdown。主要字段：

- `quality_control`：`empirical_claim_allowed`、合成/Demo 标记、缺失评分与事实核验警告；
- `conditions[]`：Coverage、结构多样性、硬约束、证据锚点、`verified_fact` 无锚点数量、偏见事件编码情况、延迟、已知成本、fallback/失败调用；
- `paired_differences_vs_B0`：逐任务配对差值、均值、中位数与固定随机种子的 95% bootstrap 区间；
- `human_ratings`：仅在提供 CSV 时汇总 0–4 分；统计评分者相差 >1 的对数；
- `fact_checks`：supported / contradicted / unverifiable 计数与 checkable accuracy；
- `per_run`：逐运行审计结果。

自动分析只报告它能可靠计算的结构量。它不会用关键词冒充语义覆盖、事实正确或证据质量，也不会把缺失费用当作 0。

## 9. Observed self-check / 本次实际自检结果

**运行环境**：macOS，仓库根目录，日期 **2026-12-18（Australia/Sydney）**。  
**命令**：`./scripts/evaluation-smoke.sh`  
**结果**：退出码 0，输出：

```text
Evaluation harness smoke test passed: 12 tasks, 60 synthetic runs,
grounding/retention/receipt guards, ratings and fact-check ingestion, CLI pipeline.
Self-check complete: 60 synthetic runs, 5 conditions; empirical_claim_allowed=False
```

自检产物显示：

- 60 个合成 run = 12 tasks × B0/B1/M1/M2/H1，全部 `is_synthetic=true`、`is_demo=true`；
- 因夹具采用**中性相同几何**，每个条件的结构 coverage 均为 0.75、retention violation 均为 0；这些数值只证明计算链可运行，不比较条件优劣；
- 未提供外部事实核验 CSV 与成本数据，因此 `fact_checks.available=false`，成本为 `null`；
- 合成 `verified_fact` 锚点均合法，无锚点反例被单独 smoke test 捕获；缺失选项反例被标为 retention violation；
- 机器可读产物为 `evaluation/results/self-check-analysis.json`，可读摘要为 `evaluation/results/self-check-analysis.md`。

## 10. Analysis and reporting / 统计与报告规则

- 按任务展示配对结果，不只报告合并均值；样本仅 12 题时避免宣称统计显著性。  
- 主要比较预注册为 M2−B0 的 Coverage 与 Diversity；其他比较标为探索性。  
- 同时报告质量、延迟与费用；展示每质量点的成本时注明缺失价格。  
- 保留失败、partial、fallback、重试与 provider 差异；不能只分析成功样本。  
- 若出现负结果或模板化重复，照实报告。  
- **EN** — Bootstrap intervals are descriptive summaries, not hypothesis tests. With only 12 tasks, provider variability and prompt sensitivity remain major threats to validity.

## 11. Reproducibility record / 复现记录

每次真实或导入研究应保存：

1. run packet（任务哈希、rubric 哈希、harness 版本、时间戳、Provider/模型/参数/预算、收据哈希）；  
2. 原始结构化输出或导出报告、`model_calls`、fallback/partial、`stop_record`、延迟与 Token；  
3. 匿名映射表（与评分包物理分离）；  
4. 盲评评分表、事实核验表、仲裁记录；  
5. 分析 JSON/Markdown 与运行它的命令。  

**中文**：本项目当前不是 Git 仓库，正式报告应记录文件 SHA-256 与运行时间；若之后纳入 Git，再补充 commit 与工作区状态。API Keys、完整个人背景和未授权资料不得进入研究存档。

## 12. Limits and non-claims / 限制与非主张

- Demo 与 Manual assisted 输出是模拟或人工输入转换，**不能**用于证明模型能力或项目有效性。  
- 本系统当前没有外部检索、网页浏览、代码执行或长期跨会话 Agent 记忆；证据锚点只证明内部来源形状，不证明外部事实。  
- 模型自报 `verified_fact` 若无可信锚点会被降级；即使有锚点仍需人工打开来源核验。  
- 多 Agent 可能增加覆盖，也可能增加延迟、费用、重复、曝光偏差与虚假分歧。  
- 本 harness 没有自动测量“人的独立判断是否改善”；这需要后续用户实验与长期行为指标。  
- 单次展示、Demo 结果或合成 smoke test 都不是实证效果结论。
