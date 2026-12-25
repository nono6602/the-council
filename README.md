# THE COUNCIL

### Intelligence Through Disagreement.  
### 让思考，有同席者。

> **Can multiple AI agents help humans think more independently?**  
> 一个面向个人长期使用、也用于 *Emerging Technologies, Communication & Culture* 期中展示的本地多智能体专家评估系统。  
> **EN** — A local, human-centred multi-agent evaluation workspace for course demonstration and long-term personal inquiry. Independent AI-simulated roles assess a task in isolated contexts; anonymous cross-review, qualitative bias audit and bounded chair decisions expose disagreement rather than averaging it away.

THE COUNCIL 不做多数投票。它先冻结本次任务与授权边界，让不同专业角色独立判断，再匿名交叉质询、审查八类偏见、由 Chair 在有界预算内决定是否补充，最后生成保留合理少数派、证据类型与反证条件的可追溯报告。个人偏好只有在用户逐次授权并选择相应模式时，才可以影响**排序**，不能删除初始合理选项。

## Preview / 页面预览

| Home | Council Chamber |
|---|---|
| ![Home](artifacts/final/home-1440.png) | ![Council Chamber](artifacts/final/chamber-1440.png) |
| **Blind Review** | **Final Report** |
| ![Blind Review](artifacts/final/review-1440.png) | ![Final Report](artifacts/final/report-1440.png) |

> 仓库中的 Demo 使用明确标注的模拟内容；运行 Demo 不需要配置任何 API Key，也不包含真实密钥或本地数据库。

## What is real now / 当前完成度

| Capability | Status | Truthful boundary / 说明 |
|---|---|---|
| End-to-end task → panel → blind findings → cross-review → bias audit → adaptive round → report | **Implemented** | Demo 与真实 Provider 共用可见阶段与结构化契约 |
| 3 complete classroom demo cases + generic Demo fallback | **Implemented, simulated** | Career、TikTok de-influencing、personalised AI & human agency；全部标 `DEMO` |
| OpenAI / DeepSeek adapters | **Implemented; mock-tested, not live-paid-tested** | 统一 `LLMProvider`；JSON mode、JSON 修复、有界重试、脱敏错误、可选价格表 |
| Explicit provider connectivity test | **Implemented** | `POST /api/providers/test` 主动执行 provider 级 `/models` 探测并写 TTL 收据；`GET /api/settings` 只读配置与最近收据，不自动联网探测 |
| Single-model multi-agent / Multi-model modes | **Implemented; requires configured keys** | 独立角色上下文；Multi-Model 另发同输入标准化 probe；真实模式本构建未付费实测 |
| Manual comparison | **Implemented** | 粘贴回答、结构启发式、人工评分；Manual real 把回答作为固定材料，跳过独立盲评，不执行自动补充轮 |
| Dynamic expert assembly + edit/add/delete | **Implemented** | 默认 8 席：3 位动态领域专家 + Explorer / Critic / Auditor / Outsider / Chair；Chair 受保护，至少 3 席 |
| Explicit per-run context consent | **Implemented** | `use_saved_context` 默认 `false`；未勾选时本次运行不注入已存背景；`ContextManifest` 记录给过/扣留什么 |
| Four personalisation modes + Objective First integrity | **Implemented** | Zero Context / Objective First / Personalised / Challenge Me；Objective First 冻结候选集，程序核对 `set_equal`、hash、restored/unknown IDs |
| Two-layer anonymous review | **Implemented** | `public_review_artifact` 含匿名条目；`_private_identity_map` 仅服务端保留。运行态普通视图遮罩评审/关系、调用/事件与模型比较来源（Manual 平台标签保留；仅 `experts[].assigned_*` 例外），Compare Models 或终态 reveal 才显式解盲 |
| 8 qualitative bias checks | **Implemented** | 文本依据 + 不确定性；不生成无依据的精确百分比 |
| Adaptive chair + budgets + stop record | **Implemented** | 0–2 默认补充轮；预算限制、重复请求去重、`stop_record` 记录停止原因 |
| Evidence anchors + minority retention rules | **Implemented** | 内部 anchor 为 `{source_type, source_id, locator}`；当前只信任 `user_input/current_prompt`，无可信 anchor 的 `verified_fact` 降级；公开匿名回答会去掉 `source_id`；有依据少数派保留 |
| Special actions / reopen | **Implemented** | 动作主要追加 `special_rounds` 或派生记录，不自动重写所有报告章节 |
| Explicit history save / clear | **Implemented** | 运行中仅内存；`POST /sessions/{id}/save` 后才进入 History；`GET /sessions` 只列保存记录 |
| Markdown export + print-to-PDF | **Implemented** | UTF-8/RFC 5987 文件名；PDF 使用浏览器打印引擎 |
| zh/en, light/dark, responsive web UI | **Implemented** | 中文默认；移动导航与 reduced-motion 支持 |
| Offline evaluation harness | **Implemented; synthetic self-check run** | 12 tasks、5 conditions、rubric/rating/fact-check templates、runner/analyzer；不代表真实模型效果 |
| Real external browsing / retrieval | **Not implemented** | 没有检索时事实不外部核验；系统不虚构文献或来源 |
| Tool execution / long-term cross-session memory / open-ended loop | **Not implemented** | 当前自治限于 0–2 轮、明确预算与有限阶段 |
| Anthropic / Gemini / local adapters | **Planned** | 通过 `LLMProvider` 扩展；当前真实适配器为 OpenAI 与 DeepSeek |
| Human effectiveness study | **Protocol + harness ready; not executed** | 多 Agent 不被预设优于单模型 |

