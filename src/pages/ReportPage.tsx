import {
  AlertTriangle,
  ArrowRight,
  ArrowUpRight,
  BookOpenText,
  CheckCircle2,
  ChevronDown,
  CircleHelp,
  Download,
  Flag,
  GitCompareArrows,
  Lightbulb,
  LockKeyhole,
  Printer,
  Scale,
  ShieldAlert,
  Sparkles,
  Target,
} from "lucide-react";
import { useEffect, useMemo, useRef, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { SessionHeader } from "../components/SessionHeader";
import {
  EvidenceAnchorView,
  ExpertProvenance,
  RunControlSummary,
  RunProvenanceBanner,
  failedExperts,
  formatFallback,
} from "../components/RunProvenance";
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
import { formatDate, formatDuration } from "../lib/format";
import { verifyPersonalisation } from "../lib/personalisation";
import {
  evidenceLabels,
  localLabel,
  modeLabels,
  personalisationLabels,
} from "../lib/presentation";
import type {
  EvidenceType,
  ObjectiveCandidateSet,
  Report,
  Session,
} from "../types";

const priorityMeta = {
  now: { zh: "现在", en: "Now" },
  next: { zh: "下一步", en: "Next" },
  explore: { zh: "继续探索", en: "Explore" },
};

interface TocItem {
  id: string;
  labelZh: string;
  labelEn: string;
  number: string;
  visible: boolean;
}

function ReportTableOfContents({
  items,
  activeId,
}: {
  items: TocItem[];
  activeId: string;
}) {
  const { choose } = useApp();
  return (
    <nav className="report-toc" aria-label={choose("报告目录", "Report contents")}>
      <p className="eyebrow">{choose("本报告目录", "In this report")}</p>
      <ol>
        {items
          .filter((item) => item.visible)
          .map((item) => (
            <li key={item.id}>
              <a
                href={`#${item.id}`}
                className={cx(activeId === item.id && "is-active")}
              >
                <span>{item.number}</span>
                {choose(item.labelZh, item.labelEn)}
              </a>
            </li>
          ))}
      </ol>
      <div className="report-toc__note">
        <ShieldAlert size={14} aria-hidden="true" />
        <p>
          {choose(
            "综合报告不是投票结果，也不代表已核实全部外部事实。",
            "A synthesis, not a vote—and not proof that every external claim is verified.",
          )}
        </p>
      </div>
    </nav>
  );
}

function EvidenceLegend() {
  const { locale } = useApp();
  return (
    <div className="evidence-legend">
      {(
        [
          "verified_fact",
          "unverified_claim",
          "inference",
          "value_judgement",
        ] as EvidenceType[]
      ).map((type) => (
        <span key={type} className={`evidence-legend__item evidence-legend__item--${type}`}>
          <i />
          {localLabel(locale, evidenceLabels[type])}
        </span>
      ))}
    </div>
  );
}

function ReportSection({
  id,
  number,
  eyebrow,
  title,
  intro,
  children,
}: {
  id: string;
  number: string;
  eyebrow: string;
  title: string;
  intro?: string;
  children: React.ReactNode;
}) {
  return (
    <section className="report-section" id={id}>
      <header className="report-section__head">
        <span>{number}</span>
        <div>
          <p className="eyebrow">{eyebrow}</p>
          <h2>{title}</h2>
          {intro ? <p className="report-section__intro">{intro}</p> : null}
        </div>
      </header>
      <div className="report-section__body">{children}</div>
    </section>
  );
}

function PersonConfidenceNote({ session }: { session: Session }) {
  const { choose } = useApp();
  const mode = session.personalization_mode;
  const attached = session.use_saved_context === true && mode !== "zero_context";
  const copy =
    mode === "zero_context"
      ? choose(
          "零背景：专家只收到当前问题与统一评价标准。没有读取历史偏好、背景、约束或个人立场。",
          "Zero context: experts received only this question and the shared criteria. History, background, constraints and stance were withheld.",
        )
      : mode === "objective_first"
        ? attached
          ? choose(
              "先客观，后排序：本次运行显式附加了已保存背景，但盲评、质询与偏见审计阶段保持隔离；这些字段仅在最终排序层使用。是否保留全部选项以下方程序化核对为准。",
              "Objective first: saved context was explicitly attached to this run, but blind review, cross-examination and bias audit stayed isolated. Those fields entered only the final ranking layer; preservation is verified below.",
            )
          : choose(
              "先客观，后排序：本次运行没有附加任何已保存背景；专家只收到当前问题与评价标准。",
              "Objective first: this run attached no saved context. Experts received only the current question and shared criteria.",
            )
        : mode === "personalised"
          ? attached
            ? choose(
                "授权个性化：本次运行显式附加了已授权的偏好、背景、硬约束与优先级；Outsider 仍隔离个人背景。",
                "Personalised: explicitly authorised preferences, background, constraints and priorities were attached to this run; the Outsider remained isolated.",
              )
            : choose(
                "授权个性化：本次运行未打开附加开关，没有读取任何已保存个人资料。",
                "Personalised: the per-run attachment switch was off, so no saved personal context was read.",
              )
          : attached
            ? choose(
                "挑战我的观点：本次运行显式附加了你的立场与相关背景，用来寻找反例与替代解释，而不是把偏好当作应被满足的答案。",
                "Challenge me: your stance and relevant context were explicitly attached for this run to seek counterexamples and alternatives rather than satisfy a preference.",
              )
            : choose(
                "挑战我的观点：本次运行未附加个人立场或背景，专家只基于当前问题和评价标准寻找替代解释。",
                "Challenge me: no stance or saved context was attached; experts sought alternatives from the current question and criteria alone.",
              );
  return (
    <div className="confidence-note">
      <ShieldAlert size={15} aria-hidden="true" />
      <p>{copy}</p>
      <Link to="/preferences" className="text-link">
        {choose("查看背景规则", "Inspect controls")}
        <ArrowUpRight size={12} aria-hidden="true" />
      </Link>
    </div>
  );
}

function PersonalisationBeforeAfter({
  report,
  objectiveCandidateSet,
}: {
  report: NonNullable<Report["personalisation"]>;
  objectiveCandidateSet?: ObjectiveCandidateSet | null;
}) {
  const { choose } = useApp();
  const verification = verifyPersonalisation(report, objectiveCandidateSet);
  const optionMap = new Map(report.options.map((option) => [option.id, option]));
  const before = [...report.options].sort((a, b) => a.rank_before - b.rank_before);
  const after = [...report.options].sort((a, b) => a.rank_after - b.rank_after);
  const labelFor = (optionId: string) => optionMap.get(optionId)?.label ?? optionId;
  const issueMessages: string[] = [];
  if (!verification.hasIndependentSets) {
    issueMessages.push(
      choose(
        "后端未同时提供独立的 baseline_option_ids 与 after_option_ids，无法做集合外核对。",
        "The backend did not provide both independent baseline_option_ids and after_option_ids, so the set check cannot be trusted.",
      ),
    );
  }
  if (!verification.computedSetEqual) {
    issueMessages.push(
      choose(
        `集合不一致：Before ${verification.baselineCount} 项，After ${verification.afterCount} 项，共同项 ${verification.computedPreservedCount} 项。`,
        `Sets differ: Before has ${verification.baselineCount}, After has ${verification.afterCount}, intersection is ${verification.computedPreservedCount}.`,
      ),
    );
  }
  if (
    verification.duplicateBaseline.length ||
    verification.duplicateAfter.length ||
    verification.duplicateOptions.length
  ) {
    issueMessages.push(
      choose(
        `发现重复 ID：Before [${verification.duplicateBaseline.join(", ") || "无"}]，After [${verification.duplicateAfter.join(", ") || "无"}]，详情 [${verification.duplicateOptions.join(", ") || "无"}]。`,
        `Duplicate IDs found: Before [${verification.duplicateBaseline.join(", ") || "none"}], After [${verification.duplicateAfter.join(", ") || "none"}], detail [${verification.duplicateOptions.join(", ") || "none"}].`,
      ),
    );
  }
  if (
    verification.invalidBeforeRanks.length ||
    verification.invalidAfterRanks.length
  ) {
    issueMessages.push(
      choose(
        `排名序号不完整或不唯一：Before [${verification.invalidBeforeRanks.join(", ") || "无"}]，After [${verification.invalidAfterRanks.join(", ") || "无"}]。`,
        `Rank sequence is incomplete or non-unique: Before [${verification.invalidBeforeRanks.join(", ") || "none"}], After [${verification.invalidAfterRanks.join(", ") || "none"}].`,
      ),
    );
  }
  if (
    verification.optionsMissingFromDetail.length ||
    verification.detailMismatch
  ) {
    issueMessages.push(
      choose(
        `选项详情与 ID 集合不一致：缺少详情 [${verification.optionsMissingFromDetail.join(", ") || "无"}]。`,
        `Option details do not match the ID sets. Missing details: [${verification.optionsMissingFromDetail.join(", ") || "none"}].`,
      ),
    );
  }
  if (verification.backendSetEqual !== true) {
    issueMessages.push(
      choose(
        "后端没有明确声明 set_equal=true，不能把保留行为当作已验证。",
        "The backend did not explicitly declare set_equal=true, so preservation is not verified.",
      ),
    );
  }
  if (
    verification.backendPreservedCount !== verification.computedPreservedCount ||
    (report.total !== undefined && report.total !== verification.total)
  ) {
    issueMessages.push(
      choose(
        `后端核计数与前端计算不一致：后端 ${verification.backendPreservedCount ?? "缺失"}/${report.total ?? "缺失"}，前端 ${verification.computedPreservedCount}/${verification.total}。`,
        `Backend counts disagree with the frontend: backend ${verification.backendPreservedCount ?? "missing"}/${report.total ?? "missing"}, frontend ${verification.computedPreservedCount}/${verification.total}.`,
      ),
    );
  }
  if (verification.backendPreservedCount !== undefined && verification.backendPreservedCount !== verification.total) {
    issueMessages.push(
      choose(
        `后端声明的保留数 ${verification.backendPreservedCount} 不等于总数 ${verification.total}。`,
        `Backend preserved count ${verification.backendPreservedCount} does not equal total ${verification.total}.`,
      ),
    );
  }
  if (verification.hashMismatch) {
    issueMessages.push(
      choose(
        `集合哈希不一致：Before ${report.baseline_hash}，After ${report.after_hash}。`,
        `Set hashes differ: Before ${report.baseline_hash}, After ${report.after_hash}.`,
      ),
    );
  }
  if (verification.restoredMismatch.length) {
    issueMessages.push(
      choose(
        `restored_option_ids 含未知或未保留项：${verification.restoredMismatch.join(", ")}。`,
        `restored_option_ids contains unknown or non-preserved IDs: ${verification.restoredMismatch.join(", ")}.`,
      ),
    );
  }
  if (verification.objectiveSetMissing.length) {
    issueMessages.push(
      choose(
        `报告基线与 objective_candidate_set 不一致，差异 ID：${verification.objectiveSetMissing.join(", ")}。`,
        `The report baseline disagrees with objective_candidate_set. Differing IDs: ${verification.objectiveSetMissing.join(", ")}.`,
      ),
    );
  }
  if (verification.objectiveHashMismatch) {
    issueMessages.push(
      choose(
        `报告基线哈希与冻结候选集哈希不一致：${objectiveCandidateSet?.baseline_hash} ≠ ${report.baseline_hash}。`,
        `The report baseline hash disagrees with the frozen candidate set hash: ${objectiveCandidateSet?.baseline_hash} ≠ ${report.baseline_hash}.`,
      ),
    );
  }

  return (
    <div className="before-after">
      <div className="before-after__disclosure">
        <Scale size={16} aria-hidden="true" />
        <p>{report.disclosure}</p>
      </div>
      <div
        className={cx(
          "personalisation-verification",
          verification.verified ? "is-verified" : "is-warning",
        )}
        role={verification.verified ? "status" : "alert"}
      >
        {verification.verified ? (
          <CheckCircle2 size={18} aria-hidden="true" />
        ) : (
          <AlertTriangle size={18} aria-hidden="true" />
        )}
        <div>
          <strong>
            {verification.verified
              ? choose(
                  `Verified ${verification.computedPreservedCount}/${verification.total}`,
                  `Verified ${verification.computedPreservedCount}/${verification.total}`,
                )
              : choose(
                  `未通过保留校验 · 仅计算得 ${verification.computedPreservedCount}/${verification.total}`,
                  `Not verified · computed ${verification.computedPreservedCount}/${verification.total}`,
                )}
          </strong>
          <p>
            {verification.verified
              ? choose(
                  "前端逐项核对通过：集合相等、ID 无重复、排名连续完整、详情一致，且与后端声明一致。",
                  "Frontend checks passed: equal sets, no duplicate IDs, complete rank sequence, matching details and consistent backend claims.",
                )
              : choose(
                  "系统不能确认所有初始选项都被保留。请以以下缺失、额外项与校验问题为准。",
                  "The system cannot confirm that every initial option survived. Treat the missing, extra and validation issues below as authoritative.",
                )}
          </p>
          <dl className="personalisation-verification__stats">
            <div>
              <dt>{choose("Before 数量", "Before count")}</dt>
              <dd>{verification.baselineCount}</dd>
            </div>
            <div>
              <dt>{choose("After 数量", "After count")}</dt>
              <dd>{verification.afterCount}</dd>
            </div>
            <div>
              <dt>{choose("共同项", "Intersection")}</dt>
              <dd>{verification.computedPreservedCount}</dd>
            </div>
            <div>
              <dt>{choose("后端声明", "Backend claim")}</dt>
              <dd>
                {verification.backendPreservedCount ?? "—"} /{" "}
                {report.total ?? "—"}
              </dd>
            </div>
          </dl>
          {verification.missing.length || verification.extra.length ? (
            <div className="personalisation-verification__diff">
              {verification.missing.length ? (
                <p>
                  <strong>{choose("缺失项：", "Missing: ")}</strong>
                  {verification.missing.map(labelFor).join(" · ")}
                </p>
              ) : null}
              {verification.extra.length ? (
                <p>
                  <strong>{choose("额外项：", "Extra: ")}</strong>
                  {verification.extra.map(labelFor).join(" · ")}
                </p>
              ) : null}
            </div>
          ) : null}
          {issueMessages.length ? (
            <ul className="personalisation-verification__issues">
              {issueMessages.map((message) => (
                <li key={message}>{message}</li>
              ))}
            </ul>
          ) : null}
          {report.restored_option_ids?.length ? (
            <p className="personalisation-verification__hash">
              <strong>{choose("恢复项：", "Restored IDs: ")}</strong>
              {report.restored_option_ids.map(labelFor).join(" · ")}
            </p>
          ) : null}
          {verification.removedUnknownIds.length || verification.removedDuplicateIds.length ? (
            <p className="personalisation-verification__hash">
              {verification.removedUnknownIds.length ? (
                <>
                  <strong>{choose("已过滤的未知候选 ID：", "Filtered unknown IDs: ")}</strong>
                  <code>{verification.removedUnknownIds.join(", ")}</code>
                </>
              ) : null}
              {verification.removedDuplicateIds.length ? (
                <>
                  {" "}
                  <strong>{choose("已去重 ID：", "Deduplicated IDs: ")}</strong>
                  <code>{verification.removedDuplicateIds.join(", ")}</code>
                </>
              ) : null}
            </p>
          ) : null}
          {report.baseline_hash || report.after_hash ? (
            <p className="personalisation-verification__hash">
              <strong>{choose("集合哈希：", "Set hashes: ")}</strong>
              <code>{report.baseline_hash ?? "—"}</code> →{" "}
              <code>{report.after_hash ?? "—"}</code>
            </p>
          ) : null}
        </div>
      </div>
      <div className="before-after__head">
        <div>
          <p className="eyebrow">{choose("Before personalisation", "Before personalisation")}</p>
          <h3>{report.before_label}</h3>
        </div>
        <div>
          <p className="eyebrow">{choose("After personalisation", "After personalisation")}</p>
          <h3>{report.after_label}</h3>
        </div>
      </div>
      <div className="before-after__columns">
        <ol className="rank-column">
          {before.map((option) => (
            <li
              key={option.id}
              className={cx(
                verification.missing.includes(option.id) && "is-missing-after",
                verification.invalidBeforeRanks.includes(option.id) && "is-rank-invalid",
                (verification.duplicateBaseline.includes(option.id) ||
                  verification.duplicateOptions.includes(option.id)) &&
                  "is-duplicate",
              )}
            >
              <span className="rank-column__number">
                {String(option.rank_before).padStart(2, "0")}
              </span>
              <div>
                <strong>
                  {option.label}
                  {verification.missing.includes(option.id) ? (
                    <Badge tone="danger">{choose("After 中缺失", "Missing after")}</Badge>
                  ) : null}
                </strong>
                <p>{option.summary}</p>
                {option.rank_before !== option.rank_after ? (
                  <em>
                    {option.rank_after < option.rank_before
                      ? choose(
                          `个性化后上升至第 ${option.rank_after}`,
                          `Rises to #${option.rank_after} after personalisation`,
                        )
                      : choose(
                          `个性化后调整为第 ${option.rank_after}`,
                          `Moves to #${option.rank_after} after personalisation`,
                        )}
                  </em>
                ) : (
                  <em className="rank-column__same">
                    {choose("顺序保持不变", "Rank unchanged")}
                  </em>
                )}
              </div>
            </li>
          ))}
        </ol>
        <ol className="rank-column rank-column--after">
          {after.map((option) => (
            <li
              key={option.id}
              className={cx(
                verification.extra.includes(option.id) && "is-extra",
                verification.invalidAfterRanks.includes(option.id) && "is-rank-invalid",
                (verification.duplicateAfter.includes(option.id) ||
                  verification.duplicateOptions.includes(option.id)) &&
                  "is-duplicate",
              )}
            >
              <span className="rank-column__number">
                {String(option.rank_after).padStart(2, "0")}
              </span>
              <div>
                <strong>
                  {option.label}
                  {verification.extra.includes(option.id) ? (
                    <Badge tone="danger">{choose("新增 / 额外", "New / extra")}</Badge>
                  ) : null}
                </strong>
                <p>{option.summary}</p>
                <div className="rank-column__fit">
                  {option.preference_fit.map((fit) => (
                    <Badge tone="moss" key={fit}>
                      {fit}
                    </Badge>
                  ))}
                </div>
                <small>
                  <strong>{choose("权衡", "Trade-off")}:</strong>{" "}
                  {option.tradeoffs.join(" · ")}
                </small>
              </div>
            </li>
          ))}
        </ol>
      </div>
      {report.changes.length ? (
        <div className="rank-changes">
          <p className="eyebrow">{choose("次序为何改变", "Why the order changed")}</p>
          {report.changes.map((change) => {
            const option = report.options.find((item) => item.id === change.option_id);
            return (
              <div className="rank-change" key={change.option_id}>
                <span>
                  {option?.label ?? change.option_id}: #{change.from_rank}{" "}
                  <ArrowRight size={11} aria-hidden="true" /> #{change.to_rank}
                </span>
                <p>{change.reason}</p>
              </div>
            );
          })}
        </div>
      ) : null}
      <div
        className={cx(
          "preserved-options",
          !verification.verified && "preserved-options--unverified",
        )}
      >
        {verification.verified ? (
          <CheckCircle2 size={15} aria-hidden="true" />
        ) : (
          <AlertTriangle size={15} aria-hidden="true" />
        )}
        <div>
          <strong>
            {verification.verified
              ? choose(
                  `已核对保留 ${verification.computedPreservedCount}/${verification.total} 个选项`,
                  `${verification.computedPreservedCount}/${verification.total} options verified as preserved`,
                )
              : choose(
                  "保留声明尚未通过前端核对，不可当作保证",
                  "Preservation claim has not passed frontend verification; do not treat it as a guarantee",
                )}
          </strong>
          <p>
            {choose("后端声明保留：", "Backend-declared preserved: ")}
            {report.preserved.length ? report.preserved.join(" · ") : "—"}
          </p>
        </div>
      </div>
    </div>
  );
}

export function ReportPage() {
  const { id } = useParams<{ id: string }>();
  const { choose, locale, toast } = useApp();
  const [session, setSession] = useState<Session | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<{ message: string; notFound: boolean } | null>(null);
  const [activeId, setActiveId] = useState("summary");
  const [refreshKey, setRefreshKey] = useState(0);
  const [exporting, setExporting] = useState(false);
  const contentRef = useRef<HTMLDivElement>(null);
  const exportLockRef = useRef(false);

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
          timer = window.setTimeout(load, 650);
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
    const sectionNodes = contentRef.current?.querySelectorAll<HTMLElement>(".report-section");
    if (!sectionNodes?.length) return;
    const observer = new IntersectionObserver(
      (entries) => {
        const visible = entries
          .filter((entry) => entry.isIntersecting)
          .sort((a, b) => a.boundingClientRect.top - b.boundingClientRect.top);
        if (visible[0]) setActiveId(visible[0].target.id);
      },
      { rootMargin: "-15% 0px -68% 0px", threshold: [0, 0.1] },
    );
    sectionNodes.forEach((node) => observer.observe(node));
    return () => observer.disconnect();
  }, [session?.report?.id]);

  const tocItems = useMemo<TocItem[]>(() => {
    const raw: Array<Omit<TocItem, "number" | "visible">> = [
      { id: "summary", labelZh: "执行摘要", labelEn: "Executive summary" },
      { id: "task", labelZh: "原始任务与标准", labelEn: "Task & criteria" },
      { id: "panel", labelZh: "专家席与独立判断", labelEn: "Panel & findings" },
      { id: "agreement", labelZh: "共识与分歧", labelEn: "Agreement & tension" },
      { id: "alternatives", labelZh: "少数意见与替代", labelEn: "Minority & alternatives" },
      { id: "bias", labelZh: "偏见分析", labelEn: "Bias analysis" },
      { id: "evidence", labelZh: "证据与局限", labelEn: "Evidence & limits" },
      { id: "models", labelZh: "模型比较复盘", labelEn: "Model comparison debrief" },
    ];
    if (session?.report?.personalisation) {
      raw.push({
        id: "personalisation",
        labelZh: "个性化前后对照",
        labelEn: "Before / after",
      });
    }
    raw.push(
      { id: "actions", labelZh: "建议行动", labelEn: "Recommended actions" },
      { id: "revision", labelZh: "结论何时改变", labelEn: "What could change it" },
      { id: "record", labelZh: "决策记录", labelEn: "Decision record" },
    );
    return raw.map((item, index) => ({
      ...item,
      number: String(index + 1).padStart(2, "0"),
      visible: true,
    }));
  }, [session?.report?.personalisation]);

  const sectionNumber = (sectionId: string) =>
    tocItems.find((item) => item.id === sectionId)?.number ?? "01";

  async function downloadMarkdown() {
    if (!session || exportLockRef.current) return;
    exportLockRef.current = true;
    setExporting(true);
    try {
      const markdown = await api.exportReport(session.id);
      const blob = new Blob([markdown], { type: "text/markdown;charset=utf-8" });
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = `the-council-${session.id.slice(0, 8)}.md`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
      toast(choose("Markdown 报告已导出。", "Markdown report exported."), "success");
    } catch (caught) {
      toast(errorMessage(caught), "error");
    } finally {
      exportLockRef.current = false;
      setExporting(false);
    }
  }

  if (loading && !session) {
    return <PageLoader label={choose("正在展开综合报告…", "Unfolding the synthesis…")} />;
  }
  if (error || !session) {
    return (
      <ErrorState
        title={
          error?.notFound
            ? choose("没有找到这份报告", "This report could not be found")
            : choose("暂时无法读取报告", "The report is unavailable")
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
      <div className="report-wait-page">
        <SessionHeader
          session={session}
          active="report"
          onSessionUpdate={setSession}
        />
        <div className="editorial-container">
          <RunProvenanceBanner session={session} />
        </div>
        <PageLoader
          label={choose(
            "主席仍在综合各方意见。完成后报告会自动出现…",
            "The chair is still synthesising. This report will appear when synthesis completes…",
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
  if (session.status === "failed" || !session.report) {
    return (
      <div className="report-failed-page">
        <SessionHeader
          session={session}
          active="report"
          onSessionUpdate={setSession}
        />
        <div className="editorial-container">
          <RunProvenanceBanner session={session} />
          <RunControlSummary session={session} />
        </div>
        <ErrorState
          title={choose("综合报告尚未生成", "Synthesis is unavailable")}
          message={
            session.error ||
            choose(
              "评估没有完整结束。系统保留已有分析，但不会补写主席结论。",
              "The run did not finish. Existing findings are retained; the chair's conclusion has not been invented.",
            )
          }
          action={
            <Link to={`/chamber/${session.id}`} className="btn btn--primary btn--md">
              <span>{choose("查看会议室记录", "Inspect chamber record")}</span>
            </Link>
          }
        />
      </div>
    );
  }

  const report = session.report;
  const expertName = (expertId: string) =>
    session.experts.find((expert) => expert.id === expertId)?.name ?? expertId;
  const failedExpertIds = new Set(failedExperts(session).map((expert) => expert.id));
  const identityEntries = Object.entries(report.identity_reveal?.mapping ?? {});
  const evidenceAnchors = session.experts.flatMap((expert) =>
    (expert.findings?.evidence ?? [])
      .filter((item) => Boolean(item.anchor))
      .map((item) => ({
        expertName: expert.name,
        evidence: item,
      })),
  );

  return (
    <div className="report-page">
      <div className="print-screen-header">
        <SessionHeader
          session={session}
          active="report"
          onSessionUpdate={setSession}
        />
      </div>
      <div className="editorial-container report-shell">
        <RunProvenanceBanner session={session} className="report-provenance" />
        <RunControlSummary session={session} />
        <header className="report-cover">
          <div className="report-cover__meta">
            <span>THE COUNCIL · SYNTHESIS</span>
            <span>{report.id.slice(0, 12).toUpperCase()}</span>
            {report.is_demo ? (
              <DemoBadge label={choose("DEMO · 模拟综合", "DEMO · SIMULATED SYNTHESIS")} />
            ) : null}
          </div>
          <div className="report-cover__main">
            <div>
              <p className="eyebrow">
                {choose("综合评估报告 / FINAL REPORT", "FINAL REPORT")} · {formatDate(report.generated_at, locale, false)}
              </p>
              <h1>
                {choose("一个更清醒的答案，", "A considered answer,")}
                <br />
                <em>{choose("连同它的边界。", "with its tensions intact.")}</em>
              </h1>
            </div>
            <div className="report-cover__stamp">
              <div className="report-cover__seal">
                <Sparkles size={22} strokeWidth={1.35} aria-hidden="true" />
                <span>CH</span>
              </div>
              <p>
                {choose("由主席综合", "Synthesised by")}
                <strong>
                  {session.experts.find((expert) => expert.archetype === "chair")?.name ??
                    choose("会议主席", "The Chair")}
                </strong>
              </p>
            </div>
          </div>
          <div className="report-cover__task">
            <span>{choose("核心问题", "THE QUESTION")}</span>
            <p>“{session.question}”</p>
          </div>
          <div className="report-cover__details">
            <div>
              <span>{choose("运行模式", "Method")}</span>
              <strong>{choose(modeLabels[session.mode].zh, modeLabels[session.mode].en)}</strong>
            </div>
            <div>
              <span>{choose("背景规则", "Context")}</span>
              <strong>
                {choose(
                  personalisationLabels[session.personalization_mode].zh,
                  personalisationLabels[session.personalization_mode].en,
                )}
              </strong>
            </div>
            <div>
              <span>{choose("本次已存背景", "Saved context")}</span>
              <strong>
                {session.use_saved_context &&
                session.personalization_mode !== "zero_context"
                  ? choose("已显式附加", "Explicitly attached")
                  : choose("未附加", "Not attached")}
              </strong>
            </div>
            <div>
              <span>{choose("专家席", "Panel")}</span>
              <strong>{session.experts.length} {choose("席", "seats")}</strong>
            </div>
            <div>
              <span>{choose("补充轮次", "Rounds")}</span>
              <strong>{session.rounds_completed} / {session.max_rounds}</strong>
            </div>
            <div className="report-cover__actions">
              <Button loading={exporting} onClick={() => void downloadMarkdown()}>
                <Download size={14} aria-hidden="true" />
                {choose("Markdown", "Markdown")}
              </Button>
              <Button variant="primary" onClick={() => window.print()}>
                <Printer size={14} aria-hidden="true" />
                {choose("打印 / PDF", "Print / PDF")}
              </Button>
            </div>
          </div>
        </header>

        <PersonConfidenceNote session={session} />

        <div className="report-layout">
          <ReportTableOfContents items={tocItems} activeId={activeId} />
          <article className="report-document" ref={contentRef}>
            <ReportSection
              id="summary"
              number={sectionNumber("summary")}
              eyebrow={choose("执行摘要", "Executive summary")}
              title={choose("先看结论，再看结论成立的条件。", "Read the judgement—then the conditions holding it up.")}
            >
              <div className="executive-summary">
                {report.executive_summary.map((paragraph, index) => (
                  <p key={index} className={index === 0 ? "executive-summary__lead" : undefined}>
                    {paragraph}
                  </p>
                ))}
              </div>
              <div className="report-callout">
                <Lightbulb size={18} aria-hidden="true" />
                <p>
                  {choose(
                    "下方保留了完整的意见分歧与少数派立场。请把它们视为判断条件，而不是可以忽略的噪音。",
                    "Disagreement and minority positions are preserved below. Treat them as conditions on this judgement, not noise to ignore.",
                  )}
                </p>
              </div>
            </ReportSection>

            <ReportSection
              id="task"
              number={sectionNumber("task")}
              eyebrow={choose("原始任务与评价标准", "Original task & evaluation criteria")}
              title={choose("评估所依据的框架", "The frame used for evaluation")}
            >
              <div className="task-quote">
                <span>{choose("原始输入", "Original input")}</span>
                <blockquote>{report.original_task}</blockquote>
              </div>
              <div className="criteria-grid">
                {report.evaluation_criteria.map((criterion, index) => (
                  <div key={`${criterion}-${index}`}>
                    <span>{String(index + 1).padStart(2, "0")}</span>
                    <p>{criterion}</p>
                  </div>
                ))}
              </div>
              {session.interpretation ? (
                <div className="report-assumption-grid">
                  <div>
                    <h3>{choose("识别到的隐藏假设", "Hidden assumptions")}</h3>
                    <ul className="fine-list fine-list--warning">
                      {session.interpretation.hidden_assumptions.map((item) => (
                        <li key={item}>{item}</li>
                      ))}
                    </ul>
                  </div>
                  <div>
                    <h3>{choose("仍缺失的信息", "Missing information")}</h3>
                    <ul className="fine-list fine-list--muted">
                      {session.interpretation.missing_information.map((item) => (
                        <li key={item}>{item}</li>
                      ))}
                    </ul>
                  </div>
                </div>
              ) : null}
            </ReportSection>

            <ReportSection
              id="panel"
              number={sectionNumber("panel")}
              eyebrow={choose("专家席与独立判断", "Expert panel & independent findings")}
              title={choose("每一席为何在场，以及它看到了什么", "Why each seat existed—and what it saw")}
              intro={report.panel_rationale}
            >
              <div className="independent-findings">
                {session.experts.map((expert, index) => {
                  const failed = failedExpertIds.has(expert.id);
                  return (
                    <details
                      className={cx(
                        "independent-finding",
                        failed && "independent-finding--failed",
                      )}
                      key={expert.id}
                      open={index < 2 || failed}
                    >
                    <summary>
                      <span className="independent-finding__index">
                        {String(index + 1).padStart(2, "0")}
                      </span>
                      <span className="independent-finding__avatar">
                        {expert.initials}
                      </span>
                      <span className="independent-finding__title">
                        <strong>{expert.name}</strong>
                        <small>{expert.role}</small>
                      </span>
                      <span className="independent-finding__meta">
                        {failed ? (
                          <Badge tone="danger">
                            {choose("调用失败", "Call failed")}
                          </Badge>
                        ) : null}
                        {expert.assigned_provider} · {expert.assigned_model}
                        {formatFallback(expert.fallback_from)
                          ? ` · fallback ${formatFallback(expert.fallback_from)}`
                          : ""}
                        {expert.is_demo ? " · DEMO" : ""}
                      </span>
                      <ChevronDown size={16} aria-hidden="true" />
                    </summary>
                    <div className="independent-finding__body">
                      <ExpertProvenance expert={expert} />
                      {failed ? (
                        <div className="inline-error">
                          <ShieldAlert size={15} aria-hidden="true" />
                          {expert.error ||
                            expert.model_calls?.find((call) => call.error)?.error ||
                            choose(
                              "该专家调用失败，未返回可用分析；系统没有补写或伪造其回答。",
                              "This expert call failed and returned no usable analysis; no answer was fabricated.",
                            )}
                        </div>
                      ) : null}
                      {expert.findings ? (
                        <>
                          <p className="independent-finding__summary">
                            {expert.findings.summary}
                          </p>
                          <div className="finding-grid">
                            <div>
                              <h4>{choose("关键论点", "Key points")}</h4>
                              <ul className="fine-list">
                                {expert.findings.key_points.map((point) => (
                                  <li key={point}>{point}</li>
                                ))}
                              </ul>
                            </div>
                            <div>
                              <h4>{choose("不确定性", "Uncertainties")}</h4>
                              <ul className="fine-list fine-list--warning">
                                {expert.findings.uncertainties.map((point) => (
                                  <li key={point}>{point}</li>
                                ))}
                              </ul>
                            </div>
                          </div>
                          <div className="finding-evidence">
                            <h4>{choose("证据分类", "Classified evidence")}</h4>
                            {expert.findings.evidence.map((item) => (
                              <div
                                className={`finding-evidence__row finding-evidence__row--${item.type}`}
                                key={item.id}
                              >
                                <Badge
                                  tone={
                                    item.type === "verified_fact"
                                      ? "moss"
                                      : item.type === "unverified_claim"
                                        ? "ochre"
                                        : item.type === "inference"
                                          ? "burgundy"
                                          : "neutral"
                                  }
                                >
                                  {localLabel(locale, evidenceLabels[item.type])}
                                </Badge>
                                <div>
                                  <strong>{item.claim}</strong>
                                  <p>{item.basis}</p>
                                  {item.source_label ? <small>{item.source_label}</small> : null}
                                  <EvidenceAnchorView anchor={item.anchor} />
                                </div>
                              </div>
                            ))}
                          </div>
                          <details className="finding-raw">
                            <summary>
                              <BookOpenText size={13} aria-hidden="true" />
                              {choose("展开完整公开回答与依据", "Expand full public response")}
                            </summary>
                            <pre>{JSON.stringify(expert.findings, null, 2)}</pre>
                          </details>
                        </>
                      ) : !failed ? (
                        <p className="muted-copy">
                          {choose("该专家没有返回可用分析。", "No usable analysis was returned for this expert.")}
                        </p>
                      ) : null}
                    </div>
                    </details>
                  );
                })}
              </div>
            </ReportSection>

            <ReportSection
              id="agreement"
              number={sectionNumber("agreement")}
              eyebrow={choose("共识与分歧", "Agreement & tension")}
              title={choose("哪里已经清楚，哪里仍然拉扯", "Where the room converged—and where it pulled apart")}
            >
              <div className="agreement-block">
                <div className="subsection-heading">
                  <p className="eyebrow">{choose("有依据的共识", "Grounded agreement")}</p>
                  <h3>{choose("共同成立的判断", "Claims that survived review")}</h3>
                </div>
                <div className="agreement-grid">
                  {report.agreement.map((item, index) => (
                    <article key={`${item.title}-${index}`}>
                      <CheckCircle2 size={16} aria-hidden="true" />
                      <div>
                        <h4>{item.title}</h4>
                        <p>{item.description}</p>
                        <span>{item.expert_ids.map(expertName).join(" · ")}</span>
                      </div>
                    </article>
                  ))}
                </div>
              </div>
              <div className="report-disagreements">
                <div className="subsection-heading">
                  <p className="eyebrow">{choose("未解决的分歧", "Unresolved disagreements")}</p>
                  <h3>{choose("不能被综合掉的核心张力", "Core tensions synthesis cannot erase")}</h3>
                </div>
                {report.disagreements.map((item, index) => (
                  <article className="report-disagreement" key={`${item.title}-${index}`}>
                    <div className="report-disagreement__title">
                      <span>0{index + 1}</span>
                      <div>
                        <h4>{item.title}</h4>
                        <p>{item.why_it_matters}</p>
                      </div>
                    </div>
                    <div className="report-disagreement__positions">
                      {item.positions.map((position, positionIndex) => (
                        <div key={`${position.label}-${positionIndex}`}>
                          <span>{position.label}</span>
                          <p>{position.claim}</p>
                          <small>{position.basis}</small>
                          <em>{position.expert_ids.map(expertName).join(" · ")}</em>
                        </div>
                      ))}
                    </div>
                    <div className="report-disagreement__resolve">
                      <Target size={14} aria-hidden="true" />
                      {item.could_resolve_by}
                    </div>
                  </article>
                ))}
              </div>
            </ReportSection>

            <ReportSection
              id="alternatives"
              number={sectionNumber("alternatives")}
              eyebrow={choose("少数意见与替代方案", "Minority opinions & overlooked alternatives")}
              title={choose("被保留的异议，尚未被采纳的路径", "Dissent worth keeping; paths still open")}
            >
              <div className="minority-report-grid">
                {report.minority_opinions.map((item) => (
                  <article key={item.title}>
                    <span className="minority-report-grid__label">
                      <Flag size={12} aria-hidden="true" />
                      {choose("少数意见", "Minority position")}
                    </span>
                    <h3>{item.title}</h3>
                    <p>{item.position}</p>
                    <div>
                      <strong>{item.expert_ids.map(expertName).join(" · ")}</strong>
                      <small>
                        <em>{choose("为何保留：", "Why retained: ")}</em>
                        {item.why_retained}
                      </small>
                    </div>
                  </article>
                ))}
              </div>
              <div className="alternatives-grid">
                {report.overlooked_alternatives.map((item) => (
                  <article key={item.title}>
                    <span>
                      <ArrowUpRight size={15} aria-hidden="true" />
                    </span>
                    <div>
                      <h3>{item.title}</h3>
                      <p>{item.description}</p>
                      <small>{item.proposed_by.map(expertName).join(" · ")}</small>
                    </div>
                  </article>
                ))}
              </div>
            </ReportSection>

            <ReportSection
              id="bias"
              number={sectionNumber("bias")}
              eyebrow={choose("偏见分析", "Bias analysis")}
              title={choose("评估过程本身也需要被评估", "The evaluation process is also an object of critique")}
            >
              <div className="report-bias-summary">
                {report.bias_analysis.map((item, index) => (
                  <p key={index}>{item}</p>
                ))}
              </div>
              {session.bias_audit ? (
                <>
                  <div className="report-bias-grid">
                    {session.bias_audit.findings.map((finding) => (
                      <article key={finding.bias}>
                        <div>
                          <strong>{finding.label}</strong>
                          <Badge
                            tone={
                              finding.assessment === "likely"
                                ? "danger"
                                : finding.assessment === "possible"
                                  ? "ochre"
                                  : finding.assessment === "not_observed"
                                    ? "moss"
                                    : "neutral"
                            }
                          >
                            {finding.assessment.replaceAll("_", " ")}
                          </Badge>
                        </div>
                        <p>“{finding.text_basis}”</p>
                        <small>{finding.rationale}</small>
                        <em>
                          <CircleHelp size={11} aria-hidden="true" />
                          {finding.uncertainty}
                        </em>
                      </article>
                    ))}
                  </div>
                  <p className="report-method-note">
                    {session.bias_audit.method_note}
                  </p>
                </>
              ) : null}
            </ReportSection>

            <ReportSection
              id="evidence"
              number={sectionNumber("evidence")}
              eyebrow={choose("证据与局限", "Evidence & limitations")}
              title={choose("每一种说法，都标明它站得住的程度", "Every claim carries its epistemic weight")}
            >
              <EvidenceLegend />
              <div className="evidence-ledger">
                {(
                  [
                    {
                      key: "verified_facts",
                      type: "verified_fact",
                      zh: "已核实事实",
                      en: "Verified facts",
                    },
                    {
                      key: "unverified_claims",
                      type: "unverified_claim",
                      zh: "未核实说法",
                      en: "Unverified claims",
                    },
                    {
                      key: "inferences",
                      type: "inference",
                      zh: "推论",
                      en: "Inferences",
                    },
                    {
                      key: "value_judgements",
                      type: "value_judgement",
                      zh: "价值判断",
                      en: "Value judgements",
                    },
                  ] as const
                ).map((group) => (
                  <section
                    key={group.key}
                    className={`evidence-ledger__group evidence-ledger__group--${group.type}`}
                  >
                    <div className="evidence-ledger__heading">
                      <i />
                      <h3>{choose(group.zh, group.en)}</h3>
                      <span>{report.evidence_and_limitations[group.key].length}</span>
                    </div>
                    {report.evidence_and_limitations[group.key].length ? (
                      <ul>
                        {report.evidence_and_limitations[group.key].map((item, index) => (
                          <li key={`${item}-${index}`}>{item}</li>
                        ))}
                      </ul>
                    ) : (
                      <p className="muted-copy">
                        {choose("本次报告未列此类说法。", "No claims in this category were reported.")}
                      </p>
                    )}
                  </section>
                ))}
              </div>
              <div className="limitations-box">
                <ShieldAlert size={19} aria-hidden="true" />
                <div>
                  <h3>{choose("范围与限制", "Scope & limitations")}</h3>
                  <ul className="fine-list fine-list--warning">
                    {report.evidence_and_limitations.limitations.map((item) => (
                      <li key={item}>{item}</li>
                    ))}
                  </ul>
                </div>
              </div>
              {evidenceAnchors.length ? (
                <details className="report-anchors">
                  <summary>
                    <BookOpenText size={14} aria-hidden="true" />
                    {choose(
                      `查看证据锚点（${evidenceAnchors.length}）`,
                      `Inspect evidence anchors (${evidenceAnchors.length})`,
                    )}
                    <ChevronDown size={14} aria-hidden="true" />
                  </summary>
                  <div>
                    {evidenceAnchors.map(({ expertName: sourceExpert, evidence }) => (
                      <article key={`${sourceExpert}-${evidence.id}`}>
                        <strong>{sourceExpert}</strong>
                        <span>{evidence.claim}</span>
                        <EvidenceAnchorView anchor={evidence.anchor} />
                      </article>
                    ))}
                  </div>
                </details>
              ) : null}
            </ReportSection>

            <ReportSection
              id="models"
              number={sectionNumber("models")}
              eyebrow={choose("模型比较复盘", "Model comparison debrief")}
              title={choose(
                "品牌身份只作为事后复盘信息出现",
                "Model identities are revealed only for debrief",
              )}
            >
              <div className="report-model-summary">
                <div className="report-model-summary__lead">
                  <GitCompareArrows size={22} strokeWidth={1.4} aria-hidden="true" />
                  <div>
                    <strong>
                      {session.model_comparison.length}{" "}
                      {choose("份模型比较记录", "model comparison record(s)")}
                    </strong>
                    <p>
                      {choose(
                        "匿名交叉评审阶段不显示模型品牌；此处保留事后比较入口，避免“先看品牌再看答案”的自动化偏见。",
                        "Model brands stay hidden during anonymous cross-review. This debrief entry prevents automation bias from “seeing the brand before the argument”.",
                      )}
                    </p>
                  </div>
                </div>
                {report.identity_reveal ? (
                  <div className="report-identity-reveal">
                    <p className="eyebrow">
                      {choose("报告中的身份映射 / IDENTITY REVEAL", "IDENTITY REVEAL IN REPORT")}
                    </p>
                    <p>
                      {report.identity_reveal.reason ||
                        choose(
                          "仅用于综合报告的事后溯源。",
                          "Used only for post-hoc provenance in this synthesis.",
                        )}
                      {report.identity_reveal.revealed_at
                        ? ` · ${formatDate(report.identity_reveal.revealed_at, locale)}`
                        : ""}
                    </p>
                    {identityEntries.length ? (
                      <dl className="identity-map">
                        {identityEntries.map(([alias, entry]) => (
                          <div key={alias}>
                            <dt>{alias}</dt>
                            <dd>
                              <strong>
                                {entry.expert_name || entry.role || "—"}
                              </strong>
                              <span>
                                {entry.provider || "—"} · {entry.model || "—"}
                              </span>
                              {entry.fallback_from ? (
                                <small>
                                  fallback from{" "}
                                  {formatFallback(entry.fallback_from)}
                                </small>
                              ) : null}
                            </dd>
                          </div>
                        ))}
                      </dl>
                    ) : null}
                  </div>
                ) : (
                  <div className="report-identity-sealed">
                    <LockKeyhole size={16} aria-hidden="true" />
                    <p>
                      {choose(
                        "本报告不包含私有身份映射；如需逐项对照原始回答、覆盖、证据与遗漏，请进入 Compare Models 后显式解盲。",
                        "This report contains no private identity map. To inspect raw summaries, coverage, evidence and omissions side by side, open Compare Models and explicitly unblind.",
                      )}
                    </p>
                  </div>
                )}
                <Link
                  to={`/review/${session.id}?tab=models`}
                  className="btn btn--secondary report-model-summary__link no-print"
                >
                  <span>
                    {choose(
                      "打开 Compare Models 复盘",
                      "Open Compare Models debrief",
                    )}
                  </span>
                  <ArrowRight size={15} aria-hidden="true" />
                </Link>
              </div>
            </ReportSection>

            {report.personalisation ? (
              <ReportSection
                id="personalisation"
                number={sectionNumber("personalisation")}
                eyebrow={choose("个性化前后对照", "Before / after personalisation")}
                title={choose(
                  "偏好如何改变顺序，以及选项是否被保留",
                  "How preferences changed the order—and whether options survived",
                )}
              >
                <PersonalisationBeforeAfter
                  report={report.personalisation}
                  objectiveCandidateSet={session.objective_candidate_set}
                />
              </ReportSection>
            ) : null}

            <ReportSection
              id="actions"
              number={sectionNumber("actions")}
              eyebrow={choose("建议行动", "Recommended actions")}
              title={choose("把判断变成下一步可验证的行动", "Turn judgement into testable next moves")}
            >
              <div className="actions-list">
                {report.recommended_actions.map((action, index) => (
                  <article key={`${action.title}-${index}`}>
                    <span className="actions-list__number">
                      {String(index + 1).padStart(2, "0")}
                    </span>
                    <Badge
                      tone={
                        action.priority === "now"
                          ? "burgundy"
                          : action.priority === "next"
                            ? "moss"
                            : "ochre"
                      }
                    >
                      {choose(priorityMeta[action.priority].zh, priorityMeta[action.priority].en)}
                    </Badge>
                    <div>
                      <h3>{action.title}</h3>
                      <p>{action.description}</p>
                      <small>
                        <strong>{choose("代价与权衡：", "Trade-off: ")}</strong>
                        {action.tradeoff}
                      </small>
                    </div>
                  </article>
                ))}
              </div>
            </ReportSection>

            <ReportSection
              id="revision"
              number={sectionNumber("revision")}
              eyebrow={choose("结论何时改变", "What could change the conclusion")}
              title={choose("这不是最终真理，而是当前证据下的判断", "This is a judgement under evidence—not a final truth")}
            >
              <div className="revision-triggers">
                <div>
                  <h3>
                    <ArrowRight size={15} aria-hidden="true" />
                    {choose("以下条件会改变结论", "Conditions that could change it")}
                  </h3>
                  <ol>
                    {report.what_could_change_conclusion.map((item, index) => (
                      <li key={`${item}-${index}`}>
                        <span>{index + 1}</span>
                        <p>{item}</p>
                      </li>
                    ))}
                  </ol>
                </div>
                <div>
                  <h3>
                    <CircleHelp size={15} aria-hidden="true" />
                    {choose("仍需回答的问题", "Questions still open")}
                  </h3>
                  <ol>
                    {report.unresolved_questions.map((item, index) => (
                      <li key={`${item}-${index}`}>
                        <span>{index + 1}</span>
                        <p>{item}</p>
                      </li>
                    ))}
                  </ol>
                </div>
              </div>
            </ReportSection>

            <ReportSection
              id="record"
              number={sectionNumber("record")}
              eyebrow={choose("决策记录", "Decision record")}
              title={choose("这份报告如何形成", "How this report came to be")}
            >
              <div className="decision-timeline">
                {report.decision_record.map((item, index) => (
                  <div key={`${item}-${index}`}>
                    <span>{String(index + 1).padStart(2, "0")}</span>
                    <p>{item}</p>
                  </div>
                ))}
              </div>
              <div className="record-metadata">
                <div>
                  <span>{choose("运行模式", "Run mode")}</span>
                  <strong>{session.provider_summary}</strong>
                </div>
                <div>
                  <span>{choose("总耗时", "Elapsed")}</span>
                  <strong>{formatDuration(session.elapsed_ms)}</strong>
                </div>
                <div>
                  <span>{choose("公开过程事件", "Public trace")}</span>
                  <strong>{session.events.length}</strong>
                </div>
                <div>
                  <span>{choose("报告标识", "Report ID")}</span>
                  <strong>{report.id.slice(0, 12)}</strong>
                </div>
              </div>
              <p className="report-final-note">
                <BookOpenText size={14} aria-hidden="true" />
                {choose(
                  "本报告只综合公开、结构化的专家输出，不采集模型隐藏思维链。所有专家均为 AI 模拟角色；Demo 报告中的专家与内容为明确标识的模拟数据。",
                  "This report synthesises public, structured expert outputs only—no hidden model reasoning. All experts are AI-simulated roles; Demo reports contain clearly labelled simulated material.",
                )}
              </p>
            </ReportSection>
          </article>
        </div>

        <div className="report-end-cta no-print">
          <div>
            <p className="eyebrow">{choose("继续检验这份结论", "Keep testing the conclusion")}</p>
            <h2>{choose("最有价值的下一步，通常是追问最不舒服的那一点。", "The most useful next step is often the point that unsettles you.")}</h2>
          </div>
          <div className="button-row">
            <Link
              to={`/review/${session.id}?tab=models`}
              className="btn btn--secondary btn--lg"
            >
              <span>{choose("Compare Models 复盘", "Compare Models debrief")}</span>
              <GitCompareArrows size={15} aria-hidden="true" />
            </Link>
            <Link to={`/review/${session.id}`} className="btn btn--secondary btn--lg">
              <span>{choose("返回评审与追问", "Reopen review")}</span>
              <ArrowRight size={15} aria-hidden="true" />
            </Link>
            <Link to="/" className="btn btn--primary btn--lg">
              <span>{choose("开始新议题", "Start a new inquiry")}</span>
              <ArrowRight size={15} aria-hidden="true" />
            </Link>
          </div>
        </div>
      </div>
      <div className="print-footer">
        <span>THE COUNCIL — Intelligence Through Disagreement</span>
        <span>{session.title} · {formatDate(report.generated_at, "en", false)}</span>
      </div>
    </div>
  );
}

