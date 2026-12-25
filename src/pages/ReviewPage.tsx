import {
  AlertCircle,
  AlertTriangle,
  ArrowRight,
  Bot,
  CheckCircle2,
  ChevronRight,
  CircleHelp,
  Eye,
  EyeOff,
  Flag,
  GitCompareArrows,
  Info,
  Lightbulb,
  LockKeyhole,
  MessageCircleQuestion,
  RefreshCcw,
  Scale,
  Send,
  ShieldAlert,
  SlidersHorizontal,
  UserPlus,
  Users,
  X,
} from "lucide-react";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";
import { SessionHeader } from "../components/SessionHeader";
import {
  EvidenceAnchorView,
  RunControlSummary,
  RunProvenanceBanner,
  failedExperts,
  formatFallback,
} from "../components/RunProvenance";
import {
  Badge,
  Button,
  DemoBadge,
  EmptyState,
  ErrorState,
  Modal,
  PageLoader,
  cx,
} from "../components/ui";
import { api, errorMessage } from "../lib/api";
import { useApp } from "../lib/app-context";
import { formatDate, formatDuration } from "../lib/format";
import type {
  BiasFinding,
  CompareModelsResponse,
  CrossReview,
  IdentityRevealEntry,
  ModelComparison,
  Session,
} from "../types";

type ReviewTab = "cross" | "bias" | "tension" | "models";
type ActionType =
  | "what_missing"
  | "challenge_consensus"
  | "ask_expert"
  | "remove_bias"
  | "follow_up"
  | "reopen";

interface ActionOutcome {
  tone: "warning" | "error" | "success";
  message: string;
}

interface RevealedIdentity extends IdentityRevealEntry {
  alias: string;
}

function revealedIdentityList(
  mapping: CompareModelsResponse["identity_map"] | undefined,
): RevealedIdentity[] {
  if (!mapping) return [];
  if (Array.isArray(mapping)) {
    return mapping.map((entry, index) => ({
      ...entry,
      alias: entry.alias ?? `#${index + 1}`,
    }));
  }
  return Object.entries(mapping).map(([alias, entry]) =>
    typeof entry === "string"
      ? { alias, provider: entry }
      : { ...entry, alias: entry.alias ?? alias },
  );
}

const biasStatusLabels: Record<
  BiasFinding["assessment"],
  { zh: string; en: string; tone: "danger" | "ochre" | "moss" | "neutral" }
> = {
  likely: { zh: "可能明显", en: "Likely", tone: "danger" },
  possible: { zh: "值得警惕", en: "Possible", tone: "ochre" },
  not_observed: { zh: "未观察到", en: "Not observed", tone: "moss" },
  insufficient_evidence: {
    zh: "证据不足",
    en: "Insufficient evidence",
    tone: "neutral",
  },
};

const flagLabels: Record<string, { zh: string; en: string }> = {
  missing_alternatives: { zh: "遗漏替代方案", en: "Missing alternatives" },
  unsupported_claims: { zh: "主张缺乏支撑", en: "Unsupported claims" },
  logical_inconsistency: { zh: "逻辑不一致", en: "Logical inconsistency" },
  contradiction: { zh: "前后矛盾", en: "Contradiction" },
  weak_evidence: { zh: "证据薄弱", en: "Weak evidence" },
  incorrect_assumption: { zh: "错误假设", en: "Incorrect assumption" },
  excessive_agreement: { zh: "过度赞同", en: "Excessive agreement" },
  over_personalisation: { zh: "过度个性化", en: "Over-personalisation" },
};

const stanceLabels: Record<string, { zh: string; en: string }> = {
  support: { zh: "支持", en: "Support" },
  qualified_support: { zh: "有保留地支持", en: "Qualified support" },
  challenge: { zh: "提出挑战", en: "Challenge" },
};