## Quick start / 快速启动

环境：macOS、Node.js 20+、Python 3.11+。本机已验证 Node 22 与 Python 3.14。

```bash
git clone https://github.com/nono6602/the-council.git
cd the-council
./scripts/start.sh
```

默认地址：

- App: <http://127.0.0.1:5173>
- API docs: <http://127.0.0.1:8791/docs>

停止服务在终端按 `Ctrl+C`。再次启动执行同一命令；`COUNCIL_REBUILD=1 ./scripts/start.sh` 可强制重建前端。`COUNCIL_NO_BROWSER=1` 可禁止自动打开浏览器。

### macOS 常驻预览 / Persistent local preview

如果希望关闭终端后仍能重新打开应用，可安装本项目专用的用户级 LaunchAgent：

```bash
./scripts/install-persistent.sh
```

安装脚本会构建当前前端，将运行副本同步到 `~/Library/Application Support/THE-COUNCIL-Preview/`，并启动/刷新 `com.thecouncil.preview`。已显式保存的本地历史位于该运行副本的 `backend/data/council.db`，会在服务重启后保留；未保存会话仍按设计只存在内存中。源代码更新后重新执行安装脚本即可同步运行副本。

手工启动：

```bash
./.venv/bin/uvicorn server.app.main:app --host 127.0.0.1 --port 8791
npm run dev -- --port 5173
```

### 离线运行逻辑全景图 / Offline architecture atlas

直接用 Safari / Chrome 打开 [`runtime-logic-map.html`](runtime-logic-map.html)，零网络/CDN、无需服务器。该单文件图包含 7 个独立场景：全景架构、七阶段闭环、Agent 与上下文、Provider 与错误、个性化与授权、数据与接口、课程理论映射。

当前版本恢复为 **1320 × 740 SVG 全景图**：页面滚动由浏览器正常处理，滚轮/触控板不触发画布缩放；需要调整图面范围时，使用工具栏的 `+` / `−`、适应画布与重置按钮进行手动缩放。轨迹播放、暂停与停止只高亮当前节点及真实连接边，并保持当前视口位置。点击节点或用键盘聚焦后按 `Enter` 可打开检查器，查看职责、输入/输出、实现路径、故障护栏与上下游关系；移动端检查器以底部抽屉呈现，全景画布支持区域横向滚动。当前场景可导出 SVG 或 2× PNG（2640 × 1480），无外部资源与自动网络请求。

**最终全景 QA（2026-12-18）**：`node artifacts/map/qa.mjs` 退出码 0；Chromium 与 WebKit 分别在 `1440×1000 / 1280×800 / 1024×768 / 390×844` 下覆盖全部 7 个场景，共 **56 次场景检查**。结果为零 console/page error、零外部请求、零页面横向溢出、零悬挂边/重复 ID；节点/边计数完整。滚轮或 `PageDown` 滚动页面时缩放保持 `100%`，手动放大到 `120%` 后滚动仍不改变缩放；手动缩放/适应、悬停、点击、键盘操作、检查器与关系跳转、轨迹推进、SVG 导出全部通过。390px 移动端采用 `1040px` 内部横向滚动全景画布，不缩小或裁切内容。

