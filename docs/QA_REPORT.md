# QA Report / 验收报告

**Date / 日期**：2026-12-18 03:06–03:11 AEDT（Australia/Sydney）  
**Panorama QA & export / 全景验收与导出**：2026-12-18 完成；manifest 生成时间 `2026-12-18T05:50:24.858Z`  
**Scope / 范围**：本地 MVP、Demo 与 Manual 流程、mocked real-provider 路径、离线交互式运行逻辑图、离线评估 harness、响应式界面与可访问性基础。  
**Paid API calls during QA / 验收期间真实付费调用**：**0**。  
**Repository / 仓库状态**：当前目录不是 Git 仓库；本报告使用内容 SHA-256、测试结果与文件时间戳记录复现口径，不假设存在 commit。

> **结论 / Bottom line**：最终产品基线通过了后端、前端、构建与 13 项端到端测试；恢复后的全景运行逻辑图通过 Chromium + WebKit × 四视口 × 七场景的 56 次检查与最终静态导出校验，评估 harness 完成了合成自检。**这些结果是工程正确性与可演示性证据，不是“多 Agent 优于单模型”的实证结论。**

## 1. Automated results / 自动化结果

| Suite / 检查 | Command / 命令 | Final result / 最终结果 |
|---|---|---|
| Backend unit + API + mocked provider workflows | `./.venv/bin/pytest -q server/tests` | **52 passed**, 1 warning, **3.27s** |
| Frontend unit / utility tests | `npm test` | **3 files, 12 passed**, 305ms |
| TypeScript + production build | `npm run build` | **Passed**; `tsc -b` + Vite 7.3.8, **2,015 modules**, built in **1.47s** |
| Browser E2E, Chromium + WebKit/Safari + responsive | `npx playwright test` | **13 passed**（frontend 冻结后的权威最终结果） |
| Offline runtime-logic map QA | `node artifacts/map/qa.mjs` | **Exit 0**; Chromium + WebKit × 4 viewports × 7 scenes = **56 checks passed** |
| Panorama static export | `node artifacts/map/export-static.mjs` | **Exit 0**; standalone HTML + 5280×2960 PNG + 7-page PDF + manifest |
| Offline evaluation harness | `./scripts/evaluation-smoke.sh` | **Exit 0**; 12 tasks, 60 synthetic runs, 5 conditions, `empirical_claim_allowed=false` |
| Python dependency consistency | `./.venv/bin/python -m pip check` | **No broken requirements found** |

The only backend warning is a third-party Starlette deprecation notice about `TestClient` + `httpx`; it does not fail a test or change runtime behaviour.

最终 E2E 由协调中的 frontend QA 在服务冻结后执行；文档/地图代理没有重复运行 E2E，以避免端口与运行中服务相互干扰，本报告仅记录该次权威的 **13/13 passed** 结果。报告产物位于 `playwright-report/index.html`。

## 2. Browser E2E coverage / 浏览器端到端覆盖

13 个 Playwright 测试由 `tests/e2e/council.spec.ts`（10）、`tests/e2e/responsive.spec.ts`（2）与 `tests/e2e/safari.spec.ts`（1）组成：

- Home 空输入/超长输入校验、重复提交阻止、Demo 提问到报告与 Markdown 导出；
- 三个预置课堂 Demo 均能走完 Chamber → Review → Report；
- Compare Models 默认保持密封，只有显式调用才解盲；键盘切换主标签可用；
- 六个特殊动作通过后端执行；`remove_bias` 创建隔离的 Zero Context 子会话；
- Manual 比较：词法启发式、人工比较、Manual session、仅显式请求后显示模型比较；
- History 仅显示显式保存记录，支持刷新后保留、重命名、删除与清空；
- Settings 状态真实、真实模式受连通性收据门禁、主题/语言本地持久化；
- API 中断与不存在记录时诚实失败，不在运行态泄露 History 导航；
- 已保存档案 `consent_to_use=true` 也不会自动注入；Home/Manual 每次必须显式勾选 `use_saved_context`；
- Objective First Before/After 候选集合相等、排序完整、双 hash 一致；
- 八条路由在 `1440 / 1280 / 1024 / 390px` 下无横向溢出；
- 移动端抽屉焦点陷阱、Escape 关闭、焦点恢复与运行态隐藏 History；
- WebKit/Safari 引擎核心流程从 Home 到 Chamber 再到 Report。

