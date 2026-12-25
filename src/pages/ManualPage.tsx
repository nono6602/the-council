import {
  AlertTriangle,
  ArrowRight,
  BarChart3,
  Check,
  ClipboardPaste,
  FileSearch,
  Info,
  Plus,
  Scale,
  Sparkles,
  Trash2,
  UsersRound,
  X,
} from "lucide-react";
import { useEffect, useMemo, useRef, useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import {
  Button,
  DemoBadge,
  cx,
} from "../components/ui";
import {
  SavedContextControl,
  contextWillAttach,
} from "../components/SavedContextControl";
import { api, errorMessage } from "../lib/api";
import { useApp } from "../lib/app-context";
import {
  connectedModelEndpoints,
  configuredRealProviders,
} from "../lib/providers";
import type {
  ManualComparisonResponse,
  PersonalizationMode,
  PersonalizationProfile,
  SettingsResponse,
} from "../types";

interface ResponseDraft {
  id: string;
  label: string;
  platform: string;
  content: string;
}

const platforms = ["ChatGPT", "DeepSeek", "Claude", "Gemini", "其他平台 / Other"];

const defaultCriteria = [
  "直接回应问题的核心",
  "证据与论证质量",
  "替代方案与反方观点",
  "不确定性与限制",
  "行动可执行性",
];

const defaultResponses: ResponseDraft[] = [
  { id: "response-a", label: "回答 A", platform: "ChatGPT", content: "" },
  { id: "response-b", label: "回答 B", platform: "DeepSeek", content: "" },
];

const personalisationOptions: Array<{
  id: PersonalizationMode;
  zh: string;
  en: string;
}> = [
  { id: "zero_context", zh: "零背景", en: "Zero context" },
  { id: "objective_first", zh: "先客观，后排序", en: "Objective first" },
  { id: "personalised", zh: "授权个性化", en: "Personalised" },
  { id: "challenge_me", zh: "挑战我", en: "Challenge me" },
];

const emptyProfile: PersonalizationProfile = {
  mode: "objective_first",
  preferences: [],
  background: [],
  hard_constraints: [],
  priorities: [],
  current_stance: "",
  consent_to_use: false,
  updated_at: new Date().toISOString(),
};

export function ManualPage() {
  const { choose, locale, toast } = useApp();
  const navigate = useNavigate();
  const location = useLocation();
  const incoming = location.state as
    | {
        question?: string;
        personalization_mode?: PersonalizationMode;
        use_saved_context?: boolean;
      }
    | null;
  const [question, setQuestion] = useState(incoming?.question ?? "");
  const [personalization, setPersonalization] = useState<PersonalizationMode>(
    incoming?.personalization_mode ?? "objective_first",
  );
  const [useSavedContext, setUseSavedContext] = useState(
    incoming?.use_saved_context === true,
  );
  const [profile, setProfile] = useState<PersonalizationProfile>(emptyProfile);
  const [responses, setResponses] = useState<ResponseDraft[]>(defaultResponses);
  const [criteria, setCriteria] = useState<string[]>(defaultCriteria.map((_, index) =>
    locale === "zh"
      ? defaultCriteria[index]
      : [
          "Directly addresses the core question",
          "Evidence & strength of reasoning",
          "Alternatives & counterarguments",
          "Uncertainty & limitations",
          "Actionability",
        ][index],
  ));
  const [criterionDraft, setCriterionDraft] = useState("");
  const [comparison, setComparison] = useState<ManualComparisonResponse | null>(null);
  const [comparing, setComparing] = useState(false);
  const [starting, setStarting] = useState(false);
  const [error, setError] = useState("");
  const [maxRounds, setMaxRounds] = useState(1);
  const [settings, setSettings] = useState<SettingsResponse | null>(null);
  const [reviewEngine, setReviewEngine] = useState("demo");
  const compareLockRef = useRef(false);
  const startLockRef = useRef(false);
  const personalizationTouchedRef = useRef(Boolean(incoming?.personalization_mode));

  useEffect(() => {
    let cancelled = false;
    Promise.all([api.getSettings(), api.getPreferences()])
      .then(([settingsResponse, profileResponse]) => {
        if (cancelled) return;
        setSettings(settingsResponse);
        setProfile(profileResponse);
        if (!personalizationTouchedRef.current) {
          setPersonalization(profileResponse.mode);
        }
        const endpoints = connectedModelEndpoints(settingsResponse);
        if (!endpoints.length) setReviewEngine("demo");
        else setReviewEngine((current) =>
          current === "demo" || endpoints.some(({ provider, model }) => `${provider.id}|${model.id}` === current)
            ? current
            : "demo",
        );
      })
      .catch(() => {
        if (!cancelled) {
          setSettings(null);
          setProfile(emptyProfile);
        }
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const connectedEndpoints = useMemo(
    () => connectedModelEndpoints(settings),
    [settings],
  );
  const configuredOnlyCount = useMemo(
    () =>
      configuredRealProviders(settings).filter(
        (provider) => provider.status !== "connected",
      ).length,
    [settings],
  );
  const failedConfiguredCount = useMemo(
    () =>
      configuredRealProviders(settings).filter(
        (provider) => provider.status === "failed",
      ).length,
    [settings],
  );

  const filledResponses = useMemo(
    () => responses.filter((item) => item.content.trim()),
    [responses],
  );
  const totalWords = useMemo(
    () =>
      filledResponses.reduce(
        (count, item) => count + item.content.trim().split(/\s+/).filter(Boolean).length,
        0,
      ),
    [filledResponses],
  );

  function patchResponse(id: string, update: Partial<ResponseDraft>) {
    setResponses((current) =>
      current.map((item) => (item.id === id ? { ...item, ...update } : item)),
    );
    if (comparison) setComparison(null);
  }

  function addResponse() {
    if (responses.length >= 4) return;
    const nextIndex = responses.length;
    setResponses((current) => [
      ...current,
      {
        id: `response-${Date.now()}`,
        label: choose(`回答 ${String.fromCharCode(65 + nextIndex)}`, `Response ${String.fromCharCode(65 + nextIndex)}`),
        platform: platforms[nextIndex] ?? "其他平台 / Other",
        content: "",
      },
    ]);
  }

  function removeResponse(id: string) {
    if (responses.length <= 2) return;
    setResponses((current) => current.filter((item) => item.id !== id));
    setComparison(null);
  }

  function validateResponses(): boolean {
    if (!question.trim()) {
      setError(choose("请先填写你要比较的共同问题。", "Add the shared question you are comparing."));
      return false;
    }
    if (filledResponses.length < 2) {
      setError(choose("至少粘贴两份完整回答。", "Paste at least two complete responses."));
      return false;
    }
    if (filledResponses.some((item) => item.content.trim().length < 60)) {
      setError(
        choose(
          "每份回答至少需要 60 个字符，过短内容无法进行有意义的比较。",
          "Each response needs at least 60 characters for meaningful comparison.",
        ),
      );
      return false;
    }
    setError("");
    return true;
  }

  async function runStructuralComparison() {
    if (compareLockRef.current || startLockRef.current || !validateResponses()) return;
    compareLockRef.current = true;
    setComparing(true);
    try {
      const result = await api.compareManual({
        responses: filledResponses.map((item) => ({
          label: item.label,
          platform: item.platform,
          content: item.content,
        })),
        criteria,
        locale,
      });
      setComparison(result);
      toast(
        choose("结构扫描完成。请继续人工判断内容质量。", "Structural scan complete. Now appraise substance yourself."),
        "success",
      );
    } catch (caught) {
      setError(errorMessage(caught));
    } finally {
      compareLockRef.current = false;
      setComparing(false);
    }
  }

  async function startManualSession() {
    if (startLockRef.current || compareLockRef.current || !validateResponses()) return;
    const selectedEndpoint = connectedEndpoints.find(
      ({ provider, model }) => `${provider.id}|${model.id}` === reviewEngine,
    );
    if (reviewEngine !== "demo" && !selectedEndpoint) {
      setError(
        choose(
          "所选真实模型尚未通过连接测试，请重新选择或在设置中测试连接。",
          "The selected live model is no longer connected. Choose again or test it in Settings.",
        ),
      );
      return;
    }
    startLockRef.current = true;
    setStarting(true);
    try {
      const [selectedProvider, selectedModel] =
        reviewEngine === "demo" ? [undefined, undefined] : reviewEngine.split("|");
      const session = await api.createSession({
        question: question.trim(),
        mode: "manual",
        personalization_mode: personalization,
        use_saved_context: contextWillAttach(
          profile,
          personalization,
          useSavedContext,
        ),
        max_rounds: maxRounds,
        locale,
        manual_responses: filledResponses.map((item) => ({
          label: item.label.trim() || item.platform,
          platform: item.platform,
          content: item.content.trim(),
        })),
        provider:
          reviewEngine === "demo" ? undefined : selectedProvider ?? selectedEndpoint?.provider.id,
        model: reviewEngine === "demo" ? undefined : selectedModel ?? selectedEndpoint?.model.id,
      });
      toast(
        choose("人工材料已进入评审流程。", "Manual responses entered the review workflow."),
        "success",
      );
      navigate(`/chamber/${session.id}`);
    } catch (caught) {
      setError(errorMessage(caught));
    } finally {
      startLockRef.current = false;
      setStarting(false);
    }
  }

  function addCriterion() {
    const clean = criterionDraft.trim();
    if (!clean || criteria.includes(clean)) return;
    setCriteria((current) => [...current, clean]);
    setCriterionDraft("");
  }

  return (
    <div className="manual-page">
      <div className="editorial-container manual-shell">
        <header className="page-hero page-hero--manual">
          <div>
            <div className="page-hero__index">
              <span>MANUAL</span>
              <i />
              <p className="eyebrow">{choose("人工比较 / SIDE-BY-SIDE INQUIRY", "SIDE-BY-SIDE INQUIRY")}</p>
            </div>
            <h1>
              {choose("把不同 AI 的答案，", "Put different AIs")}
              <br />
              <em>{choose("放在同一张桌上。", "at the same table.")}</em>
            </h1>
          </div>
          <div className="page-hero__aside">
            <p>
              {choose(
                "贴入来自 ChatGPT、DeepSeek、Claude、Gemini 或其他来源的原始回答，在相同标准下并排阅读。系统帮助发现结构与覆盖差异，但“谁更准确”仍由证据和你的人工判断决定。",
                "Paste raw answers from ChatGPT, DeepSeek, Claude, Gemini or elsewhere and read them under shared criteria. The system surfaces structural and coverage differences; evidence and human judgement decide what is accurate.",
              )}
            </p>
            <div className="privacy-pill">
              <ClipboardPaste size={14} aria-hidden="true" />
              {choose("不自动抓取外部页面", "No automatic scraping of external pages")}
            </div>
          </div>
        </header>

        <div className="manual-steps">
          {[
            { n: "01", zh: "输入共同问题", en: "Set the shared question" },
            { n: "02", zh: "粘贴原始回答", en: "Paste raw responses" },
            { n: "03", zh: "结构扫描 + 人工评审", en: "Scan structure + human appraisal" },
            { n: "04", zh: "启动交叉质询与报告", en: "Run critique & synthesis" },
          ].map((step, index) => (
            <div key={step.n} className={cx(index === 0 && question.trim() && "is-done", index === 1 && filledResponses.length >= 2 && "is-done")}>
              <span>{step.n}</span>
              <p>{choose(step.zh, step.en)}</p>
            </div>
          ))}
        </div>

        <section className="manual-question-card">
          <div className="manual-section-label">
            <span>01</span>
            <div>
              <p className="eyebrow">{choose("共同问题", "Shared question")}</p>
              <h2>{choose("所有回答都针对同一个问题", "Every answer must address the same question")}</h2>
            </div>
          </div>
          <label htmlFor="manual-question" className="sr-only">
            {choose("共同问题", "Shared question")}
          </label>
          <textarea
            id="manual-question"
            className="manual-question-input"
            value={question}
            onChange={(event) => {
              setQuestion(event.target.value);
              if (error) setError("");
            }}
            maxLength={4000}
            placeholder={choose(
              "例如：Does increasingly personalised AI improve or restrict independent human decision-making?",
              "e.g. Does increasingly personalised AI improve or restrict independent human decision-making?",
            )}
          />
          <div className="manual-question-card__foot">
            <span>
              {choose(
                "尽量原样粘贴；不要只保留摘要，否则覆盖范围比较会失真。",
                "Paste responses intact. Earlier summaries distort coverage comparisons.",
              )}
            </span>
            <span>{question.length} / 4,000</span>
          </div>
        </section>

        <section className="manual-context-section" aria-labelledby="manual-context-title">
          <div className="manual-section-label">
            <span>+</span>
            <div>
              <p className="eyebrow">{choose("本次背景控制", "Context for this comparison")}</p>
              <h2 id="manual-context-title">
                {choose("已保存资料不会自动附加", "Saved context is never attached automatically")}
              </h2>
            </div>
          </div>
          <div className="manual-context-grid">
            <div>
              <p className="field-label">{choose("背景模式", "Personalisation mode")}</p>
              <div
                className="manual-context-modes"
                role="radiogroup"
                aria-label={choose("人工比较背景模式", "Manual comparison context mode")}
              >
                {personalisationOptions.map((option) => (
                  <button
                    type="button"
                    key={option.id}
                    role="radio"
                    aria-checked={personalization === option.id}
                    className={cx(
                      "manual-context-mode",
                      personalization === option.id && "is-selected",
                    )}
                    onClick={() => {
                      personalizationTouchedRef.current = true;
                      setPersonalization(option.id);
                      if (option.id === "zero_context") setUseSavedContext(false);
                    }}
                  >
                    {choose(option.zh, option.en)}
                  </button>
                ))}
              </div>
            </div>
            <SavedContextControl
              profile={profile}
              mode={personalization}
              checked={useSavedContext}
              onChange={setUseSavedContext}
            />
          </div>
        </section>

        <section className="manual-responses-section">
          <div className="manual-responses-head">
            <div className="manual-section-label">
              <span>02</span>
              <div>
                <p className="eyebrow">{choose("回答材料", "Response material")}</p>
                <h2>{choose("最多并排四份原始回答", "Compare up to four raw responses")}</h2>
              </div>
            </div>
            <div className="manual-responses-head__right">
              <span>
                {filledResponses.length} / {responses.length} {choose("份已填入", "response(s) ready")} ·{" "}
                {totalWords.toLocaleString()} {choose("词/字", "words")}
              </span>
              <Button onClick={addResponse} disabled={responses.length >= 4}>
                <Plus size={14} aria-hidden="true" />
                {responses.length >= 4
                  ? choose("已达四份上限", "Four-response limit")
                  : choose("添加一份", "Add response")}
              </Button>
            </div>
          </div>

          <div className="manual-response-grid" style={{ "--columns": Math.min(responses.length, 4) } as React.CSSProperties}>
            {responses.map((item, index) => (
              <article className="manual-response-card" key={item.id}>
                <header>
                  <span className="manual-response-card__letter">
                    {String.fromCharCode(65 + index)}
                  </span>
                  <div>
                    <label htmlFor={`label-${item.id}`}>{choose("回答标签", "Response label")}</label>
                    <input
                      id={`label-${item.id}`}
                      value={item.label}
                      onChange={(event) => patchResponse(item.id, { label: event.target.value })}
                      maxLength={45}
                    />
                  </div>
                  {responses.length > 2 ? (
                    <button
                      type="button"
                      className="icon-btn"
                      onClick={() => removeResponse(item.id)}
                      aria-label={choose(`移除${item.label}`, `Remove ${item.label}`)}
                    >
                      <Trash2 size={14} aria-hidden="true" />
                    </button>
                  ) : null}
                </header>
                <label className="manual-platform-field">
                  <span>{choose("来源平台", "Platform")}</span>
                  <select
                    value={item.platform}
                    onChange={(event) => patchResponse(item.id, { platform: event.target.value })}
                  >
                    {platforms.map((platform) => (
                      <option key={platform} value={platform}>
                        {platform === "其他平台 / Other" ? choose("其他平台", "Other platform") : platform}
                      </option>
                    ))}
                  </select>
                </label>
                <div className="manual-content-field">
                  <label htmlFor={`content-${item.id}`}>{choose("原始回答", "Raw response")}</label>
                  <textarea
                    id={`content-${item.id}`}
                    value={item.content}
                    onChange={(event) => patchResponse(item.id, { content: event.target.value })}
                    placeholder={choose(
                      "在这里粘贴完整回答，保留原有结构、限定条件与引用措辞…",
                      "Paste the complete answer here, preserving its structure, qualifications and citation wording…",
                    )}
                  />
                </div>
                <footer>
                  <span>
                    {item.content.trim().split(/\s+/).filter(Boolean).length}{" "}
                    {choose("词/字", "words")}
                  </span>
                  {item.content.trim().length >= 60 ? (
                    <span className="manual-ready">
                      <Check size={12} aria-hidden="true" />
                      {choose("可比较", "Ready")}
                    </span>
                  ) : (
                    <span>{choose("至少 60 字符", "Minimum 60 characters")}</span>
                  )}
                </footer>
                {comparison ? (
                  (() => {
                    const match = comparison.responses.find(
                      (entry) =>
                        entry.label === item.label && entry.platform === item.platform,
                    ) ?? comparison.responses[filledResponses.findIndex((entry) => entry.id === item.id)];
                    if (!match) return null;
                    return (
                      <div className="manual-structural-result">
                        <p className="eyebrow">
                          <BarChart3 size={12} aria-hidden="true" />
                          {choose("结构扫描（非准确性评分）", "Structural scan (not an accuracy score)")}
                        </p>
                        <dl>
                          <div>
                            <dt>{choose("篇幅", "Length")}</dt>
                            <dd>{match.word_count} {choose("词/字", "words")}</dd>
                          </div>
                          <div>
                            <dt>{choose("覆盖线索", "Coverage markers")}</dt>
                            <dd>{match.coverage_markers.length}</dd>
                          </div>
                          <div>
                            <dt>{choose("证据线索", "Evidence markers")}</dt>
                            <dd>{match.evidence_markers.length}</dd>
                          </div>
                          <div>
                            <dt>{choose("限定/不确定线索", "Uncertainty markers")}</dt>
                            <dd>{match.uncertainty_markers.length}</dd>
                          </div>
                        </dl>
                        <p>{match.structural_note}</p>
                        {match.evidence_markers.length ? (
                          <small>
                            {choose("识别到：", "Detected: ")}
                            {match.evidence_markers.slice(0, 5).join(" · ")}
                          </small>
                        ) : null}
                      </div>
                    );
                  })()
                ) : null}
              </article>
            ))}
          </div>
        </section>

        <section className="manual-criteria-section">
          <div className="manual-section-label">
            <span>03</span>
            <div>
              <p className="eyebrow">{choose("共同评价标准", "Shared evaluation criteria")}</p>
              <h2>{choose("先决定怎样算好，再看谁更接近", "Decide what counts as good before choosing a winner")}</h2>
            </div>
          </div>
          <div className="criteria-editor">
            {criteria.map((criterion, index) => (
              <div key={`${criterion}-${index}`}>
                <span>{String(index + 1).padStart(2, "0")}</span>
                <p>{criterion}</p>
                {criteria.length > 1 ? (
                  <button
                    type="button"
                    onClick={() => {
                      setCriteria((current) => current.filter((_, itemIndex) => itemIndex !== index));
                      setComparison(null);
                    }}
                    aria-label={choose(`移除标准：${criterion}`, `Remove criterion: ${criterion}`)}
                  >
                    <X size={12} aria-hidden="true" />
                  </button>
                ) : null}
              </div>
            ))}
            <form
              className="criteria-add"
              onSubmit={(event) => {
                event.preventDefault();
                addCriterion();
              }}
            >
              <Plus size={14} aria-hidden="true" />
              <input
                value={criterionDraft}
                onChange={(event) => setCriterionDraft(event.target.value)}
                placeholder={choose("添加一条标准，按 Enter…", "Add a criterion and press Enter…")}
                maxLength={100}
                aria-label={choose("添加评价标准", "Add evaluation criterion")}
              />
            </form>
          </div>
        </section>

        {comparison ? (
          <div className="manual-comparison-note">
            <FileSearch size={17} aria-hidden="true" />
            <div>
              <strong>{choose("这是结构线索，不是事实核验", "These are structural signals, not fact-checking")}</strong>
              <p>{comparison.note}</p>
            </div>
          </div>
        ) : null}

        {error ? (
          <div className="manual-error" role="alert">
            <AlertTriangle size={16} aria-hidden="true" />
            <span>{error}</span>
          </div>
        ) : null}

        <section className="manual-launch">
          <div className="manual-launch__copy">
            <p className="eyebrow">{choose("进入审议", "Enter deliberation")}</p>
            <h2>{choose("先扫描结构，再由你和委员会评审", "Scan structure, then review with—or without—the council")}</h2>
            <p>
              {choose(
                "你可以明确选择 Demo 辅助模拟，或在配置真实 Provider 后发起自动交叉评审。真实调用可能产生 API 费用；无论哪种方式，原始粘贴内容与人工评分都会完整保留。",
                "Choose Demo-assisted simulation, or trigger automated critique through a configured live provider. Live calls may incur API charges; pasted material and human ratings are preserved either way.",
              )}
            </p>
            <div className="manual-launch__facts">
              <span>
                <UsersRound size={14} aria-hidden="true" />
                {filledResponses.length} {choose("份回答", "responses")}
              </span>
              <span>
                <Scale size={14} aria-hidden="true" />
                {criteria.length} {choose("条共同标准", "shared criteria")}
              </span>
              <span>
                <Sparkles size={14} aria-hidden="true" />
                {maxRounds} {choose("轮补充质询上限", "max supplemental round(s)")}
              </span>
            </div>
          </div>
          <div className="manual-launch__actions">
            {connectedEndpoints.length ? (
              <label className="manual-engine-field">
                <span>{choose("自动评审引擎", "Review engine")}</span>
                <select
                  className="provider-select"
                  aria-label={choose("自动评审引擎", "Review engine")}
                  value={reviewEngine}
                  onChange={(event) => setReviewEngine(event.target.value)}
                >
                  <option value="demo">
                    {choose("Demo 辅助（模拟，无费用）", "Demo-assisted (simulated, no cost)")}
                  </option>
                  {connectedEndpoints.map(({ provider, model }) => (
                    <option
                      key={`${provider.id}-${model.id}`}
                      value={`${provider.id}|${model.id}`}
                    >
                      {provider.name} · {model.name}（
                      {choose("真实调用，可能计费", "live, may incur charges")}）
                    </option>
                  ))}
                </select>
              </label>
            ) : (
              <span className="manual-engine-fallback">
                <Sparkles size={13} aria-hidden="true" />
                {configuredOnlyCount > 0
                  ? failedConfiguredCount > 0
                    ? choose(
                        "Provider 连接测试失败或尚未通过 · 本次为 Demo 辅助",
                        "Provider connection failed or is unverified · Demo-assisted",
                      )
                    : choose(
                        "Provider 已配置但尚未通过连接测试 · 本次为 Demo 辅助",
                        "Provider configured but not connection-tested · Demo-assisted",
                      )
                  : choose("未配置真实 Provider · 本次为 Demo 辅助", "No live provider · Demo-assisted")}
                {configuredOnlyCount > 0 ? (
                  <Link to="/settings" className="text-link">
                    {choose("测试连接", "Test connection")}
                    <ArrowRight size={11} aria-hidden="true" />
                  </Link>
                ) : null}
              </span>
            )}
            <div className="rounds-control manual-rounds">
              <span className="rounds-control__label">
                {choose("补充轮数", "Extra rounds")}
              </span>
              {[0, 1, 2].map((value) => (
                <button
                  type="button"
                  className={cx("manual-round-pill", maxRounds === value && "is-active")}
                  key={value}
                  onClick={() => setMaxRounds(value)}
                >
                  {value}
                </button>
              ))}
            </div>
            <Button
              size="lg"
              loading={comparing}
              onClick={() => void runStructuralComparison()}
              disabled={filledResponses.length < 2 || starting}
            >
              <BarChart3 size={15} aria-hidden="true" />
              {choose("先做结构扫描", "Run structural scan")}
            </Button>
            <Button
              variant="primary"
              size="lg"
              loading={starting}
              onClick={() => void startManualSession()}
              disabled={
                filledResponses.length < 2 ||
                !question.trim() ||
                comparing ||
                (reviewEngine !== "demo" && !connectedEndpoints.length)
              }
              trailingArrow
            >
              {choose("启动人工比较议会", "Launch review council")}
            </Button>
          </div>
          <div className="manual-launch__disclosure">
            <Info size={13} aria-hidden="true" />
            {reviewEngine === "demo"
              ? choose(
                  "手动材料不会被伪装成模型生成。本次交叉评审与综合结果会明确标识为模拟。",
                  "Manual material is never presented as model-generated. This critique and synthesis are clearly marked as simulated.",
                )
              : choose(
                  "手动材料保持原样；只有你主动启动的这一轮会调用所选真实模型进行匿名交叉评审，可能产生费用。",
                  "Pasted material stays intact. Only this explicitly launched round calls the selected live model for anonymous critique and may incur charges.",
                )}
          </div>
        </section>

        <div className="manual-alternate">
          <p>
            {choose("没有现成回答？", "No responses ready yet?")}
          </p>
          <Link to="/" className="text-link">
            {choose("用 Demo 自动体验完整流程", "Experience the workflow with a Demo")}
            <ArrowRight size={13} aria-hidden="true" />
          </Link>
          <DemoBadge label={choose("无 API 费用", "No API spend")} />
        </div>
      </div>
    </div>
  );
}