export function ReviewPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  const { choose, locale, toast } = useApp();
  const [session, setSession] = useState<Session | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<{ message: string; notFound: boolean } | null>(null);
  const [tab, setTab] = useState<ReviewTab>("cross");
  const [comparisonReveal, setComparisonReveal] = useState<CompareModelsResponse | null>(
    null,
  );
  const [comparisonLoading, setComparisonLoading] = useState(false);
  const [comparisonError, setComparisonError] = useState("");
  const [revealTargets, setRevealTargets] = useState(false);
  const [stanceFilter, setStanceFilter] = useState("all");
  const [activeAction, setActiveAction] = useState<ActionType | null>(null);
  const [actionRunning, setActionRunning] = useState<ActionType | null>(null);
  const [actionError, setActionError] = useState("");
  const [actionOutcome, setActionOutcome] = useState<ActionOutcome | null>(null);
  const [promptDraft, setPromptDraft] = useState("");
  const [targetExpertId, setTargetExpertId] = useState("");
  const [newExpert, setNewExpert] = useState({
    name: "",
    role: "",
    expertise: "",
    objectives: "",
  });
  const [ratingDrafts, setRatingDrafts] = useState<
    Record<
      string,
      {
        coverage: number;
        accuracy: number;
        evidence: number;
        diversity: number;
        notes: string;
      }
    >
  >({});
  const [ratingSaving, setRatingSaving] = useState<string | null>(null);
  const [refreshKey, setRefreshKey] = useState(0);
  const tabRefs = useRef<Partial<Record<ReviewTab, HTMLButtonElement | null>>>({});
  const actionLockRef = useRef(false);
  const comparisonLockRef = useRef(false);
  const ratingLockRef = useRef(false);

  useEffect(() => {
    setComparisonReveal(null);
    setComparisonError("");
    setComparisonLoading(false);
    setActionOutcome(null);
    setRevealTargets(false);
  }, [id]);

  useEffect(() => {
    const requestedTab = searchParams.get("tab");
    if (
      requestedTab === "cross" ||
      requestedTab === "bias" ||
      requestedTab === "tension" ||
      requestedTab === "models"
    ) {
      setTab(requestedTab);
    }
  }, [searchParams]);

  useEffect(() => {
    if (!id) return;
    let cancelled = false;
    let timer: number | undefined;
    setLoading(true);
    setError(null);

    async function load() {
      try {
        const next = await api.getSession(id as string);
        if (cancelled) return;
        setSession(next);
        setLoading(false);
        if (next.status === "queued" || next.status === "running") {
          timer = window.setTimeout(load, 600);
        }
      } catch (caught) {
        if (cancelled) return;
        setLoading(false);
        setError({
          message: errorMessage(caught),
          notFound:
            caught instanceof Error &&
            "status" in caught &&
            (caught as { status?: number }).status === 404,
        });
      }
    }

    void load();
    return () => {
      cancelled = true;
      if (timer) window.clearTimeout(timer);
    };
  }, [id, refreshKey]);

  useEffect(() => {
    if (!session) return;
    const next: typeof ratingDrafts = {};
    for (const item of comparisonReveal?.model_comparison ?? []) {
      const saved = item.human_rating ?? session.manual_ratings?.[item.id];
      next[item.id] = {
        coverage: saved?.coverage ?? 3,
        accuracy: saved?.accuracy ?? 3,
        evidence: saved?.evidence ?? 3,
        diversity: saved?.diversity ?? 3,
        notes: saved?.notes ?? "",
      };
    }
    setRatingDrafts(next);
  }, [session?.id, comparisonReveal?.revealed_at]);

  const filteredReviews = useMemo(() => {
    if (!session) return [];
    return session.cross_reviews.filter(
      (review) => stanceFilter === "all" || review.stance === stanceFilter,
    );
  }, [session, stanceFilter]);

  const revealedIdentities = useMemo(
    () => revealedIdentityList(comparisonReveal?.identity_map),
    [comparisonReveal],
  );
  const revealedComparisons = useMemo<ModelComparison[]>(() => {
    if (!session || !comparisonReveal) return [];
    return comparisonReveal.model_comparison.map((item) => {
      const fallbackRating =
        item.human_rating ??
        session.manual_ratings?.[item.id] ??
        session.model_comparison.find((entry) => entry.id === item.id)?.human_rating;
      return fallbackRating ? { ...item, human_rating: fallbackRating } : item;
    });
  }, [comparisonReveal, session]);

  const openAction = useCallback((action: ActionType) => {
    setActionError("");
    setPromptDraft("");
    setTargetExpertId("");
    setNewExpert({ name: "", role: "", expertise: "", objectives: "" });
    setActiveAction(action);
  }, []);

  const selectTab = useCallback(
    (next: ReviewTab) => {
      setTab(next);
      setSearchParams(
        (current) => {
          const updated = new URLSearchParams(current);
          if (next === "cross") updated.delete("tab");
          else updated.set("tab", next);
          return updated;
        },
        { replace: true },
      );
    },
    [setSearchParams],
  );

  useEffect(() => {
    if (
      !session ||
      searchParams.get("action") !== "ask_expert" ||
      session.status === "queued" ||
      session.status === "running" ||
      session.status === "failed"
    ) {
      return;
    }
    openAction("ask_expert");
    setSearchParams(
      (current) => {
        const updated = new URLSearchParams(current);
        updated.delete("action");
        return updated;
      },
      { replace: true },
    );
  }, [openAction, searchParams, session, setSearchParams]);

  async function unblindModelComparison() {
    if (!session || comparisonLockRef.current || comparisonReveal) return;
    comparisonLockRef.current = true;
    setComparisonLoading(true);
    setComparisonError("");
    try {
      const result = await api.getCompareModels(session.id);
      setComparisonReveal(result);
      toast(
        choose(
          "模型身份已显式解盲；仅供当前阅卷视角查看。",
          "Model identities are now explicitly unblinded for this debrief view.",
        ),
        "success",
      );
    } catch (caught) {
      setComparisonError(errorMessage(caught));
    } finally {
      comparisonLockRef.current = false;
      setComparisonLoading(false);
    }
  }

  async function runAction(
    action: ActionType,
    payload: Record<string, unknown> = {},
  ) {
    if (!session || actionLockRef.current) return;
    actionLockRef.current = true;
    setActionRunning(action);
    setActionError("");
    setActionOutcome(null);
    try {
      const result = await api.runAction(session.id, {
        action,
        locale,
        ...payload,
      });
      if (action === "remove_bias" && result.created_session_id) {
        toast(
          choose("已隔离个人背景并创建客观复评。", "A context-free re-evaluation has been created."),
          "success",
        );
        setActiveAction(null);
        navigate(`/chamber/${result.created_session_id}`);
        return;
      }
      const beforeFailures = new Set(failedExperts(session).map((expert) => expert.id));
      const afterFailures = failedExperts(result.session);
      const newFailures = afterFailures.filter((expert) => !beforeFailures.has(expert.id));
      const partialResult =
        result.session.status === "partial" ||
        Boolean(result.session.partial) ||
        Boolean(result.session.degraded) ||
        newFailures.length > 0;
      const failedResult = result.session.status === "failed";
      setSession(result.session);
      const messages: Partial<Record<ActionType, string>> = {
        what_missing: choose("遗漏探索已完成。", "Missing-angle exploration complete."),
        challenge_consensus: choose("反方质询已完成。", "Consensus challenge complete."),
        ask_expert: choose("新专家已加入并完成独立评估。", "The new expert joined and completed an independent review."),
        follow_up: choose("追问已记录。", "Follow-up recorded."),
        reopen: choose("新信息已触发补充评估。", "New information reopened the evaluation."),
      };
      if (failedResult) {
        const message =
          result.session.error ||
          choose(
            "本轮操作失败；已有记录保持不变，未补写缺失回答。",
            "This action failed. Existing records are unchanged and no missing answer was invented.",
          );
        setActionError(message);
        setActionOutcome({ tone: "error", message });
      } else if (partialResult) {
        const failedNames = afterFailures.map((expert) => expert.name);
        const detail = failedNames.length
          ? choose(
              `失败席位：${failedNames.join("、")}。`,
              `Failed seats: ${failedNames.join(", ")}.`,
            )
          : "";
        setActionOutcome({
          tone: "warning",
          message: choose(
            `本轮操作仅部分完成。${detail}结果只包含成功返回的内容，没有伪造缺失分析。`,
            `This action completed only partially. ${detail} Results contain only returned outputs; missing analysis was not fabricated.`,
          ),
        });
        setActiveAction(null);
        toast(
          choose("操作部分完成；详情已显示在评审页。", "Action partially completed; details are shown in Review."),
          "info",
        );
      } else {
        setActiveAction(null);
        toast(messages[action] ?? choose("操作完成。", "Action complete."), "success");
      }
    } catch (caught) {
      setActionError(errorMessage(caught));
    } finally {
      actionLockRef.current = false;
      setActionRunning(null);
    }
  }

  function submitActionModal() {
    if (!activeAction || actionRunning) return;
    if (activeAction === "ask_expert") {
      if (!newExpert.name.trim() || !newExpert.role.trim()) {
        setActionError(choose("请填写专家姓名与专业角色。", "Add the expert's name and role."));
        return;
      }
      void runAction(activeAction, {
        expert: {
          name: newExpert.name.trim(),
          role: newExpert.role.trim(),
          expertise: newExpert.expertise
            .split(/[,，\n]/)
            .map((item) => item.trim())
            .filter(Boolean),
          objectives: newExpert.objectives
            .split(/[,，\n]/)
            .map((item) => item.trim())
            .filter(Boolean),
        },
      });
      return;
    }
    if (activeAction === "remove_bias") {
      void runAction(activeAction);
      return;
    }
    if (!promptDraft.trim() && activeAction !== "what_missing" && activeAction !== "challenge_consensus") {
      setActionError(choose("请输入要补充的内容。", "Enter what you want to add."));
      return;
    }
    void runAction(activeAction, {
      prompt: promptDraft.trim(),
      target_expert_id: targetExpertId || undefined,
    });
  }

  async function saveManualRating(item: ModelComparison) {
    if (!session || ratingLockRef.current) return;
    const draft = ratingDrafts[item.id];
    if (!draft) return;
    ratingLockRef.current = true;
    setRatingSaving(item.id);
    try {
      const result = await api.runAction(session.id, {
        action: "manual_rating",
        model_id: item.id,
        rating: draft,
      });
      setSession(result.session);
      setComparisonReveal((current) =>
        current
          ? {
              ...current,
              model_comparison: current.model_comparison.map((entry) =>
                entry.id === item.id ? { ...entry, human_rating: draft } : entry,
              ),
            }
          : current,
      );
      toast(choose("人工评审已保存。", "Human appraisal saved."), "success");
    } catch (caught) {
      toast(errorMessage(caught), "error");
    } finally {
      ratingLockRef.current = false;
      setRatingSaving(null);
    }
  }

  if (loading && !session) {
    return <PageLoader label={choose("正在读取交叉评审记录…", "Opening cross-review record…")} />;
  }
  if (error || !session) {
    return (
      <ErrorState
        title={
          error?.notFound
            ? choose("没有找到这次议会", "This council could not be found")
            : choose("暂时无法读取评审记录", "The review record is unavailable")
        }
        message={error?.message ?? choose("请发起新议题或核对本地服务。", "Start a new inquiry or check the local service.")}
        retry={() => setRefreshKey((value) => value + 1)}
        action={
          <Link to="/" className="btn btn--secondary btn--md">
            <span>{choose("发起新议题", "Start a new inquiry")}</span>
          </Link>
        }
      />
    );
  }

  if (session.status === "queued" || session.status === "running") {
    return (
      <div className="review-wait-page">
        <SessionHeader
          session={session}
          active="review"
          onSessionUpdate={setSession}
        />
        <div className="editorial-container">
          <RunProvenanceBanner session={session} />
        </div>
        <PageLoader
          label={choose(
            "专家仍在盲评或质询。评审页会随流程自动更新…",
            "The council is still reviewing. This page will update as stages complete…",
          )}
        />
        <div className="review-wait-actions">
          <Link to={`/chamber/${session.id}`} className="btn btn--primary btn--md">
            <span>{choose("观看会议室进程", "Watch the chamber")}</span>
            <ArrowRight size={16} aria-hidden="true" />
          </Link>
        </div>
      </div>
    );
  }

  if (session.status === "failed") {
    return (
      <div className="review-failed-page">
        <SessionHeader
          session={session}
          active="review"
          onSessionUpdate={setSession}
        />
        <div className="editorial-container">
          <RunProvenanceBanner session={session} />
          <RunControlSummary session={session} />
        </div>
        <ErrorState
          title={choose("评审流程未完成", "The review did not complete")}
          message={
            session.error ||
            choose(
              "系统保留了已完成记录，不会补齐失败模型的回答。",
              "Completed records are preserved; failed model answers are left unfilled.",
            )
          }
          action={
            <Link to="/" className="btn btn--primary btn--md">
              <span>{choose("重新发起评估", "Start a new evaluation")}</span>
            </Link>
          }
        />
      </div>
    );
  }

  const report = session.report;
  const materialFlags = session.cross_reviews.reduce(
    (total, review) =>
      total + review.flags.filter((flag) => flag.severity === "material").length,
    0,
  );
  const disagreements = report?.disagreements ?? [];
  const expertName = (expertId: string) =>
    session.experts.find((expert) => expert.id === expertId)?.name ?? expertId;
  const targetName = (review: CrossReview) =>
    revealTargets
      ? session.experts.find((expert) => expert.id === review.target_expert_id)?.name ??
        review.target_label
      : review.target_label;

  const tabs: Array<{
    id: ReviewTab;
    number: string;
    zh: string;
    en: string;
    count?: number;
  }> = [
    { id: "cross", number: "01", zh: "匿名交叉评审", en: "Cross-review", count: session.cross_reviews.length },
    { id: "bias", number: "02", zh: "偏见与盲点", en: "Bias audit", count: session.bias_audit?.findings.length },
    { id: "tension", number: "03", zh: "分歧与复核", en: "Tension & revision", count: disagreements.length },
    {
      id: "models",
      number: "04",
      zh: "模型比较",
      en: "Model comparison",
      count:
        comparisonReveal?.model_comparison.length ?? session.model_comparison.length,
    },
  ];

  function handleTabKeyDown(
    event: React.KeyboardEvent<HTMLButtonElement>,
    currentIndex: number,
  ) {
    let nextIndex: number | null = null;
    if (event.key === "ArrowRight") nextIndex = (currentIndex + 1) % tabs.length;
    if (event.key === "ArrowLeft") {
      nextIndex = (currentIndex - 1 + tabs.length) % tabs.length;
    }
    if (event.key === "Home") nextIndex = 0;
    if (event.key === "End") nextIndex = tabs.length - 1;
    if (nextIndex === null) return;
    event.preventDefault();
    const nextTab = tabs[nextIndex];
    selectTab(nextTab.id);
    tabRefs.current[nextTab.id]?.focus();
  }

  return (
    <div className="review-page">
      <SessionHeader
        session={session}
        active="review"
        onSessionUpdate={setSession}
      />
      <div className="editorial-container review-shell">
        <header className="review-hero">
          <div className="review-hero__main">
            <div className="review-hero__eyebrow">
              <span>02</span>
              <p className="eyebrow">
                {choose("交叉评审 / THE ROOM UNDER REVIEW", "THE ROOM UNDER REVIEW")}
              </p>
            </div>
            <h1>
              {choose("把共识放在显微镜下。", "Put the consensus under glass.")}
            </h1>
            <p>
              {choose(
                "第一轮身份与模型品牌已被遮蔽。这里记录每位评审如何检查遗漏、证据、逻辑与迎合，也保留主席决定“是否继续追问”的依据。",
                "First-round identities and model brands are masked. This record shows how reviewers examined gaps, evidence, logic and sycophancy—and why the chair chose whether to ask again.",
              )}
            </p>
          </div>
          <dl className="review-hero__metrics">
            <div>
              <dt>{choose("匿名评审", "Cross-reviews")}</dt>
              <dd>{session.cross_reviews.length}</dd>
            </div>
            <div>
              <dt>{choose("实质质疑", "Material flags")}</dt>
              <dd>{materialFlags}</dd>
            </div>
            <div>
              <dt>{choose("未解决分歧", "Unresolved tensions")}</dt>
              <dd>{disagreements.length}</dd>
            </div>
            <div>
              <dt>{choose("补充轮次", "Extra rounds")}</dt>
              <dd>{session.rounds_completed}</dd>
            </div>
          </dl>
        </header>

        <RunProvenanceBanner session={session} />
        <RunControlSummary session={session} />

        <section className="special-actions" aria-labelledby="actions-title">
          <div className="special-actions__head">
            <div>
              <p className="eyebrow">{choose("继续追问 / KEEP PRESSING", "KEEP PRESSING")}</p>
              <h2 id="actions-title">{choose("不要让报告替你结束讨论。", "Do not let the report end the discussion.")}</h2>
            </div>
            <p>
              {choose(
                "每个动作都调用真实工作流并写回本次记录；运行中的反馈与失败都会如实显示。",
                "Every action runs through the workflow and writes back to this record; progress and failures remain visible.",
              )}
            </p>
          </div>
          <div className="special-actions__grid">
            {(
              [
                {
                  id: "what_missing" as ActionType,
                  icon: <Eye size={17} aria-hidden="true" />,
                  zh: "What am I missing?",
                  en: "What am I missing?",
                  dz: "专门寻找被遗漏的方向",
                  de: "Search for what everyone overlooked",
                },
                {
                  id: "challenge_consensus" as ActionType,
                  icon: <Scale size={17} aria-hidden="true" />,
                  zh: "挑战共识",
                  en: "Challenge consensus",
                  dz: "邀请反方拆解主流结论",
                  de: "Let a dissenting voice attack the majority",
                },
                {
                  id: "ask_expert" as ActionType,
                  icon: <UserPlus size={17} aria-hidden="true" />,
                  zh: "邀请新专家",
                  en: "Ask another expert",
                  dz: "指定角色、专长与职责",
                  de: "Invite a new role and define its remit",
                },
                {
                  id: "remove_bias" as ActionType,
                  icon: <SlidersHorizontal size={17} aria-hidden="true" />,
                  zh: "移除我的背景",
                  en: "Remove my bias",
                  dz: "以零背景创建客观复评",
                  de: "Rerun in a clean, context-free session",
                },
                {
                  id: "follow_up" as ActionType,
                  icon: <MessageCircleQuestion size={17} aria-hidden="true" />,
                  zh: "追问专家",
                  en: "Ask a follow-up",
                  dz: "追问单席或整个委员会",
                  de: "Question one seat or the whole council",
                },
                {
                  id: "reopen" as ActionType,
                  icon: <RefreshCcw size={17} aria-hidden="true" />,
                  zh: "重开讨论",
                  en: "Reopen discussion",
                  dz: "加入新信息并重新评估",
                  de: "Add new information and re-evaluate",
                },
              ] as const
            ).map((action) => (
              <button
                type="button"
                key={action.id}
                className="special-action"
                onClick={() => openAction(action.id)}
                disabled={actionRunning !== null}
              >
                <span className="special-action__icon">{action.icon}</span>
                <span>
                  <strong>{choose(action.zh, action.en)}</strong>
                  <small>{choose(action.dz, action.de)}</small>
                </span>
                <ArrowRight size={15} aria-hidden="true" />
              </button>
            ))}
          </div>
        </section>

        {actionOutcome ? (
          <div
            className={cx(
              "action-outcome",
              `action-outcome--${actionOutcome.tone}`,
            )}
            role={actionOutcome.tone === "error" ? "alert" : "status"}
          >
            {actionOutcome.tone === "error" ? (
              <AlertCircle size={17} aria-hidden="true" />
            ) : (
              <Info size={17} aria-hidden="true" />
            )}
            <p>{actionOutcome.message}</p>
            <button
              type="button"
              className="icon-btn"
              onClick={() => setActionOutcome(null)}
              aria-label={choose("关闭提示", "Dismiss notice")}
            >
              <X size={15} aria-hidden="true" />
            </button>
          </div>
        ) : null}

        <div className="review-tabs" role="tablist" aria-label={choose("评审内容", "Review sections")}>
          {tabs.map((item, index) => (
            <button
              key={item.id}
              type="button"
              ref={(node) => {
                tabRefs.current[item.id] = node;
              }}
              role="tab"
              id={`review-tab-${item.id}`}
              aria-controls={`review-panel-${item.id}`}
              aria-selected={tab === item.id}
              tabIndex={tab === item.id ? 0 : -1}
              className={cx("review-tab", tab === item.id && "is-active")}
              onClick={() => selectTab(item.id)}
              onKeyDown={(event) => handleTabKeyDown(event, index)}
            >
              <span>{item.number}</span>
              <strong>{choose(item.zh, item.en)}</strong>
              {item.count !== undefined ? <em>{item.count}</em> : null}
            </button>
          ))}
        </div>

        <div className="review-content">
          {tab === "cross" ? (
            <section
              className="review-panel"
              id="review-panel-cross"
              aria-labelledby="review-tab-cross"
              role="tabpanel"
            >
              <div className="review-panel__toolbar">
                <div>
                  <p className="eyebrow">{choose("匿名质询记录", "Anonymous cross-review")}</p>
                  <h2>{choose("谁挑战了谁的什么判断？", "Who challenged which claim—and why?")}</h2>
                </div>
                <div className="review-toolbar-actions">
                  <div className="filter-chips" aria-label={choose("按立场筛选", "Filter by stance")}>
                    {[
                      { id: "all", zh: "全部", en: "All" },
                      { id: "challenge", zh: "挑战", en: "Challenges" },
                      {
                        id: "qualified_support",
                        zh: "有保留",
                        en: "Qualified",
                      },
                      { id: "support", zh: "支持", en: "Support" },
                    ].map((filter) => (
                      <button
                        type="button"
                        key={filter.id}
                        aria-pressed={stanceFilter === filter.id}
                        className={cx(stanceFilter === filter.id && "is-active")}
                        onClick={() => setStanceFilter(filter.id)}
                      >
                        {choose(filter.zh, filter.en)}
                      </button>
                    ))}
                  </div>
                  <button
                    type="button"
                    className="reveal-toggle"
                    onClick={() => setRevealTargets((value) => !value)}
                    aria-pressed={revealTargets}
                  >
                    {revealTargets ? (
                      <EyeOff size={14} aria-hidden="true" />
                    ) : (
                      <Eye size={14} aria-hidden="true" />
                    )}
                    {revealTargets
                      ? choose("重新匿名", "Re-mask targets")
                      : choose("揭示对象身份", "Reveal targets")}
                  </button>
                </div>
              </div>
              <div className="review-anonymity-note">
                <Eye size={15} aria-hidden="true" />
                <p>
                  {choose(
                    "评审专家作答时看到的是打乱顺序的匿名回答，不含姓名、模型品牌或第一轮身份；你作为评估所有者可在此选择是否对照真实席位。",
                    "Reviewers saw shuffled anonymous answers without names or model brands. As the evaluation owner, you may reveal the mapping here for inspection.",
                  )}
                </p>
              </div>
              {filteredReviews.length ? (
                <div className="cross-review-grid">
                  {filteredReviews.map((review, index) => (
                    <article className="cross-review-card" key={review.id}>
                      <header className="cross-review-card__head">
                        <span className="cross-review-card__index">
                          {String(index + 1).padStart(2, "0")}
                        </span>
                        <div className="cross-review-card__pair">
                          <span>
                            <small>{choose("评审者", "Reviewer")}</small>
                            <strong>{review.reviewer_name}</strong>
                          </span>
                          <ArrowRight size={15} aria-hidden="true" />
                          <span>
                            <small>{revealTargets ? choose("已揭示对象", "Revealed target") : choose("匿名对象", "Anonymised target")}</small>
                            <strong>{targetName(review)}</strong>
                          </span>
                        </div>
                        <Badge
                          tone={
                            review.stance === "challenge"
                              ? "burgundy"
                              : review.stance === "support"
                                ? "moss"
                                : "ochre"
                          }
                        >
                          {choose(stanceLabels[review.stance].zh, stanceLabels[review.stance].en)}
                        </Badge>
                      </header>
                      <p className="cross-review-card__summary">{review.summary}</p>
                      {review.flags.length ? (
                        <div className="flag-list">
                          {review.flags.map((flag, flagIndex) => (
                            <div className="review-flag" key={`${review.id}-${flagIndex}`}>
                              <div className="review-flag__top">
                                <span className={`review-flag__type review-flag__type--${flag.severity}`}>
                                  <Flag size={11} aria-hidden="true" />
                                  {choose(flagLabels[flag.type]?.zh ?? flag.type, flagLabels[flag.type]?.en ?? flag.type)}
                                </span>
                                <span>
                                  {flag.severity === "material"
                                    ? choose("实质", "Material")
                                    : flag.severity === "moderate"
                                      ? choose("中等", "Moderate")
                                      : choose("轻微", "Minor")}
                                </span>
                              </div>
                              <blockquote>“{flag.target_claim}”</blockquote>
                              <p>{flag.critique}</p>
                            </div>
                          ))}
                        </div>
                      ) : (
                        <p className="cross-review-card__no-flags">
                          <CheckCircle2 size={14} aria-hidden="true" />
                          {choose("未记录结构性质疑，仅保留立场摘要。", "No structural challenge recorded; stance summary retained.")}
                        </p>
                      )}
                      <footer>
                        <span>{choose(`第 ${review.round} 轮`, `Round ${review.round}`)}</span>
                        {review.is_demo ? <DemoBadge label="DEMO" /> : null}
                      </footer>
                    </article>
                  ))}
                </div>
              ) : (
                <EmptyState
                  icon={<GitCompareArrows size={21} />}
                  title={choose("该立场下暂无评审记录", "No reviews match this stance")}
                  description={choose("切换筛选条件以查看其他质询。", "Clear the filter to inspect other reviews.")}
                  action={
                    <Button onClick={() => setStanceFilter("all")}>
                      {choose("查看全部", "Show all")}
                    </Button>
                  }
                />
              )}
            </section>
          ) : null}

          {tab === "bias" ? (
            <section
              className="review-panel"
              id="review-panel-bias"
              aria-labelledby="review-tab-bias"
              role="tabpanel"
            >
              <div className="review-panel__toolbar">
                <div>
                  <p className="eyebrow">{choose("偏见与盲点审计", "Bias & blind-spot audit")}</p>
                  <h2>{choose("不计算伪精确百分比，只呈现文本依据。", "No pseudo-precise percentages. Only textual evidence.")}</h2>
                </div>
                {session.bias_audit?.is_demo ? <DemoBadge label={choose("模拟审计", "Simulated audit")} /> : null}
              </div>
              {session.bias_audit ? (
                <>
                  <div className="bias-overview">
                    <ShieldAlert size={24} strokeWidth={1.35} aria-hidden="true" />
                    <div>
                      <p>{session.bias_audit.summary}</p>
                      <small>{session.bias_audit.method_note}</small>
                    </div>
                  </div>
                  <div className="bias-list">
                    {session.bias_audit.findings.map((finding, index) => {
                      const status = biasStatusLabels[finding.assessment];
                      return (
                        <article className="bias-row" key={finding.bias}>
                          <span className="bias-row__number">
                            {String(index + 1).padStart(2, "0")}
                          </span>
                          <div className="bias-row__main">
                            <div className="bias-row__heading">
                              <h3>{finding.label}</h3>
                              <Badge tone={status.tone}>
                                {choose(status.zh, status.en)}
                              </Badge>
                            </div>
                            <blockquote>
                              {finding.text_basis
                                ? `“${finding.text_basis}”`
                                : choose("未提供可引用片段", "No quotable passage provided")}
                            </blockquote>
                            <p>{finding.rationale}</p>
                            <div className="bias-row__uncertainty">
                              <CircleHelp size={13} aria-hidden="true" />
                              <span>
                                <strong>{choose("不确定性", "Uncertainty")}</strong>{" "}
                                {finding.uncertainty}
                              </span>
                            </div>
                          </div>
                        </article>
                      );
                    })}
                  </div>
                </>
              ) : (
                <EmptyState
                  icon={<ShieldAlert size={21} />}
                  title={choose("尚无偏见审计", "No bias audit available")}
                  description={choose("返回会议室查看流程是否仍在运行。", "Return to the chamber to check whether the run is still in progress.")}
                />
              )}
            </section>
          ) : null}

          {tab === "tension" ? (
            <section
              className="review-panel"
              id="review-panel-tension"
              aria-labelledby="review-tab-tension"
              role="tabpanel"
            >
              <div className="review-panel__toolbar">
                <div>
                  <p className="eyebrow">{choose("分歧与少数意见", "Disagreement & minority views")}</p>
                  <h2>{choose("真正的分歧不被多数票删除。", "Real disagreement is not deleted by a show of hands.")}</h2>
                </div>
              </div>
              {report ? (
                <>
                  <div className="tension-list">
                    {report.disagreements.map((item, index) => (
                      <article className="tension-card" key={`${item.title}-${index}`}>
                        <div className="tension-card__index">D{index + 1}</div>
                        <div className="tension-card__head">
                          <h3>{item.title}</h3>
                          <p>{item.why_it_matters}</p>
                        </div>
                        <div className="position-grid">
                          {item.positions.map((position, positionIndex) => (
                            <div className="position-card" key={`${position.label}-${positionIndex}`}>
                              <span>{position.label}</span>
                              <p>{position.claim}</p>
                              <div className="position-card__experts">
                                {position.expert_ids.map((expertId) => (
                                  <Badge tone="outline" key={expertId}>
                                    {expertName(expertId)}
                                  </Badge>
                                ))}
                              </div>
                              <small>
                                <strong>{choose("依据", "Basis")}:</strong> {position.basis}
                              </small>
                            </div>
                          ))}
                        </div>
                        <div className="tension-card__resolve">
                          <Lightbulb size={14} aria-hidden="true" />
                          <span>
                            <strong>{choose("什么能帮助解开分歧：", "What could help resolve it: ")}</strong>
                            {item.could_resolve_by}
                          </span>
                        </div>
                      </article>
                    ))}
                  </div>

                  {report.minority_opinions.length ? (
                    <div className="minority-section">
                      <div className="subsection-heading">
                        <p className="eyebrow">{choose("被保留的少数派", "Retained minority views")}</p>
                        <h2>{choose("为什么它们没有被平均掉", "Why they were not averaged away")}</h2>
                      </div>
                      <div className="minority-grid">
                        {report.minority_opinions.map((item) => (
                          <article key={item.title}>
                            <div className="minority-grid__tag">
                              <Users size={13} aria-hidden="true" />
                              {item.expert_ids.map(expertName).join(" · ")}
                            </div>
                            <h3>{item.title}</h3>
                            <p>{item.position}</p>
                            <small>
                              <strong>{choose("保留理由：", "Why retained: ")}</strong>
                              {item.why_retained}
                            </small>
                          </article>
                        ))}
                      </div>
                    </div>
                  ) : null}

                  <div className="revision-section">
                    <div className="subsection-heading">
                      <p className="eyebrow">{choose("主席的自适应判断", "Adaptive chair decisions")}</p>
                      <h2>{choose("继续，还是结束？", "Continue, or close the inquiry?")}</h2>
                    </div>
                    {session.adaptive_decisions.length ? (
                      <div className="adaptive-list">
                        {session.adaptive_decisions.map((decision) => (
                          <article key={decision.id}>
                            <div className="adaptive-list__round">
                              <span>R{decision.round}</span>
                            </div>
                            <div>
                              <div className="adaptive-list__head">
                                <h3>{decision.decision.replaceAll("_", " ")}</h3>
                                {decision.is_demo ? <DemoBadge label="DEMO" /> : null}
                              </div>
                              <p>{decision.rationale}</p>
                              {decision.requests.map((request, requestIndex) => (
                                <div className="adaptive-request" key={`${decision.id}-${requestIndex}`}>
                                  <Send size={12} aria-hidden="true" />
                                  <span>
                                    <strong>{request.reason}:</strong> “{request.prompt}”
                                  </span>
                                </div>
                              ))}
                              {decision.questions_for_user.length ? (
                                <div className="adaptive-questions">
                                  <strong>{choose("留给你的问题", "Questions for you")}</strong>
                                  <ul className="fine-list">
                                    {decision.questions_for_user.map((question) => (
                                      <li key={question}>{question}</li>
                                    ))}
                                  </ul>
                                </div>
                              ) : null}
                            </div>
                          </article>
                        ))}
                      </div>
                    ) : (
                      <p className="muted-copy">
                        {choose("主席判断现有分歧已充分展开，无需追加轮次。", "The chair judged the existing disagreement sufficiently developed; no extra round was required.")}
                      </p>
                    )}
                    {session.supplemental_rounds.map((round) => (
                      <div className="revision-round" key={round.id}>
                        <p className="eyebrow">
                          {choose(`补充评估 · 第 ${round.round} 轮 · ${round.trigger}`, `Supplemental review · round ${round.round} · ${round.trigger}`)}
                        </p>
                        <div className="revision-round__grid">
                          {round.responses.map((response) => (
                            <article key={`${round.id}-${response.expert_id}`}>
                              <h3>{response.expert_name}</h3>
                              <p>{response.summary}</p>
                              {response.revisions.length ? (
                                <ul className="fine-list">
                                  {response.revisions.map((revision) => (
                                    <li key={revision}>{revision}</li>
                                  ))}
                                </ul>
                              ) : null}
                              {response.evidence?.length ? (
                                <div className="revision-evidence">
                                  {response.evidence.map((evidence) => (
                                    <div key={evidence.id}>
                                      <Badge
                                        tone={
                                          evidence.type === "verified_fact"
                                            ? "moss"
                                            : evidence.type === "unverified_claim"
                                              ? "ochre"
                                              : evidence.type === "inference"
                                                ? "burgundy"
                                                : "neutral"
                                        }
                                      >
                                        {evidence.claim}
                                      </Badge>
                                      <EvidenceAnchorView anchor={evidence.anchor} />
                                    </div>
                                  ))}
                                </div>
                              ) : null}
                            </article>
                          ))}
                        </div>
                      </div>
                    ))}
                  </div>

                  {session.special_rounds.length ? (
                    <div className="special-rounds">
                      <div className="subsection-heading">
                        <p className="eyebrow">{choose("额外质询记录", "Special inquiries")}</p>
                        <h2>{choose("报告之后，讨论仍在继续", "The discussion continued after the report")}</h2>
                      </div>
                      {session.special_rounds.map((round) => (
                        <article className="special-round-card" key={round.id}>
                          <header>
                            <div>
                              <Badge tone="burgundy">
                                {round.action.replaceAll("_", " ")}
                              </Badge>
                              <h3>{round.title}</h3>
                              <p>“{round.prompt}”</p>
                            </div>
                          </header>
                          <div className="special-round-card__responses">
                            {round.responses.map((response, index) => (
                              <div key={`${round.id}-${response.expert_id}-${index}`}>
                                <span>
                                  {response.expert_name} · {response.role}
                                </span>
                                <strong>{response.summary}</strong>
                                <ul className="fine-list">
                                  {response.points.map((point) => (
                                    <li key={point}>{point}</li>
                                  ))}
                                </ul>
                              </div>
                            ))}
                          </div>
                        </article>
                      ))}
                    </div>
                  ) : null}
                </>
              ) : (
                <EmptyState
                  icon={<Scale size={21} />}
                  title={choose("尚无综合分歧记录", "No synthesis available")}
                  description={choose("主席尚未完成报告。", "The chair has not completed synthesis.")}
                />
              )}
            </section>
          ) : null}

          {tab === "models" ? (
            <section
              className="review-panel"
              id="review-panel-models"
              aria-labelledby="review-tab-models"
              role="tabpanel"
            >
              <div className="review-panel__toolbar">
                <div>
                  <p className="eyebrow">{choose("模型比较", "Model comparison")}</p>
                  <h2>{choose("相同问题，不预设计分器。", "Same question. No predetermined winner.")}</h2>
                </div>
                {session.is_demo ? (
                  <DemoBadge label={choose("模拟模型比较", "Simulated model comparison")} />
                ) : null}
              </div>
              <div className="model-fairness-note">
                <Scale size={16} aria-hidden="true" />
                <p>
                  {choose(
                    "真实多模型模式会向每个已配置模型发送同一道标准化问题与评价标准，避免角色分工干扰模型比较。覆盖范围、证据和遗漏是对原始回答的人工或质量审计标签，不是自动“正确率”。",
                    "Live multi-model mode sends every configured model the same standardised probe and criteria so role differences do not distort the comparison. Coverage, evidence and omission labels describe answers; they are not an automatic accuracy score.",
                  )}
                </p>
              </div>
              {!comparisonReveal ? (
                <div className="compare-unblind-gate">
                  <div className="compare-unblind-gate__seal" aria-hidden="true">
                    <LockKeyhole size={25} strokeWidth={1.4} />
                  </div>
                  <div className="compare-unblind-gate__copy">
                    <p className="eyebrow">
                      {choose("身份封存 / IDENTITY SEALED", "IDENTITY SEALED")}
                    </p>
                    <h3>
                      {choose(
                        "模型品牌只在主动解盲后出现。",
                        "Model brands appear only when you explicitly unblind.",
                      )}
                    </h3>
                    <p>
                      {choose(
                        "普通运行记录不包含私有身份映射。点击下方按钮会真实调用比较端点，返回 alias 对照、原始回答摘要、覆盖范围、证据说明与遗漏。解盲属于事后复盘，不会改写已完成的盲评。",
                        "The ordinary session record contains no private identity map. The button below calls the comparison endpoint and returns alias mappings, raw summaries, coverage, evidence notes and omissions. Unblinding is a debrief action and never rewrites blind review.",
                      )}
                    </p>
                    <div className="compare-unblind-gate__actions">
                      <Button
                        variant="primary"
                        loading={comparisonLoading}
                        disabled={comparisonLoading}
                        onClick={() => void unblindModelComparison()}
                      >
                        <LockKeyhole size={14} aria-hidden="true" />
                        {comparisonLoading
                          ? choose("正在解盲…", "Unblinding…")
                          : choose("显式解盲并比较模型", "Unblind & compare models")}
                      </Button>
                      <span>
                        {session.model_comparison.length}{" "}
                        {choose("份记录等待复盘", "record(s) ready for debrief")}
                      </span>
                    </div>
                    {comparisonError ? (
                      <div className="inline-error" role="alert">
                        <AlertTriangle size={15} aria-hidden="true" />
                        {comparisonError}
                      </div>
                    ) : null}
                  </div>
                </div>
              ) : (
                <>
                  <div className="compare-revealed-banner" role="status">
                    <Eye size={16} aria-hidden="true" />
                    <div>
                      <strong>
                        {choose("已显式解盲", "Explicitly unblinded")} ·{" "}
                        {formatDate(comparisonReveal.revealed_at, locale)}
                      </strong>
                      <p>
                        {choose(
                          "以下身份仅用于你的事后复核；匿名交叉评审记录保持原样。",
                          "These identities are shown for your debrief only; anonymous cross-review records remain unchanged.",
                        )}
                      </p>
                    </div>
                    <Badge tone="burgundy">
                      {revealedIdentities.length} alias
                    </Badge>
                  </div>
                  {revealedIdentities.length ? (
                    <dl className="identity-map">
                      {revealedIdentities.map((entry) => (
                        <div key={entry.alias}>
                          <dt>{entry.alias}</dt>
                          <dd>
                            <strong>
                              {entry.expert_name || entry.role || "—"}
                            </strong>
                            <span>
                              {entry.provider || "—"} · {entry.model || "—"}
                            </span>
                            {entry.fallback_from ? (
                              <small>
                                fallback from {formatFallback(entry.fallback_from)}
                              </small>
                            ) : null}
                          </dd>
                        </div>
                      ))}
                    </dl>
                  ) : null}
                  {revealedComparisons.length ? (
                    <div className="model-comparison-list">
                      {revealedComparisons.map((item, index) => {
                        const alias = item.alias ?? item.id;
                        const identity: Partial<RevealedIdentity> =
                          revealedIdentities.find(
                            (entry) =>
                              entry.alias === alias ||
                              entry.alias === item.id ||
                              (item.expert_id && entry.expert_id === item.expert_id),
                          ) ?? {};
                        const provider = item.provider || identity.provider || "—";
                        const model = item.model || identity.model || "—";
                        const fallback = formatFallback(
                          item.fallback_from ?? identity.fallback_from,
                        );
                        return (
                          <article className="model-card" key={item.id}>
                            <header className="model-card__head">
                              <span className="model-card__index">
                                {String.fromCharCode(65 + index)}
                              </span>
                              <div>
                                <h3>{item.label || identity.expert_name || alias}</h3>
                                <p>
                                  {provider} · {model}
                                  {identity.role ? ` · ${identity.role}` : ""}
                                </p>
                              </div>
                              <div className="model-card__meta">
                                <span>{formatDuration(item.response_time_ms)}</span>
                                {item.is_demo ? <DemoBadge label="DEMO" /> : null}
                              </div>
                            </header>
                            {fallback ? (
                              <p className="model-card__fallback">
                                <AlertCircle size={13} aria-hidden="true" />
                                {choose("Fallback from ", "Fallback from ")}
                                {fallback}
                              </p>
                            ) : null}
                            <div className="model-card__body">
                              <div className="model-card__raw">
                                <p className="eyebrow">
                                  {choose("原始回答摘要", "Raw response summary")}
                                </p>
                                <blockquote>{item.raw_summary}</blockquote>
                                <small>{item.role_basis}</small>
                              </div>
                              <div className="model-card__analysis">
                                <div>
                                  <h4>{choose("主要观点", "Main claims")}</h4>
                                  <ul className="fine-list">
                                    {item.main_claims.map((claim) => (
                                      <li key={claim}>{claim}</li>
                                    ))}
                                  </ul>
                                </div>
                                <div>
                                  <h4>{choose("覆盖范围", "Coverage")}</h4>
                                  <div className="model-tags">
                                    {item.coverage.map((tag) => (
                                      <Badge tone="moss" key={tag}>
                                        {tag}
                                      </Badge>
                                    ))}
                                  </div>
                                </div>
                                <div>
                                  <h4>{choose("证据说明", "Evidence note")}</h4>
                                  <p>{item.evidence_note}</p>
                                </div>
                                <div>
                                  <h4>{choose("已知遗漏", "Known omissions")}</h4>
                                  <ul className="fine-list fine-list--warning">
                                    {item.omissions.map((omission) => (
                                      <li key={omission}>{omission}</li>
                                    ))}
                                  </ul>
                                </div>
                              </div>
                            </div>
                            {session.mode === "manual" ? (
                              <div className="human-rating">
                                <div className="human-rating__intro">
                                  <Bot size={16} aria-hidden="true" />
                                  <div>
                                    <h4>{choose("人工评审记录", "Human appraisal")}</h4>
                                    <p>
                                      {choose(
                                        "下面是你作为评审者对结构质量的判断，不等同于外部事实核验。",
                                        "Record your judgement of structural quality here; it is not external fact-checking.",
                                      )}
                                    </p>
                                  </div>
                                </div>
                                <div className="human-rating__sliders">
                                  {(
                                    [
                                      ["coverage", "覆盖范围", "Coverage"],
                                      ["accuracy", "论证准确", "Reasoning"],
                                      ["evidence", "证据质量", "Evidence"],
                                      ["diversity", "视角多样", "Diversity"],
                                    ] as const
                                  ).map(([key, zh, en]) => (
                                    <label key={key}>
                                      <span>
                                        {choose(zh, en)}
                                        <output>
                                          {ratingDrafts[item.id]?.[key] ?? 3} / 5
                                        </output>
                                      </span>
                                      <input
                                        type="range"
                                        min="1"
                                        max="5"
                                        step="1"
                                        value={ratingDrafts[item.id]?.[key] ?? 3}
                                        onChange={(event) => {
                                          const value = Number(event.target.value);
                                          setRatingDrafts((current) => ({
                                            ...current,
                                            [item.id]: {
                                              ...(current[item.id] ?? {
                                                coverage: 3,
                                                accuracy: 3,
                                                evidence: 3,
                                                diversity: 3,
                                                notes: "",
                                              }),
                                              [key]: value,
                                            },
                                          }));
                                        }}
                                      />
                                    </label>
                                  ))}
                                </div>
                                <label className="human-rating__notes">
                                  <span>{choose("备注", "Notes")}</span>
                                  <textarea
                                    className="text-area"
                                    value={ratingDrafts[item.id]?.notes ?? ""}
                                    onChange={(event) => {
                                      setRatingDrafts((current) => ({
                                        ...current,
                                        [item.id]: {
                                          ...(current[item.id] ?? {
                                            coverage: 3,
                                            accuracy: 3,
                                            evidence: 3,
                                            diversity: 3,
                                            notes: "",
                                          }),
                                          notes: event.target.value,
                                        },
                                      }));
                                    }}
                                    placeholder={choose(
                                      "例如：哪一处论证最值得追问？",
                                      "For example: which claim most deserves scrutiny?",
                                    )}
                                  />
                                </label>
                                <Button
                                  variant="primary"
                                  loading={ratingSaving === item.id}
                                  disabled={
                                    ratingSaving !== null &&
                                    ratingSaving !== item.id
                                  }
                                  onClick={() => void saveManualRating(item)}
                                >
                                  {choose("保存人工评审", "Save human appraisal")}
                                </Button>
                              </div>
                            ) : null}
                          </article>
                        );
                      })}
                    </div>
                  ) : (
                    <EmptyState
                      icon={<SlidersHorizontal size={21} />}
                      title={choose(
                        "本次没有可比较的模型输出",
                        "No model outputs to compare",
                      )}
                      description={choose(
                        "单模型模式刻意让同一模型承担不同角色，因此不以模型品牌拆分结果。若需比较模型，请启动多模型或人工比较。",
                        "Single-model mode assigns many roles to one model, so outputs are not split by model brand. Start a multi-model or manual comparison to compare models.",
                      )}
                      action={
                        <Link to="/" className="btn btn--secondary btn--md">
                          <span>{choose("发起多模型评估", "Start a multi-model run")}</span>
                        </Link>
                      }
                    />
                  )}
                </>
              )}
            </section>
          ) : null}
        </div>

        {session.special_rounds.length && tab !== "tension" ? (
          <div className="review-special-preview">
            <Badge tone="burgundy">{session.special_rounds.length} {choose("项追加质询", "additional inquiries")}</Badge>
            <p>
              {choose(
                "本次记录已包含追加质询；切换到“分歧与复核”查看完整回答。",
                "This record includes additional inquiries. Open Tension & revision for the full answers.",
              )}
            </p>
            <button
              type="button"
              className="text-link"
              onClick={() => selectTab("tension")}
            >
              {choose("查看追加结果", "Read inquiries")}
              <ChevronRight size={13} aria-hidden="true" />
            </button>
          </div>
        ) : null}

        <div className="review-next">
          <div>
            <p className="eyebrow">{choose("下一步", "Next")}</p>
            <h2>{choose("带着边界意识，阅读综合报告。", "Read the synthesis with its boundaries intact.")}</h2>
          </div>
          <Link to={`/report/${session.id}`} className="btn btn--primary btn--lg">
            <span>{choose("前往综合报告", "Open final report")}</span>
            <ArrowRight size={16} aria-hidden="true" />
          </Link>
        </div>
      </div>

      <Modal
        open={activeAction !== null}
        onClose={() => {
          if (!actionRunning) setActiveAction(null);
        }}
        eyebrow={choose("继续追问", "KEEP PRESSING")}
        title={
          activeAction === "what_missing"
            ? choose("我们遗漏了什么？", "What are we missing?")
            : activeAction === "challenge_consensus"
              ? choose("挑战当前共识", "Challenge the consensus")
              : activeAction === "ask_expert"
                ? choose("邀请另一位专家", "Invite another expert")
                : activeAction === "remove_bias"
                  ? choose("以零背景重新评估", "Re-evaluate without your profile")
                  : activeAction === "follow_up"
                    ? choose("向专家追问", "Ask a follow-up")
                    : choose("带着新信息重开讨论", "Reopen with new information")
        }
        footer={
          <>
            <Button
              variant="ghost"
              disabled={actionRunning !== null}
              onClick={() => setActiveAction(null)}
            >
              {choose("取消", "Cancel")}
            </Button>
            <Button
              variant="primary"
              loading={actionRunning !== null}
              onClick={submitActionModal}
              trailingArrow
            >
              {choose("启动这一轮", "Run this round")}
            </Button>
          </>
        }
      >
        <div className="action-modal-copy">
          {activeAction === "what_missing" ? (
            <>
              <p>
                {choose(
                  "Explorer、Outsider 与领域专家会重新扫描整个问题，专门寻找被共识掩盖的路径。你可以留空，让系统自主选择重点。",
                  "The Explorer, Outsider and domain experts will rescan the task specifically for paths hidden by consensus. Leave the focus blank to let them choose.",
                )}
              </p>
              <label className="field">
                <span className="field-label">{choose("可选重点（留空即可）", "Optional focus (leave blank)")}</span>
                <textarea
                  className="text-area"
                  value={promptDraft}
                  onChange={(event) => setPromptDraft(event.target.value)}
                  placeholder={choose(
                    "例如：更关注长期风险与低资源方案",
                    "For example: focus on long-term risk and low-resource options",
                  )}
                  data-autofocus
                />
              </label>
            </>
          ) : null}
          {activeAction === "challenge_consensus" ? (
            <>
              <p>
                {choose(
                  "Critic 与新的反方视角会主动寻找反面案例、错误假设与替代解释；不会为了制造争议而虚构证据。",
                  "The Critic and an adversarial lens will hunt for counterexamples, faulty assumptions and alternate explanations—without inventing evidence to manufacture conflict.",
                )}
              </p>
              <label className="field">
                <span className="field-label">{choose("可选挑战焦点", "Optional challenge focus")}</span>
                <textarea
                  className="text-area"
                  value={promptDraft}
                  onChange={(event) => setPromptDraft(event.target.value)}
                  placeholder={choose(
                    "例如：挑战“个性化必然提升决策质量”这一判断",
                    "For example: challenge the claim that personalisation always improves decisions",
                  )}
                  data-autofocus
                />
              </label>
            </>
          ) : null}
          {activeAction === "ask_expert" ? (
            <>
              <p>
                {choose(
                  "新专家会获得独立上下文，只看到当前问题、评价标准与你的补充职责；完成后会留下新的评审关系。",
                  "The new expert receives an isolated context: the question, criteria and the remit you define. Its review will create new recorded relations.",
                )}
              </p>
              <div className="form-grid">
                <label className="field">
                  <span className="field-label">{choose("专家姓名 *", "Expert name *")}</span>
                  <input
                    className="text-input"
                    value={newExpert.name}
                    onChange={(event) =>
                      setNewExpert((current) => ({ ...current, name: event.target.value }))
                    }
                    placeholder={choose("例如：Dr. Mira Chen", "e.g. Dr. Mira Chen")}
                    data-autofocus
                  />
                </label>
                <label className="field">
                  <span className="field-label">{choose("专业角色 *", "Professional role *")}</span>
                  <input
                    className="text-input"
                    value={newExpert.role}
                    onChange={(event) =>
                      setNewExpert((current) => ({ ...current, role: event.target.value }))
                    }
                    placeholder={choose("例如：科技伦理研究者", "e.g. Technology ethics researcher")}
                  />
                </label>
              </div>
              <label className="field">
                <span className="field-label">{choose("专长（逗号分隔）", "Expertise (comma separated)")}</span>
                <input
                  className="text-input"
                  value={newExpert.expertise}
                  onChange={(event) =>
                    setNewExpert((current) => ({ ...current, expertise: event.target.value }))
                  }
                  placeholder={choose("算法治理，数字权利，科技伦理", "Algorithmic governance, digital rights, ethics")}
                />
              </label>
              <label className="field">
                <span className="field-label">{choose("评估目标（逗号分隔）", "Evaluation objectives (comma separated)")}</span>
                <input
                  className="text-input"
                  value={newExpert.objectives}
                  onChange={(event) =>
                    setNewExpert((current) => ({ ...current, objectives: event.target.value }))
                  }
                  placeholder={choose("识别权力不对称，提出可执行保障", "Identify power asymmetries, propose safeguards")}
                />
              </label>
            </>
          ) : null}
          {activeAction === "remove_bias" ? (
            <>
              <div className="remove-bias-warning">
                <ShieldAlert size={19} aria-hidden="true" />
                <div>
                  <strong>{choose("将创建一个新的独立记录", "A new, separate record will be created")}</strong>
                  <p>
                    {choose(
                      "当前评估历史不会被删除。新记录使用相同问题与最大补充轮数，但切换为 Zero Context，重新进行盲评与综合。",
                      "Your current record is retained. The new record uses the same question and round limit under Zero Context, with a fresh blind review and synthesis.",
                    )}
                  </p>
                </div>
              </div>
              <p className="muted-copy">
                {choose(
                  "若本次本来就是零背景模式，系统仍会创建独立复评，便于检验结果稳定性。",
                  "Even if this run already used Zero Context, a fresh replica helps test whether the conclusions are stable.",
                )}
              </p>
            </>
          ) : null}
          {activeAction === "follow_up" || activeAction === "reopen" ? (
            <>
              <p>
                {activeAction === "reopen"
                  ? choose(
                      "新信息会作为一次补充证据进入房间；主席会重新评估它与原结论的关系，而不是自动迎合你。",
                      "Your new information enters as supplemental evidence. The chair re-examines its relationship to the earlier conclusion rather than automatically agreeing.",
                    )
                  : choose(
                      "选择一个专家席位，或让整个委员会共同回应。追问会保存到同一份评估档案中。",
                      "Target one expert or let the whole council respond. The exchange is saved to this evaluation record.",
                    )}
              </p>
              {activeAction === "follow_up" ? (
                <label className="field">
                  <span className="field-label">{choose("追问对象", "Respondent")}</span>
                  <select
                    className="select-input"
                    value={targetExpertId}
                    onChange={(event) => setTargetExpertId(event.target.value)}
                    data-autofocus
                  >
                    <option value="">{choose("整个专家委员会", "The whole council")}</option>
                    {session.experts
                      .filter((expert) => expert.kind !== "manual")
                      .map((expert) => (
                        <option key={expert.id} value={expert.id}>
                          {expert.name} — {expert.role}
                        </option>
                      ))}
                  </select>
                </label>
              ) : null}
              <label className="field">
                <span className="field-label">
                  {activeAction === "reopen"
                    ? choose("新信息或新约束 *", "New information or constraint *")
                    : choose("你的追问 *", "Your follow-up *")}
                </span>
                <textarea
                  className="text-area"
                  value={promptDraft}
                  onChange={(event) => setPromptDraft(event.target.value)}
                  placeholder={
                    activeAction === "reopen"
                      ? choose(
                          "例如：我刚刚收到奖学金录取，学制变为一年；请重新评估。",
                          "For example: I have just accepted a funded one-year programme; reconsider under this constraint.",
                        )
                      : choose(
                          "例如：如果毕业后的经济缓冲只有三个月，你的建议会如何变化？",
                          "For example: how would your advice change with only three months of financial runway?",
                        )
                  }
                  data-autofocus={activeAction === "reopen" ? true : undefined}
                />
              </label>
            </>
          ) : null}
          {actionError ? (
            <div className="inline-error" role="alert">
              <AlertTriangle size={15} aria-hidden="true" />
              {actionError}
            </div>
          ) : null}
        </div>
      </Modal>
    </div>
  );
}