图中明确区分实现、模拟与边界；Demo、无检索、未付费实测真实 Provider、课程理论关键词及 Agentic Loop 限制均可见。

### 静态导出包 / Static export bundle

`node artifacts/map/export-static.mjs` 已重新生成并校验当前全景导出；[`exports/export-manifest.json`](exports/export-manifest.json) 的 `generated_at` 为 `2026-12-18T05:50:24.858Z`：

- [`THE_COUNCIL_runtime_logic_map.html`](exports/THE_COUNCIL_runtime_logic_map.html) — **192,829 bytes**；CSS/JS/SVG 全内联、单文件、0 个外部资源引用；`layout: panorama`、`page_scroll: native-browser-scroll`、`wheel_zoom_disabled: true`、`manual_zoom_controls_kept: true`；SHA-256 `50c652722b594e76b74196dbce0a06a420e29f21e56869b7e34827dafebc5571`。
- [`THE_COUNCIL_runtime_logic_map.png`](exports/THE_COUNCIL_runtime_logic_map.png) — **5280 × 2960**，**1,125,346 bytes**；SHA-256 `2c21fc24ff7f5b75658bc6e786b858830f7bedd8e76eac7d49f2c5b570bf5de4`。
- [`THE_COUNCIL_runtime_logic_map.pdf`](exports/THE_COUNCIL_runtime_logic_map.pdf) — **7 页 A4 横向**，**2,381,397 bytes**；SHA-256 `abbecfd8d5e4f55092e0259b54eca02c60c44bdc79db3fcf4ed8d0e947a26390`。

导出校验记录：7 个标签均访问、节点点击打开检查器、悬停样式变化、页面可滚动、滚轮滚动页面且不改变缩放、手动缩放控件有效、轨迹高亮图面、0 console/page error、0 外部请求。

## Using the app / 使用方式

1. **Home**：输入任意问题或选择三条 Demo；设置运行模式、四种个性化模式、每轮背景授权开关、最大 0–2 补充轮与可选预算。  
2. **Council Chamber**：观察七阶段、真实评审连接线和专家状态；点击专家展开独立发现、证据、不确定性、模型调用与 `ContextManifest`。可编辑席位；变更只作用于后续动作。  
3. **Review**：查看匿名交叉评审、八类偏见、分歧、自适应决策、模型比较与特殊动作；`Compare Models` 显式调用解盲端点。  
4. **Report**：阅读综合报告、少数派、遗漏方向、证据分层、Before/After 排序与身份揭示；下载 Markdown 或用浏览器打印 PDF。  
5. **History**：仅显示显式保存的记录，支持重开、重命名、删除与清空。  
6. **Preferences**：管理偏好、背景、硬约束、评价优先级、当前立场与资料授权；每次运行另有独立 `use_saved_context` 开关。  
7. **Manual Comparison**：粘贴多平台回答，查看结构启发式与人工评分入口；可选用真实 Provider 做自动评审，或用明确标注的 Demo 辅助。  
8. **Settings**：查看后端配置、模型目录、参数、价格可用性与最近连通性测试收据；主动点击测试才调用 Provider，浏览器从不接收密钥。

## Course theory mapping / 课程理论映射

| 关键词 | 在 THE COUNCIL 中的实现 | 诚实边界 |
|---|---|---|
| **AI Agent** | 目标、角色上下文、结构化输出、可审查决策记录 | 专家是 AI 模拟专业角色，不是真人 |
| **Autonomy** | Chair 在 0–2 轮与预算内选择补充/加专家/提问/停止 | 非开放式自循环；需要时停止并保留分歧 |
| **Reactivity** | 对任务、评审 flags、预算、Provider 错误与用户动作作响应 | 轮询运行，不是持续后台自主代理 |
| **Proactivity** | Chair 主动请求补充；Explorer 主动寻找遗漏 | 只在明确阶段与预算内发生 |
| **Social Ability** | 匿名交叉评审、角色互动、Chair 协调 | 仅由 4 位常驻评审轮转抽样，每人 ≤2 份回答 |
| **Delegation** | 动态选角、Provider/模型路由、有界 fallback | 失败可见；fallback 成功仍保留 `fallback_from` 并触发 `partial/degraded` 标记；失败节点不伪装成成功 |
| **Collaboration** | 独立发现 → 匿名质询 → 偏见审计 → 自适应补充 → 综合 | 不投票抹平分歧 |
| **Human Agency** | 逐次授权、显式保存、个性化控制、Compare Models、少数派与反证条件 | 不替用户作最终决定 |
| **Agentic Loop** | Plan（解释+组队）→ Research（当前材料+证据条件）→ Draft & Criticize（盲评+匿名评审+审计）→ Refine（补充与综合） | **没有外部检索、工具执行、长期记忆或开放式循环** |