## 3. Offline architecture atlas / 离线运行逻辑图

目标文件：`runtime-logic-map.html`，直接在浏览器中打开；单文件、无 CDN、无外部请求。

**Final QA status / 最终验收状态：Passed（已通过）**。`node artifacts/map/qa.mjs` 退出码 0；结果见 `artifacts/map/qa-report.json` 与 `artifacts/map/qa.log`。

### 场景与结构 / Scenes and structure

| Tab | Heading | Nodes / Edges |
|---|---|---:|
| `overview` | 全景架构 | 23 / 19 |
| `loop` | 七阶段闭环 | 10 / 10 |
| `agents` | Agent 与上下文 | 18 / 16 |
| `providers` | Provider 与错误 | 18 / 13 |
| `personal` | 个性化与授权 | 14 / 13 |
| `data` | 数据与接口 | 23 / 19 |
| `theory` | 课程理论映射 | 16 / 16 |

### 验收断言 / Verified assertions

- **浏览器与尺寸**：Chromium + WebKit 分别在 desktop `1440×1000`、laptop `1280×800`、tablet `1024×768`、mobile `390×844` 下运行，每个组合遍历全部 7 场景，共 **56 次场景检查**；所有场景节点/边数量保持上表完整。
- **结构完整性**：**0** console/page error、**0** 外部请求、**0** 页面横向溢出、**0** 悬挂边/重复。
- **原生滚动与缩放隔离**：滚轮（Chromium）或 `PageDown`（WebKit）可滚动页面；页面滚动不改变相机，缩放保持 `100%`；手动放大到 `120%` 后再次滚动，zoom 与 transform 仍保持不变。
- **手动视图控制**：工具栏手动缩放与适应画布按钮均生效。
- **交互**：悬停、点击、键盘操作、inspector、关系跳转与轨迹推进均通过。
- **移动端全景**：390px 下使用 `1040px` 内部横向滚动全景画布，而非把整图缩小或裁切；页面本身无横向溢出。
- **当前场景 SVG 导出**：所有浏览器/尺寸组合均成功导出。

**Updated artifacts / 更新产物**：`artifacts/map/qa.mjs`、`artifacts/map/export-static.mjs`、`artifacts/map/qa-report.json`、`artifacts/map/qa.log`、`artifacts/map/export-static.log`。

## 4. Evaluation harness self-check / 评估 harness 自检

命令：`./scripts/evaluation-smoke.sh`，退出码 0。实际输出摘要：

```text
Evaluation harness smoke test passed: 12 tasks, 60 synthetic runs, grounding/retention/receipt guards, ratings and fact-check ingestion, CLI pipeline.
Wrote evaluation/results/self-check-runs.json
Wrote evaluation/results/self-check-analysis.json
Wrote evaluation/results/self-check-analysis.md
Self-check complete: 60 synthetic runs, 5 conditions; empirical_claim_allowed=False
```

验收内容：

- `evaluation/tasks.json` 含 12 个冻结任务；`evaluation/rubric.csv` 含 7 项 rubric；自检覆盖 `B0 / B1 / M1 / M2 / H1` 五个条件。
- 验证了输入/来源绑定、Objective First 候选保留、显式 receipt 门禁、匿名评分 CSV 与 fact-check CSV 导入、分析器 CLI 与机器可读输出。
- `self-check-analysis.json` 中 `quality_control.empirical_claim_allowed=false`、`contains_synthetic_runs=true`、`ratings_supplied=false`、`fact_checks_supplied=false`。
- 缺少人工评分与事实核验记录时，accuracy、细致 evidence quality 与人类判断指标保持不可用/null，不填入伪造分数；缺失成本保持 null，不当作 0。
- **解释边界**：自检只证明 harness 可执行与护栏有效；合成数据不证明任何真实模型能力，也不支持“多 Agent 优于单模型”的结论。

