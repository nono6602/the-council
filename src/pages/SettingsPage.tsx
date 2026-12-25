import {
  Activity,
  ArrowRight,
  BookOpenText,
  Check,
  CheckCircle2,
  CircleDollarSign,
  Clock3,
  CloudOff,
  Code2,
  Cpu,
  Database,
  KeyRound,
  Layers3,
  LockKeyhole,
  RefreshCw,
  ServerCog,
  ShieldCheck,
  SlidersHorizontal,
  TerminalSquare,
  Thermometer,
  Timer,
  Unplug,
  X,
} from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import {
  Badge,
  Button,
  DemoBadge,
  ErrorState,
  PageLoader,
  cx,
} from "../components/ui";
import { api, errorMessage } from "../lib/api";
import { useApp } from "../lib/app-context";
import { formatDate } from "../lib/format";
import type { ProviderStatus, SettingsResponse } from "../types";

const providerCopy: Record<
  ProviderStatus["id"],
  {
    zh: string;
    en: string;
    descriptionZh: string;
    descriptionEn: string;
    icon: React.ReactNode;
  }
> = {
  openai: {
    zh: "OpenAI",
    en: "OpenAI",
    descriptionZh: "通过后端 Chat Completions 适配器进行独立角色调用与模型探查。",
    descriptionEn: "Independent role calls and model probes through the backend Chat Completions adapter.",
    icon: <Cpu size={19} aria-hidden="true" />,
  },
  deepseek: {
    zh: "DeepSeek",
    en: "DeepSeek",
    descriptionZh: "与 OpenAI 兼容的独立 Provider；模型与 Key 只由后端读取。",
    descriptionEn: "An independent OpenAI-compatible provider; model and key are read only by the backend.",
    icon: <Layers3 size={19} aria-hidden="true" />,
  },
  demo: {
    zh: "Demo 模拟引擎",
    en: "Demo simulation engine",
    descriptionZh: "使用明确标识的预设与本地模拟内容，展示完整流程，不产生 API 费用。",
    descriptionEn: "Clearly labelled presets and local simulation run the complete workflow without API spend.",
    icon: <SparkIcon />,
  },
  manual: {
    zh: "人工比较",
    en: "Manual comparison",
    descriptionZh: "导入其他平台的原始回答，并排比较；支持人工评分与可选自动质询。",
    descriptionEn: "Paste responses from other platforms for side-by-side review, human ratings and optional automated critique.",
    icon: <BookOpenText size={19} aria-hidden="true" />,
  },
};

function SparkIcon() {
  return (
    <svg width="19" height="19" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path
        d="M12 2.8l1.8 6.1 6.2 1.9-6.2 1.8L12 18.8l-1.8-6.2L4 10.8l6.2-1.9L12 2.8Z"
        stroke="currentColor"
        strokeWidth="1.5"
        strokeLinejoin="round"
      />
      <circle cx="19" cy="18.5" r="1.5" fill="currentColor" />
    </svg>
  );
}

function ConnectionBadge({ provider }: { provider: ProviderStatus }) {
  const { choose } = useApp();
  if (provider.id === "demo" || provider.id === "manual") {
    return (
      <Badge tone="moss">
        <span className="settings-status-dot settings-status-dot--local" />
        {choose("本地可用", "Available locally")}
      </Badge>
    );
  }
  if (!provider.configured || provider.status === "unconfigured") {
    return (
      <Badge tone="outline">
        <span className="settings-status-dot settings-status-dot--off" />
        {choose("未配置", "Not configured")}
      </Badge>
    );
  }
  if (provider.status === "connected") {
    return (
      <Badge tone="moss">
        <CheckCircle2 size={11} aria-hidden="true" />
        {choose("连接已验证", "Connection verified")}
      </Badge>
    );
  }
  if (provider.status === "failed") {
    return (
      <Badge tone="danger">
        <Unplug size={11} aria-hidden="true" />
        {choose("连接测试失败", "Connection test failed")}
      </Badge>
    );
  }
  return (
    <Badge tone="ochre">
      <Clock3 size={11} aria-hidden="true" />
      {choose("已配置 · 尚未测试", "Configured · untested")}
    </Badge>
  );
}

