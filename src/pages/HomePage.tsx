import { motion, useReducedMotion } from "framer-motion";
import {
  ArrowDown,
  ArrowRight,
  ArrowUpRight,
  Check,
  ChevronRight,
  CircleDot,
  FileText,
  LockKeyhole,
  Minus,
  Plus,
  Scale,
  ShieldCheck,
  Sparkles,
  UsersRound,
} from "lucide-react";
import { useEffect, useMemo, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { AnimatePresence } from "framer-motion";
import { api, errorMessage } from "../lib/api";
import { useApp } from "../lib/app-context";
import {
  connectedModelEndpoints,
  connectedRealProviders,
  configuredRealProviders,
} from "../lib/providers";
import {
  SavedContextControl,
  contextWillAttach,
} from "../components/SavedContextControl";
import type {
  DemoCase,
  PersonalizationMode,
  PersonalizationProfile,
  ProviderStatus,
  SessionMode,
  SettingsResponse,
} from "../types";
import { Badge, Button, DemoBadge, Spinner, cx } from "../components/ui";

const MAX_QUESTION_LENGTH = 4000;

const personalisationModes: Array<{
  id: PersonalizationMode;
  titleZh: string;
  titleEn: string;
  descZh: string;
  descEn: string;
}> = [
  {
    id: "objective_first",
    titleZh: "先客观，后排序",
    titleEn: "Objective first",
    descZh: "先无背景盲评，再按偏好解释排序；不移除任何选项。",
    descEn: "Blind review first, then preference-aware ranking. No option is removed.",
  },
  {
    id: "zero_context",
    titleZh: "零背景",
    titleEn: "Zero context",
    descZh: "只使用本次问题和评价标准，完全隔离历史信息。",
    descEn: "Use only this question and its criteria; isolate all history.",
  },
  {
    id: "personalised",
    titleZh: "授权个性化",
    titleEn: "Personalised",
    descZh: "使用你明确授权的背景与优先级参与整个评估。",
    descEn: "Share only the background and priorities you explicitly permit.",
  },
  {
    id: "challenge_me",
    titleZh: "挑战我的观点",
    titleEn: "Challenge me",
    descZh: "围绕你的既有立场主动寻找反例与替代解释。",
    descEn: "Stress-test your stance with counterevidence and alternatives.",
  },
];

const modeMeta: Array<{
  id: SessionMode;
  titleZh: string;
  titleEn: string;
  shortZh: string;
  shortEn: string;
}> = [
  { id: "demo", titleZh: "Demo", titleEn: "Demo", shortZh: "模拟演示", shortEn: "Simulated" },
  {
    id: "single_model",
    titleZh: "单模型",
    titleEn: "Single model",
    shortZh: "多角色独立上下文",
    shortEn: "Many roles, isolated context",
  },
  {
    id: "multi_model",
    titleZh: "多模型",
    titleEn: "Multi-model",
    shortZh: "真实模型交叉质询",
    shortEn: "Real models, real disagreement",
  },
  {
    id: "manual",
    titleZh: "人工比较",
    titleEn: "Manual",
    shortZh: "粘贴并评审回答",
    shortEn: "Paste and appraise answers",
  },
];

const fallbackPreferences: PersonalizationProfile = {
  mode: "objective_first",
  preferences: [],
  background: [],
  hard_constraints: [],
  priorities: [],
  current_stance: "",
  consent_to_use: false,
  updated_at: new Date().toISOString(),
};

export function HomePage() {
  const { choose, locale, toast } = useApp();
  const navigate = useNavigate();
  const reduceMotion = useReducedMotion();
  const composerRef = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const submitLockRef = useRef(false);
  const personalizationTouchedRef = useRef(false);
  const [question, setQuestion] = useState("");
  const [mode, setMode] = useState<SessionMode>("demo");
  const [personalization, setPersonalization] =
    useState<PersonalizationMode>("objective_first");
  const [maxRounds, setMaxRounds] = useState(2);
  const [demoCases, setDemoCases] = useState<DemoCase[]>([]);
  const [settings, setSettings] = useState<SettingsResponse | null>(null);
  const [profile, setProfile] = useState<PersonalizationProfile>(fallbackPreferences);
  const [selectedProvider, setSelectedProvider] = useState("");
  const [selectedModel, setSelectedModel] = useState("");
  const [useSavedContext, setUseSavedContext] = useState(false);
  const [selectedDemoId, setSelectedDemoId] = useState<string | undefined>();
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState("");

  useEffect(() => {
    let cancelled = false;
    Promise.all([api.getDemoCases(), api.getSettings(), api.getPreferences()])
      .then(([cases, settingsResponse, profileResponse]) => {
        if (cancelled) return;
        setDemoCases(cases);
        setSettings(settingsResponse);
        setProfile(profileResponse);
        if (!personalizationTouchedRef.current) {
          setPersonalization(profileResponse.mode);
        }
        const endpoints = connectedModelEndpoints(settingsResponse);
        if (endpoints.length) {
          setSelectedProvider(endpoints[0].provider.id);
          setSelectedModel(endpoints[0].model.id);
        } else {
          setSelectedProvider("");
          setSelectedModel("");
        }
        setMaxRounds(settingsResponse.defaults.max_rounds);
      })
      .catch((error) => {
        if (!cancelled) setLoadError(errorMessage(error));
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const realProviders = useMemo(
    () => connectedRealProviders(settings),
    [settings],
  );
  const configuredProviders = useMemo(
    () => configuredRealProviders(settings),
    [settings],
  );
  const failedProviders = configuredProviders.filter(
    (provider) => provider.status === "failed",
  );
  const untestedProviders = configuredProviders.filter(
    (provider) => provider.status !== "failed",
  );
  const connectedEndpoints = useMemo(
    () => connectedModelEndpoints(settings),
    [settings],
  );

  const activeProvider: ProviderStatus | undefined = realProviders.find(
    (provider) => provider.id === selectedProvider,
  );

  const realAvailable = connectedEndpoints.length > 0;
  const multiAvailable = connectedEndpoints.length >= 2;

  const modeAvailability = (candidate: SessionMode): boolean => {
    if (candidate === "single_model") return realAvailable;
    if (candidate === "multi_model") return multiAvailable;
    return true;
  };

  function modeReason(candidate: SessionMode): string {
    if (candidate === "single_model" && !realAvailable)
      return configuredProviders.length
        ? failedProviders.length
          ? choose(
              "真实 Provider 最近一次连接测试失败，或仍有 Provider 尚未测试。请在设置中检查配置并重新测试。",
              "A live provider failed its latest connection test, or another provider is still untested. Check the configuration and re-test in Settings.",
            )
          : choose(
              "Provider 已配置但尚未通过连接测试。请先在设置中测试连接。",
              "A provider is configured but has not passed its connection test. Test it in Settings first.",
            )
        : choose(
            "需要至少一个已连接的真实 Provider；请先在设置中配置。",
            "At least one connected real provider is required. Configure one in Settings first.",
          );
    if (candidate === "multi_model" && !multiAvailable)
      return choose(
        "多模型模式需要至少两个已连接模型（可来自不同 Provider，或同一 Provider 的两个模型）。",
        "Multi-model mode needs at least two connected models, either across providers or two models on one provider.",
      );
    return "";
  }

  function chooseDemoCase(item: DemoCase) {
    setQuestion(locale === "zh" ? item.question_zh : item.question);
    setSelectedDemoId(item.id);
    setMode("demo");
    setPersonalization("objective_first");
    window.setTimeout(() => {
      composerRef.current?.scrollIntoView({ behavior: "smooth", block: "start" });
      textareaRef.current?.focus({ preventScroll: true });
    }, 60);
  }

  async function launchCouncil() {
    if (submitLockRef.current) return;
    const clean = question.trim();
    if (!clean) {
      setSubmitError(choose("先写下你正在思考的问题。", "Write the question you are weighing first."));
      textareaRef.current?.focus();
      return;
    }
    if (clean.length > MAX_QUESTION_LENGTH) {
      setSubmitError(
        choose(
          `问题不能超过 ${MAX_QUESTION_LENGTH} 个字符。`,
          `Question must stay under ${MAX_QUESTION_LENGTH} characters.`,
        ),
      );
      return;
    }
    if (mode === "manual") {
      navigate("/manual", {
        state: {
          question: clean,
          personalization_mode: personalization,
          use_saved_context: contextWillAttach(profile, personalization, useSavedContext),
        },
      });
      return;
    }
    if (!modeAvailability(mode)) {
      setSubmitError(modeReason(mode));
      return;
    }
    const selectedEndpoint =
      connectedEndpoints.find(
        (entry) =>
          entry.provider.id === selectedProvider && entry.model.id === selectedModel,
      ) ?? connectedEndpoints[0];
    if (mode === "single_model" && !selectedEndpoint) {
      setSubmitError(modeReason(mode));
      return;
    }

    submitLockRef.current = true;
    setSubmitting(true);
    setSubmitError("");
    try {
      const session = await api.createSession({
        question: clean,
        mode,
        personalization_mode: personalization,
        max_rounds: maxRounds,
        locale,
        use_saved_context: contextWillAttach(
          profile,
          personalization,
          useSavedContext,
        ),
        demo_case_id: mode === "demo" ? selectedDemoId : undefined,
        provider:
          mode === "single_model" ? selectedEndpoint?.provider.id : undefined,
        model: mode === "single_model" ? selectedEndpoint?.model.id : undefined,
      });
      toast(
        mode === "demo"
          ? choose("演示议会已开始，正在邀请专家。", "Demo council convened; experts are joining.")
          : choose("专家委员会已启动。", "The council is now in session."),
        "success",
      );
      navigate(`/chamber/${session.id}`);
    } catch (error) {
      setSubmitError(errorMessage(error));
    } finally {
      submitLockRef.current = false;
      setSubmitting(false);
    }
  }

  const reveal = reduceMotion
    ? {}
    : {
        initial: { opacity: 0, y: 16 },
        animate: { opacity: 1, y: 0 },
        transition: { duration: 0.55, ease: [0.2, 0.8, 0.2, 1] as const },
      };

  return (
    <div className="home-page">
      <section className="home-hero" aria-labelledby="hero-title">
        <div className="home-hero__grid">
          <motion.div className="hero-copy" {...reveal}>
            <div className="hero-copy__issue">
              <span>VOL. 01 / 2026</span>
              <span className="hero-copy__issue-line" />
              <p className="eyebrow">
                {choose("多智能体专家评估系统", "A multi-agent evaluation system")}
              </p>
            </div>
            <h1 id="hero-title">
              {locale === "zh" ? (
                <>
                  让思考，
                  <br />
                  有<em>同席者。</em>
                </>
              ) : (
                <>
                  Think in
                  <br />
                  <em>company.</em>
                </>
              )}
            </h1>
            <p className="hero-copy__lede">
              {choose(
                "一个过度了解你的 AI，可能过早替你缩小世界。THE COUNCIL 邀请不同模型与专业角色独立判断、匿名质询、互相反驳，再把真正的分歧交到你手中。",
                "An AI that knows you too well may narrow your world too early. THE COUNCIL brings independent models and expert roles into a room to disagree, interrogate and audit—before handing the real tensions back to you.",
              )}
            </p>
            <div className="hero-copy__actions">
              <Button
                variant="primary"
                size="lg"
                trailingArrow
                onClick={() => {
                  composerRef.current?.scrollIntoView({ behavior: "smooth" });
                  window.setTimeout(() => textareaRef.current?.focus(), 550);
                }}
              >
                {choose("召开一次议会", "Convene a council")}
              </Button>
              <Link to="/history" className="text-link">
                {choose("打开研究档案", "Open the archive")}
                <ArrowUpRight size={14} aria-hidden="true" />
              </Link>
            </div>
            <div className="hero-copy__footnote">
              <LockKeyhole size={13} aria-hidden="true" />
              <span>
                {choose(
                  "本地存储 · 无消费调用授权 · API Key 永不进入浏览器",
                  "Local records · No paid call without opt-in · Keys never enter the browser",
                )}
              </span>
            </div>
          </motion.div>

          <motion.div
            className="hero-visual"
            aria-label={choose("七位独立思考者的圆桌示意", "Illustration of seven independent minds around a table")}
            {...(reduceMotion
              ? {}
              : {
                  initial: { opacity: 0, scale: 0.96 },
                  animate: { opacity: 1, scale: 1 },
                  transition: { duration: 0.8, delay: 0.12, ease: [0.2, 0.8, 0.2, 1] as const },
                })}
          >
            <span className="hero-visual__index">FIG. 01 — THE ROUNDTABLE</span>
            <div className="hero-orbit">
              <span className="hero-orbit__ring hero-orbit__ring--one" />
              <span className="hero-orbit__ring hero-orbit__ring--two" />
              <span className="hero-orbit__ring hero-orbit__ring--three" />
              <span className="hero-orbit__cross hero-orbit__cross--h" />
              <span className="hero-orbit__cross hero-orbit__cross--v" />
              <div className="hero-orbit__center">
                <p className="eyebrow">{choose("核心问题", "The question")}</p>
                <strong>{choose("不止一个答案", "Not one answer")}</strong>
                <small>{choose("独立 · 质询 · 保留分歧", "Independent · Critical · Plural")}</small>
              </div>
              <span className="hero-seat hero-seat--1">EX</span>
              <span className="hero-seat hero-seat--2">CR</span>
              <span className="hero-seat hero-seat--3">AU</span>
              <span className="hero-seat hero-seat--4">OU</span>
              <span className="hero-seat hero-seat--5">EC</span>
              <span className="hero-seat hero-seat--6">ME</span>
              <span className="hero-seat hero-seat--7">CH</span>
            </div>
            <p className="hero-orbit__caption">
              {choose(
                "“共识不是目标；更清楚的判断才是。”",
                "“Consensus is not the goal. A clearer judgement is.”",
              )}
            </p>
          </motion.div>
        </div>
      </section>

      <section className="home-manifesto" aria-label={choose("设计原则", "Design principles")}>
        <div className="home-manifesto__inner">
          <span>{choose("我们的立场", "Our premise")}</span>
          <div className="home-manifesto__principles">
            {[
              choose("独立思考", "Independent thinking"),
              choose("智识多样性", "Intellectual diversity"),
              choose("批判评估", "Critical evaluation"),
              choose("人的主导权", "Human agency"),
              choose("可解释性", "Explainability"),
            ].map((item) => (
              <span key={item}>{item}</span>
            ))}
          </div>
          <Scale size={22} strokeWidth={1.3} aria-hidden="true" />
        </div>
      </section>

      <section className="home-section home-section--composer" ref={composerRef} id="inquiry">
        <div className="editorial-container composer-layout">
          <motion.aside className="composer-aside" {...reveal}>
            <span className="composer-aside__number">01</span>
            <p className="eyebrow">{choose("提出议题", "Frame the inquiry")}</p>
            <h2>
              {choose(
                "你正在权衡什么？",
                "What are you trying to decide?",
              )}
            </h2>
            <p>
              {choose(
                "它可以是学术问题、职业选择、创作提案，也可以是一个你尚未想清楚的判断。系统会先解释问题，再决定由谁进入会议室。",
                "A research question, a career move, a creative proposal—or a judgement you have not yet made legible. The council interprets the task before deciding who should enter the room.",
              )}
            </p>
            <div className="composer-aside__details">
              <div className="composer-aside__detail">
                <UsersRound size={15} strokeWidth={1.5} aria-hidden="true" />
                <span>
                  {choose(
                    "动态领域专家 + 常驻批判角色，最多 9 席。",
                    "Dynamic domain specialists plus permanent critical roles, up to nine seats.",
                  )}
                </span>
              </div>
              <div className="composer-aside__detail">
                <ShieldCheck size={15} strokeWidth={1.5} aria-hidden="true" />
                <span>
                  {choose(
                    "默认先盲评；未经允许，不把个人偏好交给模型。",
                    "Blind review by default. Personal context is withheld unless permitted.",
                  )}
                </span>
              </div>
              <div className="composer-aside__detail">
                <FileText size={15} strokeWidth={1.5} aria-hidden="true" />
                <span>
                  {choose(
                    "每一句证据都区分已核实、未核实、推论与价值判断。",
                    "Each claim is marked as verified, unverified, inference or value judgement.",
                  )}
                </span>
              </div>
            </div>
          </motion.aside>

          <motion.div
            className="composer-panel"
            aria-busy={loading || submitting}
            {...(reduceMotion
              ? {}
              : {
                  initial: { opacity: 0, y: 22 },
                  whileInView: { opacity: 1, y: 0 },
                  viewport: { once: true, margin: "-80px" },
                  transition: { duration: 0.55, ease: [0.2, 0.8, 0.2, 1] as const },
                })}
          >
            <div className="composer-panel__top">
              <div>
                <p className="eyebrow">{choose("新议题 / NEW INQUIRY", "NEW INQUIRY")}</p>
                <h3>{choose("写下问题，而不是预设答案。", "Write the question, not the answer.")}</h3>
              </div>
              {mode === "demo" ? (
                <DemoBadge label={choose("演示模式 · 模拟内容", "Demo mode · simulated")} />
              ) : (
                <Badge tone={mode === "manual" ? "moss" : "burgundy"}>
                  {mode === "manual"
                    ? choose("人工材料", "Human material")
                    : choose("真实模型", "Live model")}
                </Badge>
              )}
            </div>

            <div className="composer-question">
              <label htmlFor="inquiry-question" className="sr-only">
                {choose("你的问题", "Your question")}
              </label>
              <textarea
                id="inquiry-question"
                ref={textareaRef}
                value={question}
                onChange={(event) => {
                  setQuestion(event.target.value);
                  if (selectedDemoId) setSelectedDemoId(undefined);
                  if (submitError) setSubmitError("");
                }}
                placeholder={choose(
                  "例如：毕业后，我应该优先考虑稳定，还是值得承担风险的方向？",
                  "For example: What career paths should I consider after graduating if I value stability?",
                )}
                maxLength={MAX_QUESTION_LENGTH + 100}
                aria-describedby="question-hint"
                onKeyDown={(event) => {
                  if ((event.metaKey || event.ctrlKey) && event.key === "Enter") {
                    void launchCouncil();
                  }
                }}
              />
              <div className="composer-question__footer">
                <span id="question-hint">
                  {choose(
                    "⌘ / Ctrl + Enter 开始 · 越具体，评估越有针对性",
                    "⌘ / Ctrl + Enter to begin · Specificity improves the review",
                  )}
                </span>
                <span
                  className={cx(
                    "char-count",
                    question.length > MAX_QUESTION_LENGTH && "char-count--over",
                  )}
                >
                  {question.length.toLocaleString()} / {MAX_QUESTION_LENGTH.toLocaleString()}
                </span>
              </div>
            </div>

            <div className="composer-options">
              <div>
                <div className="option-group__heading">
                  <p>{choose("运行模式 / METHOD", "Operating mode")}</p>
                  {loadError ? (
                    <span className="text-[var(--danger)]">
                      {choose("设置读取失败，仅演示/人工可用", "Settings unavailable; Demo/Manual remain")}
                    </span>
                  ) : loading ? (
                    <span>{choose("正在检查模型连接…", "Checking model connections…")}</span>
                  ) : (
                    <span
                      className={cx(!realAvailable && configuredProviders.length > 0 && "is-warning")}
                    >
                      {realAvailable
                        ? choose(
                            `${connectedEndpoints.length} 个模型连接已验证`,
                            `${connectedEndpoints.length} live model${connectedEndpoints.length > 1 ? "s" : ""} verified`,
                          )
                        : failedProviders.length
                          ? choose(
                              `${failedProviders.length} 个连接失败${untestedProviders.length ? ` · ${untestedProviders.length} 个待测试` : ""}`,
                              `${failedProviders.length} failed${untestedProviders.length ? ` · ${untestedProviders.length} untested` : ""}`,
                            )
                        : configuredProviders.length > 0
                          ? choose(
                              `${configuredProviders.length} 个 Provider 待测试`,
                              `${configuredProviders.length} provider(s) need testing`,
                            )
                          : choose("未配置 API Key", "No API keys configured")}
                    </span>
                  )}
                </div>
                <div className="segmented-options" role="radiogroup" aria-label={choose("运行模式", "Operating mode")}>
                  {modeMeta.map((item) => {
                    const available = modeAvailability(item.id);
                    return (
                      <button
                        key={item.id}
                        type="button"
                        role="radio"
                        aria-checked={mode === item.id}
                        disabled={!available}
                        title={!available ? modeReason(item.id) : undefined}
                        className={cx(
                          "segment-option",
                          mode === item.id && "is-selected",
                        )}
                        onClick={() => {
                          setMode(item.id);
                          setSubmitError("");
                        }}
                      >
                        <strong>{choose(item.titleZh, item.titleEn)}</strong>
                        <small>{choose(item.shortZh, item.shortEn)}</small>
                      </button>
                    );
                  })}
                </div>
                {!loadError && !loading && !realAvailable ? (
                  <p className="composer-connection-note">
                    <CircleDot size={12} aria-hidden="true" />
                    <span>
                      {configuredProviders.length
                        ? failedProviders.length
                          ? choose(
                              "真实模式已锁定：连接测试失败或尚未完成，请前往设置重新测试。",
                              "Live modes are locked: a connection test failed or is still missing. Re-test in Settings.",
                            )
                          : choose(
                              "真实模式已锁定：尚未验证 Provider 连接。",
                              "Live modes are locked until a provider connection is verified.",
                            )
                        : choose(
                            "未配置真实 Provider；Demo 与人工比较可直接使用。",
                            "No live provider is configured; Demo and manual comparison are ready.",
                          )}
                    </span>
                    <Link to="/settings" className="text-link">
                      {choose("前往设置", "Open Settings")}
                      <ChevronRight size={11} aria-hidden="true" />
                    </Link>
                  </p>
                ) : null}
                {!modeAvailability(mode) && mode !== "manual" ? (
                  <p className="composer-connection-note composer-connection-note--error" role="status">
                    <LockKeyhole size={12} aria-hidden="true" />
                    <span>{modeReason(mode)}</span>
                    <Link to="/settings" className="text-link">
                      {choose("测试连接", "Test connection")}
                      <ChevronRight size={11} aria-hidden="true" />
                    </Link>
                  </p>
                ) : null}
                {mode === "single_model" && activeProvider ? (
                  <p className="field__hint mt-2">
                    {choose(
                      "同一模型将分别承担不同专家角色，每个角色拥有独立上下文；不会共享第一轮回答。",
                      "One model takes each role in a separate context; first-round answers are never shared.",
                    )}
                  </p>
                ) : null}
                {mode === "multi_model" ? (
                  <p className="field__hint mt-2">
                    {choose(
                      "实际调用至少两个已连接模型（可来自同一 Provider 的两个模型）。系统还会用同一道标准化问题分别探查模型，以便公平比较。",
                      "At least two connected models are called independently, including two models on the same provider. Each receives one identical probe for fair comparison.",
                    )}
                  </p>
                ) : null}
                {mode === "manual" ? (
                  <p className="field__hint mt-2">
                    {choose(
                      "下一步将粘贴来自 ChatGPT、DeepSeek、Claude 或 Gemini 的回答，再做人工评审与可选自动质询。",
                      "Next you will paste answers from ChatGPT, DeepSeek, Claude or Gemini for human appraisal and optional automated review.",
                    )}
                  </p>
                ) : null}
              </div>

              <div>
                <div className="option-group__heading">
                  <p>{choose("背景控制 / CONTEXT", "Personalisation control")}</p>
                  <Link to="/preferences" className="text-link !text-[9px]">
                    {choose("管理个人资料", "Manage profile")}
                    <ChevronRight size={12} aria-hidden="true" />
                  </Link>
                </div>
                <div className="personalization-options" role="radiogroup" aria-label={choose("背景控制模式", "Personalisation mode")}>
                  {personalisationModes.map((item) => (
                    <button
                      key={item.id}
                      type="button"
                      role="radio"
                      aria-checked={personalization === item.id}
                      className={cx(
                        "radio-option",
                        personalization === item.id && "is-selected",
                      )}
                      onClick={() => {
                        personalizationTouchedRef.current = true;
                        setPersonalization(item.id);
                        if (item.id === "zero_context") setUseSavedContext(false);
                      }}
                    >
                      <span className="radio-option__dot" aria-hidden="true" />
                      <span>
                        <strong>{choose(item.titleZh, item.titleEn)}</strong>
                        <small>{choose(item.descZh, item.descEn)}</small>
                      </span>
                    </button>
                  ))}
                </div>
                {(personalization === "personalised" || personalization === "challenge_me") &&
                !profile.consent_to_use ? (
                  <p className="composer-note composer-note--warning">
                    <CircleDot size={12} aria-hidden="true" />
                    {choose(
                      "你尚未授权保存个人资料；本次只使用当前输入，不会附加任何历史背景。",
                      "Saved context is not authorised. This run uses only your current input and attaches no history.",
                    )}
                  </p>
                ) : null}
                <SavedContextControl
                  profile={profile}
                  mode={personalization}
                  checked={useSavedContext}
                  onChange={setUseSavedContext}
                />
              </div>

              <div className="composer-bottom">
                <div className="rounds-and-provider">
                  <div className="rounds-control" aria-label={choose("最多补充评估轮数", "Maximum supplemental rounds")}>
                    <span className="rounds-control__label">
                      {choose("补充轮数", "Re-evaluation")}
                    </span>
                    <button
                      type="button"
                      className="round-btn"
                      disabled={maxRounds <= 0}
                      onClick={() => setMaxRounds((value) => Math.max(0, value - 1))}
                      aria-label={choose("减少一轮", "Decrease rounds")}
                    >
                      <Minus size={13} aria-hidden="true" />
                    </button>
                    <output aria-live="polite">{maxRounds}</output>
                    <button
                      type="button"
                      className="round-btn"
                      disabled={maxRounds >= 2}
                      onClick={() => setMaxRounds((value) => Math.min(2, value + 1))}
                      aria-label={choose("增加一轮", "Increase rounds")}
                    >
                      <Plus size={13} aria-hidden="true" />
                    </button>
                  </div>
                  {mode === "single_model" && activeProvider ? (
                    <select
                      className="provider-select"
                      aria-label={choose("选择模型", "Select model")}
                      value={`${selectedProvider}|${selectedModel}`}
                      onChange={(event) => {
                        const [providerId, modelId] = event.target.value.split("|");
                        setSelectedProvider(providerId);
                        setSelectedModel(modelId);
                      }}
                    >
                      {connectedEndpoints.map(({ provider, model }) => (
                        <option
                          key={`${provider.id}-${model.id}`}
                          value={`${provider.id}|${model.id}`}
                        >
                          {provider.name} · {model.name}
                        </option>
                      ))}
                    </select>
                  ) : null}
                </div>
                <Button
                  variant="primary"
                  size="lg"
                  loading={submitting}
                  disabled={submitting || (mode !== "manual" && !modeAvailability(mode))}
                  onClick={() => void launchCouncil()}
                  trailingArrow
                >
                  {mode === "manual"
                    ? choose("准备人工材料", "Prepare comparisons")
                    : mode === "demo"
                      ? choose("开启演示议会", "Convene demo council")
                      : choose("开启专家议会", "Convene the council")}
                </Button>
              </div>
            </div>

            <AnimatePresence>
              {submitError ? (
                <motion.div
                  className="composer-error"
                  role="alert"
                  initial={{ opacity: 0, height: 0 }}
                  animate={{ opacity: 1, height: "auto" }}
                  exit={{ opacity: 0, height: 0 }}
                >
                  {submitError}
                </motion.div>
              ) : null}
            </AnimatePresence>
            <div className="composer-disclosure">
              <Sparkles size={13} aria-hidden="true" />
              <span>
                {choose(
                  "所有专家都是 AI 模拟的专业角色，并非真人。Demo 内容为预设模拟结果；真实模式会记录每次调用与失败，绝不伪造模型回答。",
                  "Every expert is an AI-simulated professional role, not a human. Demo content is preset simulation; live runs record real calls and failures and never invent a model's answer.",
                )}
              </span>
            </div>
          </motion.div>
        </div>
      </section>

      <section className="home-section home-section--cases" id="cases">
        <div className="editorial-container">
          <div className="cases-header">
            <div>
              <p className="eyebrow">{choose("课堂演示档案 / DEMONSTRATION CASES", "DEMONSTRATION CASES")}</p>
              <h2>
                {choose(
                  "从三种真实的复杂问题开始。",
                  "Begin with three questions that resist simple answers.",
                )}
              </h2>
            </div>
            <p>
              {choose(
                "每个案例都有独立专家判断、匿名质询、偏见审计与保留少数意见的综合报告。点击后会自动载入问题。",
                "Each case contains independent findings, anonymous review, bias audit and a report that preserves minority dissent. Select one to load it into the composer.",
              )}
            </p>
          </div>
          {loading ? (
            <div className="case-loading">
              <Spinner label={choose("正在取回案例档案…", "Opening the case archive…")} />
            </div>
          ) : loadError ? (
            <div className="case-loading">
              <p>
                {choose("无法读取演示案例：", "Could not load demo cases: ")} {loadError}
              </p>
              <Button onClick={() => window.location.reload()}>
                {choose("重新载入", "Reload")}
              </Button>
            </div>
          ) : (
            <div className="case-list">
              {demoCases.map((item) => (
                <button
                  key={item.id}
                  type="button"
                  className="case-row"
                  onClick={() => chooseDemoCase(item)}
                  aria-label={choose(`载入案例：${item.title_zh}`, `Load case: ${item.title}`)}
                >
                  <span className="case-row__number">{item.number}</span>
                  <span className="case-row__title">
                    <h3>{choose(item.title_zh, item.title)}</h3>
                    <span>
                      {choose(item.domain_zh, item.domain)} · {item.difficulty}
                    </span>
                  </span>
                  <span className="case-row__question">
                    {choose(item.question_zh, item.question)}
                  </span>
                  <span className="case-row__meta">
                    {item.people_count} {choose("位专家", "voices")}
                    <br />
                    {item.duration_label}
                  </span>
                  <span className="case-row__arrow">
                    <ArrowRight size={16} aria-hidden="true" />
                  </span>
                </button>
              ))}
            </div>
          )}
          <div className="cases-footer-note">
            <span>
              <Check size={13} aria-hidden="true" />
              {choose("全部为完整 Demo，不产生 API 费用", "Every case is a full Demo and incurs no API cost")}
            </span>
            <button
              type="button"
              className="text-link"
              onClick={() => {
                composerRef.current?.scrollIntoView({ behavior: "smooth" });
                window.setTimeout(() => textareaRef.current?.focus(), 550);
              }}
            >
              {choose("我有自己的问题", "I have my own question")}
              <ArrowDown size={13} aria-hidden="true" />
            </button>
          </div>
        </div>
      </section>

      <section className="home-section home-section--method">
        <div className="editorial-container">
          <div className="method-heading">
            <p className="eyebrow">{choose("工作方式 / THE PROTOCOL", "THE PROTOCOL")}</p>
            <h2>
              {choose(
                "七个阶段。没有投票。",
                "Seven stages. No majority vote.",
              )}
              <br />
              <em>{choose("只保留有依据的判断。", "Only reasons that survive the room.")}</em>
            </h2>
          </div>
          <div className="method-grid">
            <div className="method-steps">
              {[
                {
                  n: "01",
                  zh: "解释问题，而非急着回答",
                  en: "Interpret before answering",
                  dz: "区分显性要求、硬约束、软偏好、隐藏假设与缺失信息。",
                  de: "Separate explicit requirements, hard constraints, soft preferences, hidden assumptions and missing information.",
                },
                {
                  n: "02",
                  zh: "现场组建专家席",
                  en: "Assemble the room",
                  dz: "按领域与复杂度邀请角色，并解释每位专家为何在场。",
                  de: "Invite roles by domain and complexity, then explain why every seat exists.",
                },
                {
                  n: "03",
                  zh: "隔离上下文，独立盲评",
                  en: "Think alone, first",
                  dz: "专家并行作答，彼此看不到第一轮回答，默认也看不到你的历史偏好。",
                  de: "Experts answer in parallel without seeing peers—or your history by default.",
                },
                {
                  n: "04",
                  zh: "匿名交叉质询",
                  en: "Cross-examine anonymously",
                  dz: "隐藏身份与模型品牌、打乱顺序，只对论证、证据和遗漏发问。",
                  de: "Hide identities and brands, shuffle answers, then examine claims, evidence and omissions.",
                },
                {
                  n: "05",
                  zh: "偏见与盲点审计",
                  en: "Audit bias and blind spots",
                  dz: "检查迎合、锚定、提前收束、群体思维等八种偏差，并引用文本依据。",
                  de: "Check eight biases—from sycophancy to premature closure—with textual evidence and uncertainty.",
                },
                {
                  n: "06",
                  zh: "让主席判断是否继续",
                  en: "Let the chair decide",
                  dz: "只有在出现关键遗漏或分歧时才追加评估，轮数由你控制。",
                  de: "Request re-evaluation only for material gaps or disagreement; you control the rounds.",
                },
                {
                  n: "07",
                  zh: "综合，但不抹平分歧",
                  en: "Synthesise without flattening",
                  dz: "保留合理少数意见、未核实说法与可改变结论的条件。",
                  de: "Retain defensible minority views, unverified claims and the conditions that could change the conclusion.",
                },
              ].map((step) => (
                <article className="method-step" key={step.n}>
                  <span className="method-step__index">{step.n}</span>
                  <div>
                    <h3>{choose(step.zh, step.en)}</h3>
                    <p>{choose(step.dz, step.de)}</p>
                  </div>
                </article>
              ))}
            </div>
            <aside className="method-card">
              <p className="eyebrow">{choose("个性化声明 / AGENCY BY DESIGN", "AGENCY BY DESIGN")}</p>
              <blockquote className="method-card__quote">
                {choose(
                  "偏好可以改变顺序，",
                  "Preferences may change the order—",
                )}
                <em>{choose("但不能让选项消失。", "never erase the options.")}</em>
              </blockquote>
              <div className="method-card__rule" />
              <div className="method-card__comparison">
                <div>
                  <span>{choose("Before", "Before")}</span>
                  <strong>{choose("无背景盲评", "Blind baseline")}</strong>
                </div>
                <ArrowRight size={18} aria-hidden="true" />
                <div>
                  <span>{choose("After", "After")}</span>
                  <strong>{choose("偏好排序", "Preference-aware")}</strong>
                </div>
              </div>
              <p className="method-card__note">
                {choose(
                  "在默认的 Objective First 模式中，专家先在不读取个人资料的情况下完成全面分析；随后才显示偏好如何改变推荐顺序，并逐项解释原因。",
                  "In the default Objective First mode, experts complete a full blind analysis before your profile is introduced. You then see exactly how preferences change the ranking—and why.",
                )}
              </p>
              <div className="method-card__link">
                <Link to="/preferences" className="text-link">
                  {choose("查看背景如何被使用", "Inspect context controls")}
                  <ArrowUpRight size={13} aria-hidden="true" />
                </Link>
              </div>
            </aside>
          </div>
        </div>
      </section>
    </div>
  );
}