输出文件：`evaluation/results/self-check-runs.json`、`self-check-analysis.json`、`self-check-analysis.md`；最终日志另存于 `artifacts/map/evaluation-smoke-final.log`。

## 5. Product visual inspection / 产品视觉检查

- `artifacts/final/` 保存 **34 张** 最终产品截图：八条路由（Home、Chamber、Review、Report、History、Preferences、Settings、Manual）在 `1440×1000`、`1280`、`1024`、`390×844` 的 32 张，加上深色 Home 1440 与 Safari Report 1440。
- 本轮人工复核了 `home-1440.png`、`review-1440.png`、`home-dark-1440.png` 与 `report-390.png`：刊物的衬线/无衬线层级、留白、状态标签与运行控制信息清晰；深色模式对比可读；390px 报告区可正常上下滚动阅读。
- 自动化 E2E 另行验证八条路由在四个视口的横向溢出为 0，并验证移动端导航抽屉的焦点管理；没有把未做的逐像素回归或 axe 扫描写成已通过。

## 6. Implemented contract & truthfulness checks / 契约与真实性核对

本轮源码、测试、文档与地图已对齐以下最终行为：

- **逐次授权**：`use_saved_context` 默认 `false`；档案 `consent_to_use=true` 不是自动注入许可；`ContextManifest` 说明注入与扣留内容。
- **显式保存**：运行中只在内存；`POST /api/sessions/{id}/save` 后才进入 History；`GET /api/sessions` 只列已保存记录；清空历史不中止内存 run。
- **主动连通性测试**：`GET /api/settings` 不自动探测；`POST /api/providers/test` 才对真实 Provider 做目录级 `/models` 探测，并以 `(provider, "*")` 保存带 TTL 的 `provider_catalog` 收据；Demo/Manual 不联网。
- **Objective First 硬校验**：冻结候选集并记录 `baseline_option_ids / after_option_ids / set_equal / restored_option_ids / removed_unknown_ids / baseline_hash / after_hash / verified_preserved_count / total`；测试覆盖恶意模型输出删改选项后的程序化恢复。
- **双层匿名与显式解盲**：普通活跃 `public_session_view` 移除私有 `_` 键，遮罩评审/关系、调用台账、事件/错误和模型比较来源；`Compare Models`（`GET /api/sessions/{id}/compare-models`）或终态报告才显式揭示。明确例外为 `experts[].assigned_provider / assigned_model` 与 Manual 用户填写的平台标签。
- **结构化失败**：`model_calls` 保留 `stage / requested_* / actual_* / status / fallback_from / latency_ms / estimated_cost / error`；fallback 成功节点仍为 `complete`，但失败节点、fallback、失败 probe、阶段降级或个人化重排降级使 session 诚实标为 `partial`；全部独立节点失败才为 `failed`。
- **预算与自适应停止**：`budget.limits / used`、重复请求去重、证据增益判断与 `stop_record` 均进入终态。
- **证据与少数派**：内部 anchor 为 `{source_type, source_id, locator}`；当前只有 `user_input/current_prompt` 属可信内部来源；无可信来源的 `verified_fact` 降级为未核实；公开匿名评审移除 `source_id`；有依据的少数派按硬规则保留。
- **Manual 与特殊动作边界**：Manual real 跳过独立盲评与执行式补充轮；特殊动作与 reopen 主要追加 `special_rounds`、新专家/子会话或重审记录，不声称自动重写全部报告章节。
- **课程理论映射**：AI Agent、Autonomy、Reactivity、Proactivity、Social Ability、Delegation、Collaboration、Human Agency、Agentic Loop 已在 README、AGENT_WORKFLOW 与地图第 7 场景中明确对应真实机制和边界；不把理论映射宣称为已验证的人类赋能效果。

后端 52 项测试覆盖：密钥/CORS 不泄露、真实 Provider 门禁与收据、逐次授权、显式保存/清空/重启语义、Objective First 恢复、运行态匿名遮罩与显式揭示、结构化空输出与失败评审、证据 anchor 降级、少数派重整合、重复请求与无进展停止、预算不超额、M1/M2 公平 probe、单席失败、主模型失败 fallback、全部独立失败不伪造、429/5xx/timeout/401/JSON-mode 回退与脱敏。