function CapabilityRow({
  labelZh,
  labelEn,
  demo,
  real,
  manual,
}: {
  labelZh: string;
  labelEn: string;
  demo: string | boolean;
  real: string | boolean;
  manual: string | boolean;
}) {
  const { choose } = useApp();
  const render = (value: string | boolean) => {
    if (value === true) {
      return (
        <span className="capability-yes">
          <Check size={12} aria-hidden="true" />
          {choose("支持", "Yes")}
        </span>
      );
    }
    if (value === false) {
      return (
        <span className="capability-no">
          <X size={12} aria-hidden="true" />
          {choose("不支持", "No")}
        </span>
      );
    }
    return <span className="capability-text">{value}</span>;
  };
  return (
    <tr>
      <th scope="row">{choose(labelZh, labelEn)}</th>
      <td>{render(demo)}</td>
      <td>{render(real)}</td>
      <td>{render(manual)}</td>
    </tr>
  );
}

export function SettingsPage() {
  const { choose, locale, toast } = useApp();
  const [settings, setSettings] = useState<SettingsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState("");
  const [reloadKey, setReloadKey] = useState(0);
  const [testingProvider, setTestingProvider] = useState<string | null>(null);
  const [testErrors, setTestErrors] = useState<Record<string, string>>({});
  const refreshLockRef = useRef(false);
  const testLockRef = useRef(false);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError("");
    api
      .getSettings()
      .then((response) => {
        if (!cancelled) setSettings(response);
      })
      .catch((caught) => {
        if (!cancelled) setError(errorMessage(caught));
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [reloadKey]);

  async function refresh() {
    if (refreshLockRef.current) return;
    refreshLockRef.current = true;
    setRefreshing(true);
    try {
      const response = await api.getSettings();
      setSettings(response);
      setTestErrors({});
      toast(
        choose(
          "已重新读取本地状态；此操作不会自动请求服务商。",
          "Local status refreshed; this action does not contact providers automatically.",
        ),
        "success",
      );
    } catch (caught) {
      toast(errorMessage(caught), "error");
    } finally {
      refreshLockRef.current = false;
      setRefreshing(false);
    }
  }

  async function testConnection(provider: ProviderStatus) {
    if (testLockRef.current || provider.id === "demo" || provider.id === "manual") return;
    testLockRef.current = true;
    setTestingProvider(provider.id);
    setTestErrors((current) => {
      const next = { ...current };
      delete next[provider.id];
      return next;
    });
    try {
      const result = await api.testProvider({
        provider: provider.id,
        model: provider.models[0]?.id,
      });
      const lastTest = {
        provider: result.provider,
        model: result.model,
        status: result.status,
        latency_ms: result.latency_ms,
        tested_at: result.tested_at,
        expires_at: result.expires_at,
        error: result.error ?? null,
      };
      setSettings((current) =>
        current
          ? {
              ...current,
              providers: current.providers.map((item) =>
                item.id === provider.id
                  ? { ...item, status: result.status, last_test: lastTest }
                  : item,
              ),
            }
          : current,
      );
      if (result.status === "connected") {
        toast(
          choose(
            `${provider.name} 连接已验证，真实模式现已解锁。`,
            `${provider.name} connection verified; live modes are now unlocked.`,
          ),
          "success",
        );
      } else {
        const message =
          result.error ||
          choose("服务商返回失败状态。", "The provider returned a failed status.");
        setTestErrors((current) => ({ ...current, [provider.id]: message }));
        toast(message, "error");
      }
    } catch (caught) {
      const message = errorMessage(caught);
      setTestErrors((current) => ({ ...current, [provider.id]: message }));
      toast(message, "error");
    } finally {
      testLockRef.current = false;
      setTestingProvider(null);
    }
  }

  if (loading) {
    return <PageLoader label={choose("正在检查本地与 Provider 状态…", "Checking local and provider status…")} />;
  }
  if (error || !settings) {
    return (
      <ErrorState
        title={choose("无法读取系统设置", "System settings are unavailable")}
        message={error || choose("后端没有返回设置。", "The backend returned no settings.")}
        retry={() => setReloadKey((value) => value + 1)}
      />
    );
  }

  const configuredLive = settings.providers.filter(
    (provider) =>
      provider.configured && provider.id !== "demo" && provider.id !== "manual",
  ).length;
  const connectedLive = settings.providers.filter(
    (provider) =>
      provider.id !== "demo" &&
      provider.id !== "manual" &&
      provider.configured &&
      provider.status === "connected",
  ).length;
  const failedLive = settings.providers.filter(
    (provider) =>
      provider.id !== "demo" &&
      provider.id !== "manual" &&
      provider.configured &&
      provider.status === "failed",
  ).length;

  return (
    <div className="settings-page">
      <div className="editorial-container settings-shell">
        <header className="page-hero page-hero--settings">
          <div>
            <div className="page-hero__index">
              <span>SYSTEM</span>
              <i />
              <p className="eyebrow">{choose("模型与系统设置 / PROVIDERS", "PROVIDERS & SYSTEM")}</p>
            </div>
            <h1>
              {choose("工具要克制，", "Quiet tools.")}
              <br />
              <em>{choose("边界要诚实。", "Honest boundaries.")}</em>
            </h1>
          </div>
          <div className="page-hero__aside">
            <p>
              {choose(
                "这里只展示后端确认的状态，不接受密钥输入，也不会自动探测网络。真实模式必须由你点击“测试连接”并通过后才会解锁；测试本身可能向服务商发出一次轻量只读请求，但不生成内容。Demo 与人工比较始终可用。",
                "This page reflects backend-confirmed status only. It never accepts keys in the browser or probes the network automatically. Live modes unlock only after you click “Test connection” and it succeeds; that test may send a lightweight read-only provider request without generating content. Demo and manual comparison always remain available.",
              )}
            </p>
            <div className="settings-connection-summary">
              <span className={cx("live-dot", connectedLive > 0 && "is-live")} />
              {connectedLive > 0
                ? choose(
                    `${connectedLive} 个连接已验证 · ${configuredLive} 个已配置`,
                    `${connectedLive} connection(s) verified · ${configuredLive} configured`,
                  )
                : failedLive > 0
                  ? choose(
                      `${failedLive} 个连接测试失败 · ${configuredLive} 个已配置`,
                      `${failedLive} connection test(s) failed · ${configuredLive} configured`,
                    )
                : configuredLive > 0
                  ? choose(
                      `${configuredLive} 个已配置 · 尚未通过连接测试`,
                      `${configuredLive} configured · connection not yet verified`,
                    )
                : choose("当前为本地 Demo / 人工可用状态", "Local Demo / manual mode available")}
            </div>
          </div>
        </header>

        <div className="settings-toolbar">
          <div>
            <p className="eyebrow">{choose("连接状态", "Connection status")}</p>
            <h2>{choose("先测试，再允许真实调用", "Test first, then allow live calls")}</h2>
            <p className="settings-toolbar__hint">
              {choose(
                "“重新读取状态”只读取后端当前缓存，不访问外部网络；只有每张真实 Provider 卡片上的“测试连接”会发起轻量检查。",
                "“Refresh status” only reloads backend state and makes no external request. Only “Test connection” on a real provider card sends a lightweight check.",
              )}
            </p>
          </div>
          <Button loading={refreshing} onClick={() => void refresh()}>
            <RefreshCw size={14} aria-hidden="true" />
            {choose("重新读取状态", "Refresh local status")}
          </Button>
        </div>

        <div className="provider-grid">
          {settings.providers.map((provider) => {
            const copy = providerCopy[provider.id];
            const local = provider.id === "demo" || provider.id === "manual";
            const lastTest = provider.last_test ?? null;
            const inlineTestError = testErrors[provider.id];
            return (
              <article
                className={cx(
                  "provider-card",
                  provider.configured && !local && "provider-card--live",
                  provider.status === "failed" && "provider-card--failed",
                  local && "provider-card--local",
                )}
                key={provider.id}
              >
                <header>
                  <span className="provider-card__icon">{copy.icon}</span>
                  <div>
                    <h3>{choose(copy.zh, copy.en)}</h3>
                    <ConnectionBadge provider={provider} />
                  </div>
                  {provider.id === "demo" ? <DemoBadge label="FREE" /> : null}
                </header>
                <p>{choose(copy.descriptionZh, copy.descriptionEn)}</p>
                {!local ? (
                  <>
                    <div className="provider-card__endpoint">
                      <span>{choose("后端端点", "Backend endpoint")}</span>
                      <code>{provider.base_url || "—"}</code>
                    </div>
                    <div className="provider-card__capabilities">
                      <span>
                        <Thermometer size={12} aria-hidden="true" />
                        Temperature{" "}
                        {provider.supports_temperature
                          ? choose("支持", "supported")
                          : choose("不支持", "unsupported")}
                      </span>
                      <span>
                        <Code2 size={12} aria-hidden="true" />
                        JSON mode{" "}
                        {provider.supports_json_mode
                          ? choose("支持", "supported")
                          : choose("不支持", "unsupported")}
                      </span>
                    </div>
                    <div className="provider-test-panel">
                      <div className="provider-test-panel__copy">
                        <p className="eyebrow">{choose("连接门禁", "Connection gate")}</p>
                        <p>
                          {provider.status === "connected"
                            ? choose(
                                "已验证，首页与人工比较可启用真实模型。",
                                "Verified. Live models can now be enabled on Home and Manual.",
                              )
                            : !provider.configured
                              ? choose(
                                  "后端尚未配置密钥，无法测试或启动真实模式。",
                                  "No backend key is configured; testing and live modes are locked.",
                                )
                              : provider.status === "failed"
                                ? choose(
                                    "上次测试失败；修复配置后可重新测试。",
                                    "The last test failed. Re-test after fixing the backend configuration.",
                                  )
                                : choose(
                                    "已配置但尚未验证。测试通过前，真实模式保持锁定。",
                                    "Configured but not yet verified. Live modes stay locked until a test succeeds.",
                                  )}
                        </p>
                      </div>
                      <Button
                        size="sm"
                        loading={testingProvider === provider.id}
                        disabled={
                          !provider.configured ||
                          (testingProvider !== null && testingProvider !== provider.id)
                        }
                        title={
                          !provider.configured
                            ? choose(
                                "后端未配置此 Provider。",
                                "This provider is not configured on the backend.",
                              )
                            : undefined
                        }
                        onClick={() => void testConnection(provider)}
                      >
                        {testingProvider === provider.id ? (
                          choose("测试中…", "Testing…")
                        ) : provider.status === "connected" ? (
                          <>
                            <Check size={13} aria-hidden="true" />
                            {choose("重新测试连接", "Re-test connection")}
                          </>
                        ) : (
                          <>
                            <Activity size={13} aria-hidden="true" />
                            {choose("测试连接", "Test connection")}
                          </>
                        )}
                      </Button>
                    </div>
                    <p className="provider-test-note">
                      {choose(
                        "连接测试可能向服务商发送一次轻量只读请求，不生成回答，也不自动启动评估。",
                        "A connection test may send one lightweight read-only provider request. It generates no answer and starts no evaluation.",
                      )}
                    </p>
                    {lastTest ? (
                      <div
                        className={cx(
                          "provider-test-result",
                          lastTest.status === "connected"
                            ? "is-success"
                            : "is-failed",
                        )}
                        role="status"
                      >
                        <strong>
                          {lastTest.status === "connected" ? (
                            <CheckCircle2 size={13} aria-hidden="true" />
                          ) : (
                            <Unplug size={13} aria-hidden="true" />
                          )}
                          {lastTest.status === "connected"
                            ? choose("最近一次测试通过", "Last test passed")
                            : choose("最近一次测试失败", "Last test failed")}
                        </strong>
                        <dl>
                          <div>
                            <dt>{choose("测试时间", "Tested")}</dt>
                            <dd>
                              {lastTest.tested_at
                                ? formatDate(lastTest.tested_at, locale)
                                : "—"}
                            </dd>
                          </div>
                          <div>
                            <dt>{choose("耗时", "Latency")}</dt>
                            <dd>
                              {typeof lastTest.latency_ms === "number"
                                ? `${lastTest.latency_ms} ms`
                                : "—"}
                            </dd>
                          </div>
                          <div>
                            <dt>{choose("模型", "Model")}</dt>
                            <dd>{lastTest.model || "—"}</dd>
                          </div>
                          {lastTest.expires_at ? (
                            <div>
                              <dt>{choose("有效至", "Valid until")}</dt>
                              <dd>{formatDate(lastTest.expires_at, locale)}</dd>
                            </div>
                          ) : null}
                        </dl>
                        {lastTest.error || inlineTestError ? (
                          <p>{lastTest.error || inlineTestError}</p>
                        ) : null}
                      </div>
                    ) : inlineTestError ? (
                      <div className="provider-test-result is-failed" role="alert">
                        <strong>
                          <Unplug size={13} aria-hidden="true" />
                          {choose("测试请求失败", "Test request failed")}
                        </strong>
                        <p>{inlineTestError}</p>
                      </div>
                    ) : null}
                  </>
                ) : null}
                {provider.models.length ? (
                  <div className="provider-models">
                    <p className="eyebrow">
                      {choose("可用模型", "Available models")} · {provider.models.length}
                    </p>
                    <div className="provider-model-list">
                      {provider.models.map((model) => (
                        <div className="provider-model" key={model.id}>
                          <div>
                            <strong>{model.name}</strong>
                            <code>{model.id}</code>
                          </div>
                          <div>
                            <span>{model.context_label}</span>
                            {local ? (
                              <Badge tone="moss">{choose("本地", "Local")}</Badge>
                            ) : model.pricing_available ? (
                              <Badge tone="ochre">
                                {model.currency} {model.input_per_million} / {model.output_per_million}
                                <span className="sr-only"> per million tokens</span>
                              </Badge>
                            ) : (
                              <Badge tone="outline">
                                {choose("价格未配置", "Pricing unavailable")}
                              </Badge>
                            )}
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                ) : (
                  <div className="provider-empty-models">
                    <CloudOff size={15} aria-hidden="true" />
                    <span>
                      {choose(
                        "在项目根目录 `.env` 中配置密钥后重启后端。",
                        "Add the key to `.env` at the project root and restart the backend.",
                      )}
                    </span>
                  </div>
                )}
                <footer>{provider.note}</footer>
              </article>
            );
          })}
        </div>

        <div className="settings-layout">
          <div className="settings-main">
            <section className="settings-section">
              <div className="settings-section__head">
                <div>
                  <p className="eyebrow">{choose("生成参数", "Generation defaults")}</p>
                  <h2>{choose("由后端环境统一控制", "Controlled by backend environment")}</h2>
                </div>
                <Badge tone="outline">
                  <LockKeyhole size={10} aria-hidden="true" />
                  {choose("只读", "Read only")}
                </Badge>
              </div>
              <div className="defaults-grid">
                <div>
                  <span className="defaults-grid__icon">
                    <SlidersHorizontal size={17} aria-hidden="true" />
                  </span>
                  <small>{choose("默认补充轮数上限", "Maximum review rounds")}</small>
                  <strong>{settings.defaults.max_rounds}</strong>
                  <p>{choose("每次评估可在首页覆盖，范围 0–2。", "Overridable per run on Home, from 0–2.")}</p>
                </div>
                <div>
                  <span className="defaults-grid__icon">
                    <Thermometer size={17} aria-hidden="true" />
                  </span>
                  <small>{choose("Temperature", "Temperature")}</small>
                  <strong>{settings.defaults.temperature}</strong>
                  <p>{choose("仅在 Provider 声明支持时传递。", "Sent only when the provider declares support.")}</p>
                </div>
                <div>
                  <span className="defaults-grid__icon">
                    <Cpu size={17} aria-hidden="true" />
                  </span>
                  <small>{choose("最大输出 Tokens", "Maximum output tokens")}</small>
                  <strong>{settings.defaults.max_tokens.toLocaleString()}</strong>
                  <p>{choose("限制单次结构化生成长度。", "Bounds each structured generation.")}</p>
                </div>
                <div>
                  <span className="defaults-grid__icon">
                    <Timer size={17} aria-hidden="true" />
                  </span>
                  <small>{choose("单次请求超时", "Request timeout")}</small>
                  <strong>{settings.defaults.timeout_seconds}s</strong>
                  <p>{choose("网络失败会重试有限次数，再标记错误。", "Failures receive bounded retries before being marked as errors.")}</p>
                </div>
              </div>
              <p className="settings-env-note">
                <TerminalSquare size={14} aria-hidden="true" />
                {choose(
                  "在 `.env` 中通过 COUNCIL_MAX_ROUNDS、COUNCIL_DEFAULT_TEMPERATURE、COUNCIL_MAX_TOKENS 与 COUNCIL_REQUEST_TIMEOUT 调整。修改后需重启本地后端。",
                  "Adjust via COUNCIL_MAX_ROUNDS, COUNCIL_DEFAULT_TEMPERATURE, COUNCIL_MAX_TOKENS and COUNCIL_REQUEST_TIMEOUT in `.env`, then restart the local backend.",
                )}
              </p>
            </section>

            <section className="settings-section">
              <div className="settings-section__head">
                <div>
                  <p className="eyebrow">{choose("功能真实性矩阵", "Capability honesty matrix")}</p>
                  <h2>{choose("什么已真实运行，什么仍是模拟", "What runs live—and what is simulated")}</h2>
                </div>
              </div>
              <div className="capability-table-wrap">
                <table className="capability-table">
                  <thead>
                    <tr>
                      <th>{choose("能力", "Capability")}</th>
                      <th>Demo</th>
                      <th>{choose("真实模型", "Live models")}</th>
                      <th>{choose("人工比较", "Manual")}</th>
                    </tr>
                  </thead>
                  <tbody>
                    <CapabilityRow
                      labelZh="独立上下文与并行角色"
                      labelEn="Isolated parallel roles"
                      demo={choose("模拟实现", "Simulated")}
                      real={true}
                      manual={false}
                    />
                    <CapabilityRow
                      labelZh="真实模型 API 调用"
                      labelEn="Real model API calls"
                      demo={false}
                      real={choose("需配置 Key", "Requires keys")}
                      manual={choose("不适用范围", "Not applicable")}
                    />
                    <CapabilityRow
                      labelZh="匿名交叉质询与偏见审计"
                      labelEn="Anonymous review & bias audit"
                      demo={choose("预设模拟", "Preset simulation")}
                      real={true}
                      manual={choose("人工或 Demo 辅助", "Human or Demo-assisted")}
                    />
                    <CapabilityRow
                      labelZh="外部网页检索与事实核验"
                      labelEn="External web retrieval & fact-check"
                      demo={false}
                      real={false}
                      manual={false}
                    />
                    <CapabilityRow
                      labelZh="本地历史、重命名与删除"
                      labelEn="Explicit save, history, rename & delete"
                      demo={true}
                      real={true}
                      manual={true}
                    />
                    <CapabilityRow
                      labelZh="未保存草稿隔离与清空全部历史"
                      labelEn="Unsaved draft isolation & clear all"
                      demo={true}
                      real={true}
                      manual={true}
                    />
                    <CapabilityRow
                      labelZh="人工多维评分与备注"
                      labelEn="Human multi-criteria rating"
                      demo={false}
                      real={false}
                      manual={true}
                    />
                    <CapabilityRow
                      labelZh="Markdown 导出与打印 PDF"
                      labelEn="Markdown & print-to-PDF export"
                      demo={true}
                      real={true}
                      manual={true}
                    />
                  </tbody>
                </table>
              </div>
              <div className="settings-honesty-note">
                <Activity size={16} aria-hidden="true" />
                <p>
                  {choose(
                    "当前版本没有外部搜索工具。因此所有 Provider 都被要求把外部事实标为“未核实”，并禁止虚构文献、来源或引用。Demo 的专家意见是模拟材料，不是真实人类或模型调用记录。",
                    "This release has no external browsing tool. Every provider is instructed to mark external facts as unverified and never invent literature, sources or citations. Demo opinions are simulated material—not real human or model-call records.",
                  )}
                </p>
              </div>
            </section>
          </div>

          <aside className="settings-side">
            <section className="security-card">
              <div className="security-card__top">
                <span>
                  <KeyRound size={20} aria-hidden="true" />
                </span>
                <p className="eyebrow">{choose("密钥与隐私", "Keys & privacy")}</p>
              </div>
              <h2>{choose("Key 留在服务端。", "Keys stay server-side.")}</h2>
              <p>
                {choose(
                  "API Key 只能通过后端环境变量读取。它们不会出现在页面、响应、浏览器存储、前端构建产物或日志里。",
                  "API keys are read only from backend environment variables. They never appear in the page, API responses, browser storage, frontend builds or logs.",
                )}
              </p>
              <div className="security-list">
                <div>
                  <LockKeyhole size={14} aria-hidden="true" />
                  <span>
                    <strong>{choose("后端环境变量", "Backend environment")}</strong>
                    <small>OPENAI_API_KEY · DEEPSEEK_API_KEY</small>
                  </span>
                </div>
                <div>
                  <Database size={14} aria-hidden="true" />
                  <span>
                    <strong>{choose("显式保存 · 本地 SQLite", "Explicit save · local SQLite")}</strong>
                    <small>
                      {choose(
                        "仅主动保存的记录与偏好存于后端 data/；主题/语言存于浏览器 localStorage",
                        "Only explicitly saved runs and preferences live in backend data/; theme/language use localStorage",
                      )}
                    </small>
                  </span>
                </div>
                <div>
                  <CloudOff size={14} aria-hidden="true" />
                  <span>
                    <strong>{choose("无擅自云端同步", "No automatic cloud sync")}</strong>
                    <small>{choose("不会公开部署或上传历史", "No public deployment or history upload")}</small>
                  </span>
                </div>
                <div>
                  <CircleDollarSign size={14} aria-hidden="true" />
                  <span>
                    <strong>{choose("费用不靠猜测", "No guessed costs")}</strong>
                    <small>
                      {choose(
                        "只有配置可靠价格表时才估算费用",
                        "Cost appears only from configured price tables",
                      )}
                    </small>
                  </span>
                </div>
              </div>
            </section>

            <section className="config-card">
              <div className="config-card__head">
                <ServerCog size={18} aria-hidden="true" />
                <h3>{choose("安全配置方式", "Safe configuration")}</h3>
              </div>
              <ol>
                <li>
                  <span>1</span>
                  <p>
                    {choose("复制示例文件：", "Copy the example:")} <code>cp .env.example .env</code>
                  </p>
                </li>
                <li>
                  <span>2</span>
                  <p>
                    {choose(
                      "仅在本地 .env 填入密钥，且不要提交到 Git。",
                      "Add keys only to the local .env; never commit it to Git.",
                    )}
                  </p>
                </li>
                <li>
                  <span>3</span>
                  <p>
                    {choose(
                      "重启后端，重新载入本页，再点击对应 Provider 的“测试连接”；通过后才可启动真实模式。",
                      "Restart the backend, reload this page, then click “Test connection” for that provider. Live modes unlock only after it passes.",
                    )}
                  </p>
                </li>
              </ol>
              <p className="config-card__foot">
                <ShieldCheck size={13} aria-hidden="true" />
                {choose(
                  "请在首次真实调用前自行确认服务商的最新价格与数据处理条款。",
                  "Confirm current provider pricing and data-processing terms before your first paid call.",
                )}
              </p>
            </section>

            <section className="settings-help-card">
              <Clock3 size={18} aria-hidden="true" />
              <div>
                <h3>{choose("没有 API Key？", "No API keys yet?")}</h3>
                <p>
                  {choose(
                    "Demo 完整运行七阶段流程；人工比较可导入 ChatGPT、Claude、DeepSeek 或 Gemini 的回答。",
                    "Demo runs all seven stages; Manual comparison imports answers from ChatGPT, Claude, DeepSeek or Gemini.",
                  )}
                </p>
                <Link to="/manual" className="text-link">
                  {choose("打开人工比较", "Open manual comparison")}
                  <ArrowRight size={13} aria-hidden="true" />
                </Link>
              </div>
            </section>
          </aside>
        </div>
      </div>
    </div>
  );
}