完整映射、每一步输入/输出与参考实现见 [`AGENT_WORKFLOW.md`](AGENT_WORKFLOW.md) 和 `runtime-logic-map.html` 的第 7 个场景。

## Real API keys / 真实 API 密钥

```bash
cp .env.example .env
```

只在本地 `.env` 填写 `OPENAI_API_KEY` 和/或 `DEEPSEEK_API_KEY`，重启后端。密钥只由 Python 后端读取，不写入前端、浏览器存储、SQLite、日志、收据或 Git。

- `single_model` 需要至少一个已配置真实 Provider；
- `multi_model` 需要至少两个已配置模型端点；
- `manual` 可显式选择 Demo 辅助；配置真实 Provider 后可做自动交叉评审，但**跳过独立盲评与执行式补充轮**；
- 先到 Settings 主动测试连接，再选择真实模式运行；测试验证 provider 目录 `/models` 可达，不等于特定模型生成一定成功；
- 未配置价格表时费用显示不可用；系统不会自动发起付费调用；
- 真实 OpenAI/DeepSeek 路径在自动化测试中用 mock 端点验证；本构建未用付费 Key 实测。

## Verification / 验证命令

```bash
npm run build
npm test
./.venv/bin/pytest -q server/tests
npx playwright test
./scripts/evaluation-smoke.sh
node artifacts/map/qa.mjs
node artifacts/map/export-static.mjs
```

最新真实结果、截图范围与剩余风险见 [`docs/QA_REPORT.md`](docs/QA_REPORT.md)。评估 smoke test 只生成合成夹具，不访问付费 API。

## Documentation / 文档

- [ARCHITECTURE.md](ARCHITECTURE.md) — 技术架构、状态流、安全、存储与权衡
- [AGENT_WORKFLOW.md](AGENT_WORKFLOW.md) — 七阶段编排、上下文隔离、证据/少数派规则与理论映射
- [DEMO_GUIDE.md](DEMO_GUIDE.md) — 可执行 10 分钟课堂演示与 Q&A
- [EVALUATION.md](EVALUATION.md) — 预注册比较设计、rubric、离线 harness 与实跑自检
- [API_CONTRACT.md](API_CONTRACT.md) — REST 契约、状态、错误码、保存与解盲语义
- [runtime-logic-map.html](runtime-logic-map.html) — 单文件离线全景运行逻辑图
- [docs/QA_REPORT.md](docs/QA_REPORT.md) — 实际自动化/浏览器/图面 QA 结果与限制

## Important limitations / 重要边界

- Demo 与 Manual assisted 输出是**模拟**；不能用于证明模型能力、课程研究发现或“多 Agent 优于单模型”。  
- 当前没有外部检索；只把当前用户提示 `user_input/current_prompt` 视为可信内部来源，公开匿名回答会移除 `source_id`；即使有内部锚点也仍需人工核验其内容。  
- 系统展示的是结构化决策摘要、证据与文本依据，不要求展示模型隐藏 chain-of-thought。  
- 多 Agent 会增加调用、成本、延迟、重复与虚假分歧风险；详见 `EVALUATION.md`，结论保持条件化。  
- 这是本地单用户工具，不是多租户、医疗、法律、财务或心理治疗服务；高风险结论需合格的人与一手材料复核。  
- 真实 Provider 可用性、模型版本、价格与配额由外部决定，不能从 Demo/mock 推断。  

## Project context / 课程语境

项目面向课程评分点 **Capabilities、Practical utility、Core technology、Technical complexity、Backbone algorithms**，同时以可长期使用的个人研究工具为目标。演示路径见 [`DEMO_GUIDE.md`](DEMO_GUIDE.md)，理论与边界见 [`AGENT_WORKFLOW.md`](AGENT_WORKFLOW.md)。