## 7. Issues fixed / strengthened during this QA cycle / 本轮修复与加固

1. **全景地图恢复**：图面恢复为 1320 × 740 SVG 全景；浏览器负责正常页面滚动，滚轮不触发缩放，手动缩放按钮保留，轨迹仅更新节点与边高亮并保持视口位置。
2. **全景版验收与导出**：最终 QA 以 56 次场景检查覆盖 Chromium/WebKit 与四尺寸，并重新生成 HTML、PNG、PDF 与 manifest；README 与本报告已同步最终结果。
3. **文档/地图契约漂移**：统一为最终实现的逐次授权、显式保存、目录级收据、活跃遮罩例外、Manual 边界、追加式特殊动作、证据/预算/部分失败语义。
4. **课程理论映射缺失**：新增独立第 7 场景，完整覆盖九个关键词，同时显式标出无检索、无工具执行、无长期记忆、无开放式循环。
5. **可重复评估能力**：新增离线任务集、rubric、运行器、分析器、smoke test 与固定哈希；不依赖 API Key，也不会自动发起付费调用。

## 8. Provider verification boundary / 真实 Provider 验证边界

OpenAI 与 DeepSeek HTTP 适配器已通过确定性 mocked 兼容端点和后端测试验证：成功、429/5xx/timeout 重试、401 不重试、JSON-mode 回退与修复、用量/可选成本、脱敏错误、单席失败与 truthful fallback。**本构建没有使用真实付费 API Key 做外部实调。**

需要真实 Provider 时，安全步骤是：

1. 将 `.env.example` 复制为 `.env`，只在本地后端环境变量中填写 Key，并重启后端；
2. 在 Settings 主动点击测试，确认返回带 `scope:"provider_catalog"` 的未过期收据；
3. 明确选择真实 Provider、运行模式、逐次上下文授权与预算，再主动创建短任务；
4. 检查 `model_calls`、fallback/partial、延迟、Token 与可选成本；
5. 不把目录连通当作生成必然成功，不把 mock 结果当作真实 Provider 质量证据。

## 9. Remaining risks & unverified items / 剩余风险与未验证项

- **无真实付费实调**：OpenAI/DeepSeek 的外部可用性、配额、当前模型名、价格与真实回答质量未在本机验证；缺少价格表时费用保持不可用。
- **无外部检索/事实核验**：模型不能浏览、检索或执行工具；内部 anchor 只表示材料位置；报告中的事实仍需人工核验。
- **评估尚无实证结论**：尚无独立双人盲评、fact-check 完成后分析与真实 Provider 对比；Demo 与 synthetic self-check 均不可用于证明多 Agent 更优。
- **没有人类实验**：没有证据证明该系统让用户更独立或更少受确认偏误影响；这是课程/长期研究的验证问题。
- **运行态品牌边界是设计性例外**：普通活跃视图仍保留 `experts[].assigned_provider / assigned_model` 与 Manual 平台标签；不能把系统表述为运行期绝对零品牌暴露。显式运行中调用 Compare Models 可解盲，但随后普通 GET 仍遮罩。
- **本地单用户存储**：SQLite WAL + JSON payload 面向单本地进程/单用户；本地数据库未加密，保存的服务端快照可能包含 `_private_identity_map` 和重审状态；不应作为并发多用户部署。
- **偏见审计是模型介导的定性判断**：可能漏报或提出合理但错误的偏见线索；系统不生成无依据的精确偏见百分比。
- **特殊动作边界**：Manual real、special actions 与 reopen 主要追加记录或子会话，不等于自动重写全部报告章节；UI/文档不得暗示超出实际行为的自动化。
- **可访问性范围**：产品 UI 与当前全景地图已验证键盘操作、移动端抽屉/横向全景与 responsive 溢出；未运行 axe/WCAG 全量审计。
- **打印 PDF**：Markdown 导出与浏览器打印路径已实现；最终纸张尺寸下的分页没有自动逐页验证，正式提交前应在目标浏览器预览。
- **稳定性**：未执行长时间 soak、并发压测或跨机器恢复测试；外部 Provider 的延迟/失败分布只能由真实运行收集。

## 10. Reproduce / 复现命令

```bash
# 后端与依赖
./.venv/bin/pytest -q server/tests
./.venv/bin/python -m pip check

# 前端单测与构建
npm test
npm run build

# E2E（需按 README 启动/配置服务；本轮权威结果为 13 passed）
npx playwright test

# 全景地图 QA
node artifacts/map/qa.mjs

# 全景静态导出与校验
node artifacts/map/export-static.mjs

# 离线评估 harness（Demo/synthetic，不产生付费调用）
./scripts/evaluation-smoke.sh
```

## 11. Static export bundle / 静态导出包

`node artifacts/map/export-static.mjs` 退出码 0；`exports/export-manifest.json` 的 `generated_at` 为 `2026-12-18T05:50:24.858Z`，记录 `layout: panorama`、`page_scroll: native-browser-scroll`、`wheel_zoom_disabled: true`、`manual_zoom_controls_kept: true`。

| File | Result |
|---|---|
| `exports/THE_COUNCIL_runtime_logic_map.html` | **192,829 bytes**；CSS/JS/SVG 全内联、单文件、0 个外部资源引用；`layout: panorama`；SHA-256 `50c652722b594e76b74196dbce0a06a420e29f21e56869b7e34827dafebc5571` |
| `exports/THE_COUNCIL_runtime_logic_map.png` | **5280 × 2960**，**1,125,346 bytes**；SHA-256 `2c21fc24ff7f5b75658bc6e786b858830f7bedd8e76eac7d49f2c5b570bf5de4` |
| `exports/THE_COUNCIL_runtime_logic_map.pdf` | **7 页 A4 横向**，**2,381,397 bytes**；SHA-256 `abbecfd8d5e4f55092e0259b54eca02c60c44bdc79db3fcf4ed8d0e947a26390` |
| `exports/export-manifest.json` | 最终全景导出清单、尺寸、校验结果与上述 SHA-256 |

导出脚本实际校验：`htmlIsSingleFile=true`、访问 7 个标签、节点点击打开 inspector、悬停样式变化、页面可滚动、滚轮滚动页面且不改变缩放、手动缩放控件有效、轨迹高亮图面、0 console/page error、0 外部请求。

## 12. Reproducibility hashes / 复现哈希

以下为最终已核实快照的内容 SHA-256（完整导出哈希亦见第 11 节）：

| File | SHA-256 |
|---|---|
| `runtime-logic-map.html` | `50c652722b594e76b74196dbce0a06a420e29f21e56869b7e34827dafebc5571` |
| `ARCHITECTURE.md` | `48568bb5e94f2c087d8d5aae8e99f6fded5b922cd81c805ca216585d9d1e9ebf` |
| `AGENT_WORKFLOW.md` | `7950100cc867f19cce02c0ba16f839cf39b8caf7a411be5878399910f91a9483` |
| `DEMO_GUIDE.md` | `2798ca5974656e81a913d6b03e9b3b1684d2a31c24ccec255b24532056315b06` |
| `EVALUATION.md` | `8ab89aaa2601433834da9fab9a7dc2307f0b65af73501fde5d861510891a5389` |
| `API_CONTRACT.md` | `00a43acc44ef7bedf504f7baf1f6fac9a8ab1f7a4afb2cc42cc0978fc2defb98` |
| `evaluation/tasks.json` | `7b803a501efe11529aac73fbed98e745ac6df8a19b3c3f9365d0f3611a41fcbd` |
| `evaluation/rubric.csv` | `07c658834b934966434241374b67f428446d304dd1e10e6004a2ac5e6a925dc8` |
| `evaluation/results/self-check-analysis.json` | `7ec9b970dce064f8399114d6b718a252d5a603ff941cff50446884e3251fd7e0` |

最终全景 manifest 生成时间：`2026-12-18T05:50:24.858Z`（即 AEDT 16:50:24.858）；评估自检分析生成时间：`2026-12-17T16:13:49.741398Z`（即 AEDT 03:13:49）。
