import { AnimatePresence, motion, useReducedMotion } from "framer-motion";
import {
  Activity,
  AlertCircle,
  ArrowRight,
  BookOpenText,
  Check,
  ChevronRight,
  Eye,
  GitCompareArrows,
  Info,
  Lock,
  MessageSquareQuote,
  Save,
  Settings2,
  ShieldCheck,
  Sparkles,
  Trash2,
  UserPlus,
  X,
} from "lucide-react";
import { useCallback, useEffect, useId, useMemo, useRef, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { SessionHeader } from "../components/SessionHeader";
import {
  EvidenceAnchorView,
  ExpertProvenance,
  RunControlSummary,
  RunProvenanceBanner,
  expertFailureReason,
  failedExperts,
  isFailedExpert,
} from "../components/RunProvenance";
import {
  Badge,
  Button,
  DemoBadge,
  ErrorState,
  Modal,
  PageLoader,
  Spinner,
  cx,
} from "../components/ui";
import { api, ApiError, errorMessage } from "../lib/api";
import { useApp } from "../lib/app-context";
import { formatDuration } from "../lib/format";
import {
  STAGES,
  accentHex,
  evidenceLabels,
  expertStatusLabels,
  localLabel,
  relationColor,
  relationLabel,
  stageIndex,
} from "../lib/presentation";
import type { Expert, Session } from "../types";

interface Point {
  x: number;
  y: number;
}

function expertPositions(experts: Expert[]): Record<string, Point> {
  const positions: Record<string, Point> = {};
  const count = Math.max(experts.length, 1);
  experts.forEach((expert, index) => {
    const angle = -Math.PI / 2 + (index * Math.PI * 2) / count;
    positions[expert.id] = {
      x: 50 + 41.5 * Math.cos(angle),
      y: 50 + 38.5 * Math.sin(angle),
    };
  });
  return positions;
}

function relationPath(
  from: Point,
  to: Point,
  index: number,
): string {
  const x1 = from.x * 10;
  const y1 = from.y * 7;
  const x2 = to.x * 10;
  const y2 = to.y * 7;
  const midX = (x1 + x2) / 2;
  const midY = (y1 + y2) / 2;
  const controlX = 500 + (midX - 500) * 1.28;
  const controlY = 350 + (midY - 350) * 1.28;
  const dx = x2 - x1;
  const dy = y2 - y1;
  const length = Math.hypot(dx, dy) || 1;
  const normalX = -dy / length;
  const normalY = dx / length;
  const offset = ((index % 3) - 1) * 18;
  return `M ${x1} ${y1} Q ${controlX + normalX * offset} ${
    controlY + normalY * offset
  } ${x2} ${y2}`;
}

function CouncilRoundtable({
  session,
  selectedId,
  onSelect,
}: {
  session: Session;
  selectedId: string | null;
  onSelect: (id: string) => void;
}) {
  const { choose, locale } = useApp();
  const reduceMotion = useReducedMotion();
  const positions = useMemo(() => expertPositions(session.experts), [session.experts]);
  const relations = session.relations.filter(
    (relation) => positions[relation.from] && positions[relation.to],
  );
  const active = stageIndex(session.current_stage);
  const partial = session.status === "partial";
  const currentStage =
    session.current_stage === "complete"
      ? partial
        ? { zh: "部分完成", en: "Evaluation partial" }
        : { zh: "评估完成", en: "Evaluation complete" }
      : STAGES.find((item) => item.id === session.current_stage) ??
        (session.current_stage === "queued"
          ? { zh: "等待入场", en: "Preparing the room" }
          : { zh: "评估中断", en: "Evaluation interrupted" });

  return (
    <div
      className={cx(
        "roundtable-board",
        session.status === "running" && "is-running",
        partial && "is-partial",
      )}
    >
      <div className="roundtable-board__head">
        <div>
          <p className="eyebrow">{choose("会议室 / LIVE CHAMBER", "LIVE CHAMBER")}</p>
          <h2>{choose(currentStage.zh, currentStage.en)}</h2>
        </div>
        <div className="roundtable-board__status">
          <span
            className={cx(
              "status-orb",
              session.status === "complete" && "status-orb--complete",
              partial && "status-orb--partial",
              session.status === "failed" && "status-orb--failed",
            )}
          />
          {session.status === "running" || session.status === "queued"
            ? choose("正在实时更新", "Updating live")
            : session.status === "complete"
              ? choose("所有阶段已记录", "All stages recorded")
              : partial
                ? choose("部分完成 · 有失败席位", "Partial · failed expert seats")
              : choose("流程未完成", "Run incomplete")}
        </div>
      </div>

      <div className="roundtable-stage">
        {session.experts.length === 0 ? (
          <div className="roundtable-waiting">
            <div className="orbit-loader" aria-hidden="true">
              <span />
              <span />
              <span />
            </div>
            <p>{choose("主席正在解释问题并组建专家席…", "The chair is interpreting the task and assembling the panel…")}</p>
          </div>
        ) : (
          <>
            <svg
              className="roundtable-relations"
              viewBox="0 0 1000 700"
              preserveAspectRatio="none"
              aria-hidden="true"
            >
              {relations.map((relation, index) => {
                const related =
                  !selectedId ||
                  relation.from === selectedId ||
                  relation.to === selectedId;
                return (
                  <motion.path
                    key={relation.id}
                    d={relationPath(
                      positions[relation.from],
                      positions[relation.to],
                      index,
                    )}
                    fill="none"
                    stroke={relationColor(relation.type)}
                    strokeWidth={related ? 1.8 : 1}
                    strokeDasharray={
                      relation.type === "support" ? undefined : "5 7"
                    }
                    vectorEffect="non-scaling-stroke"
                    opacity={related ? 0.68 : 0.11}
                    initial={reduceMotion ? false : { pathLength: 0, opacity: 0 }}
                    animate={{ pathLength: 1, opacity: related ? 0.68 : 0.11 }}
                    transition={{ duration: 0.7, delay: Math.min(index * 0.03, 0.4) }}
                  />
                );
              })}
            </svg>

            <span className="roundtable-ring roundtable-ring--outer" aria-hidden="true" />
            <span className="roundtable-ring roundtable-ring--inner" aria-hidden="true" />

            <div className="roundtable-question">
              <span className="roundtable-question__numeral">
                {choose("议题", "QUERY")}
              </span>
              <p>{session.question}</p>
              <span className="roundtable-question__meta">
                {session.experts.length} {choose("席 · 独立判断", "minds · independent")}
              </span>
            </div>

            {session.experts.map((expert) => {
              const point = positions[expert.id];
              const selected = selectedId === expert.id;
              const relationCount = relations.filter(
                (relation) =>
                  relation.from === expert.id || relation.to === expert.id,
              ).length;
              const expertFailed = isFailedExpert(expert);
              return (
                <button
                  type="button"
                  key={expert.id}
                  className={cx(
                    "roundtable-node",
                    selected && "is-selected",
                    `roundtable-node--${expert.status}`,
                    expertFailed && "is-failed",
                    selectedId && !selected && "is-muted",
                  )}
                  style={
                    {
                      left: `${point.x}%`,
                      top: `${point.y}%`,
                      "--node-accent": accentHex[expert.accent] ?? "var(--burgundy)",
                    } as React.CSSProperties
                  }
                  onClick={() => onSelect(expert.id)}
                  aria-label={`${expert.name}, ${expert.role}. ${localLabel(
                    locale,
                    expertStatusLabels[expert.status],
                  )}${expertFailed ? `, ${choose("调用失败", "call failed")}` : ""}. ${choose(
                    "打开独立分析",
                    "Open independent analysis",
                  )}`}
                >
                  <span className="roundtable-node__avatar">
                    <span>{expert.initials}</span>
                    <i className="roundtable-node__status" />
                  </span>
                  <span className="roundtable-node__copy">
                    <strong>{expert.name}</strong>
                    <small>{expert.role}</small>
                    {expertFailed ? (
                      <em className="roundtable-node__failure">
                        {choose("调用失败", "Call failed")}
                      </em>
                    ) : relationCount > 0 ? (
                      <em>
                        {relationCount} {choose("条评审关系", "reviews")}
                      </em>
                    ) : null}
                  </span>
                </button>
              );
            })}
          </>
        )}
      </div>

      <div className="roundtable-board__foot">
        <div className="relation-legend" aria-label={choose("关系图例", "Relation legend")}>
          {["challenge", "support", "evidence_request", "bias_check"].map((type) => (
            <span key={type}>
              <i style={{ background: relationColor(type) }} />
              {relationLabel(type, locale)}
            </span>
          ))}
        </div>
        <p>
          {choose(
            "连线只来自实际发生的评审关系；点击任意席位查看公开分析。",
            "Lines appear only for recorded review relations. Select any seat to inspect its public analysis.",
          )}
        </p>
      </div>
      {active >= 0 ? <span className="sr-only">{active + 1} / {STAGES.length}</span> : null}
    </div>
  );
}

function StageRail({ session }: { session: Session }) {
  const { choose } = useApp();
  const active = stageIndex(session.current_stage);
  const terminal =
    session.current_stage === "complete" || session.status === "partial";
  return (
    <ol className="stage-rail" aria-label={choose("代理工作流程阶段", "Agent workflow stages")}>
      {STAGES.map((stage, index) => {
        const state =
          terminal || index < active
            ? "complete"
            : index === active
              ? "active"
              : "upcoming";
        return (
          <li
            key={stage.id}
            className={cx("stage-rail__item", `is-${state}`)}
          >
            <span className="stage-rail__marker">
              {state === "complete" ? (
                <Check size={12} strokeWidth={2.4} aria-hidden="true" />
              ) : (
                stage.number
              )}
            </span>
            <span className="stage-rail__label">
              <strong>{choose(stage.zh, stage.en)}</strong>
              <small>
                {state === "complete"
                  ? choose("已完成", "Complete")
                  : state === "active"
                    ? session.status === "running"
                      ? choose("进行中", "In progress")
                      : choose("等待中", "Waiting")
                    : choose("待开始", "Queued")}
              </small>
            </span>
          </li>
        );
      })}
    </ol>
  );
}

function EventRecord({
  session,
  className,
}: {
  session: Session;
  className?: string;
}) {
  const { choose, locale } = useApp();
  const events = [...session.events].reverse();
  return (
    <aside className={cx("event-record", className)}>
      <div className="event-record__head">
        <div>
          <p className="eyebrow">{choose("过程记录", "Decision record")}</p>
          <h3>{choose("房间里发生了什么", "What happened in the room")}</h3>
        </div>
        <Activity size={17} aria-hidden="true" />
      </div>
      {events.length === 0 ? (
        <p className="event-record__empty">
          {choose("等待第一条记录…", "Waiting for the first record…")}
        </p>
      ) : (
        <ol className="event-list">
          {events.slice(0, 12).map((event, index) => {
            const actor = event.actor_id
              ? session.experts.find((expert) => expert.id === event.actor_id)
              : undefined;
            return (
              <li key={event.id} className={cx("event-item", index === 0 && "is-latest")}>
                <span className="event-item__dot" />
                <div>
                  <div className="event-item__meta">
                    <span>
                      {event.type.replace("_", " ").toUpperCase()}
                    </span>
                    <time dateTime={event.timestamp}>
                      {new Intl.DateTimeFormat(locale === "zh" ? "zh-CN" : "en-AU", {
                        hour: "2-digit",
                        minute: "2-digit",
                        second: "2-digit",
                      }).format(new Date(event.timestamp))}
                    </time>
                  </div>
                  <p>{choose(event.message_zh, event.message_en)}</p>
                  {actor ? (
                    <small>
                      {actor.name} · {actor.role}
                    </small>
                  ) : null}
                </div>
              </li>
            );
          })}
        </ol>
      )}
      <div className="event-record__foot">
        <span>{session.events.length} {choose("条公开过程记录", "public trace entries")}</span>
        <span>{choose("不采集隐藏思维链", "No hidden chain-of-thought")}</span>
      </div>
    </aside>
  );
}

function InterpretationNote({ session }: { session: Session }) {
  const { choose } = useApp();
  const interpretation = session.interpretation;
  if (!interpretation) return null;
  return (
    <section className="interpretation-note" aria-labelledby="interpretation-title">
      <div className="interpretation-note__heading">
        <div>
          <p className="eyebrow">{choose("阶段一 · 问题诠释", "Stage 01 · Task interpretation")}</p>
          <h2 id="interpretation-title">
            {choose("主席如何理解这个问题", "How the chair read the question")}
          </h2>
        </div>
        {interpretation.is_demo ? <DemoBadge label={choose("模拟诠释", "Simulated read")} /> : null}
      </div>
      <div className="interpretation-note__grid">
        <div className="interpretation-note__summary">
          <p>{interpretation.summary}</p>
          <dl className="interpretation-facts">
            <div>
              <dt>{choose("任务类型", "Task type")}</dt>
              <dd>{interpretation.task_type}</dd>
            </div>
            <div>
              <dt>{choose("领域", "Domain")}</dt>
              <dd>{interpretation.domain}</dd>
            </div>
            <div>
              <dt>{choose("复杂度", "Complexity")}</dt>
              <dd>{interpretation.complexity}</dd>
            </div>
          </dl>
        </div>
        <div className="interpretation-columns">
          <div>
            <h3>{choose("评价标准", "Evaluation criteria")}</h3>
            <ul className="fine-list">
              {interpretation.evaluation_criteria.map((item) => (
                <li key={item}>{item}</li>
              ))}
            </ul>
          </div>
          <div>
            <h3>{choose("显性要求与硬约束", "Explicit needs & constraints")}</h3>
            <ul className="fine-list">
              {[
                ...interpretation.explicit_requirements,
                ...interpretation.hard_constraints,
              ].map((item) => (
                <li key={item}>{item}</li>
              ))}
            </ul>
          </div>
          <div>
            <h3>{choose("隐藏假设", "Hidden assumptions")}</h3>
            <ul className="fine-list fine-list--warning">
              {interpretation.hidden_assumptions.map((item) => (
                <li key={item}>{item}</li>
              ))}
            </ul>
          </div>
          <div>
            <h3>{choose("仍缺少的信息", "Missing information")}</h3>
            <ul className="fine-list fine-list--muted">
              {interpretation.missing_information.map((item) => (
                <li key={item}>{item}</li>
              ))}
            </ul>
          </div>
        </div>
      </div>
    </section>
  );
}

function SupplementalEvidence({ session }: { session: Session }) {
  const { choose } = useApp();
  if (!session.supplemental_rounds.length) return null;
  return (
    <section className="supplemental-note">
      <div className="interpretation-note__heading">
        <div>
          <p className="eyebrow">{choose("主席的自适应决策", "Adaptive chair decisions")}</p>
          <h2>{choose("分歧之后，又追问了什么", "What the room asked next")}</h2>
        </div>
        <Badge tone="moss">
          {session.supplemental_rounds.length} {choose("轮补充", "supplemental round(s)")}
        </Badge>
      </div>
      {session.adaptive_decisions.map((decision) => (
        <article className="decision-strip" key={decision.id}>
          <span className="decision-strip__round">
            R{decision.round}
          </span>
          <div>
            <strong>{decision.decision.replaceAll("_", " ")}</strong>
            <p>{decision.rationale}</p>
            {decision.requests.map((request, index) => (
              <p className="decision-strip__request" key={`${decision.id}-${index}`}>
                <MessageSquareQuote size={13} aria-hidden="true" />
                {request.reason}: “{request.prompt}”
              </p>
            ))}
          </div>
        </article>
      ))}
      {session.supplemental_rounds.map((round) => (
        <div className="supplemental-round" key={round.id}>
          <p className="eyebrow">
            {choose(`第 ${round.round} 轮 · ${round.trigger}`, `Round ${round.round} · ${round.trigger}`)}
          </p>
          <div className="supplemental-round__grid">
            {round.responses.map((response) => (
              <article key={`${round.id}-${response.expert_id}`}>
                <h4>{response.expert_name}</h4>
                <p>{response.summary}</p>
                {response.revisions.length ? (
                  <ul className="fine-list">
                    {response.revisions.map((item) => (
                      <li key={item}>{item}</li>
                    ))}
                  </ul>
                ) : null}
              </article>
            ))}
          </div>
        </div>
      ))}
    </section>
  );
}

function ExpertDrawer({
  expert,
  session,
  onClose,
}: {
  expert: Expert | null;
  session: Session;
  onClose: () => void;
}) {
  const { choose, locale } = useApp();
  const closeRef = useRef<HTMLButtonElement>(null);
  const drawerRef = useRef<HTMLElement>(null);
  const titleId = useId();

  useEffect(() => {
    if (!expert) return;
    const previous = document.activeElement as HTMLElement | null;
    const inertTargets = Array.from(
      document.querySelectorAll<HTMLElement>(
        ".site-header, .site-footer, .session-header, .chamber-shell, .skip-link",
      ),
    );
    const timer = window.setTimeout(() => closeRef.current?.focus(), 80);
    const handleKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        onClose();
        return;
      }
      if (event.key !== "Tab" || !drawerRef.current) return;
      const focusables = Array.from(
        drawerRef.current.querySelectorAll<HTMLElement>(
          'button:not([disabled]), [href], input:not([disabled]), textarea:not([disabled]), select:not([disabled]), summary, [tabindex]:not([tabindex="-1"])',
        ),
      );
      if (!focusables.length) {
        event.preventDefault();
        drawerRef.current.focus();
        return;
      }
      const first = focusables[0];
      const last = focusables[focusables.length - 1];
      const inside = drawerRef.current.contains(document.activeElement);
      if (event.shiftKey && (document.activeElement === first || !inside)) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && (document.activeElement === last || !inside)) {
        event.preventDefault();
        first.focus();
      }
    };
    document.addEventListener("keydown", handleKey);
    document.body.classList.add("menu-open");
    inertTargets.forEach((target) => target.setAttribute("inert", ""));
    return () => {
      window.clearTimeout(timer);
      document.removeEventListener("keydown", handleKey);
      document.body.classList.remove("menu-open");
      inertTargets.forEach((target) => target.removeAttribute("inert"));
      previous?.focus();
    };
  }, [expert, onClose]);

  const relations = expert
    ? session.relations.filter(
        (relation) => relation.from === expert.id || relation.to === expert.id,
      )
    : [];

  return (
    <AnimatePresence>
      {expert ? (
        <>
          <motion.button
            type="button"
            className="drawer-backdrop"
            aria-label={choose("关闭专家面板", "Close expert panel")}
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={onClose}
          />
          <motion.aside
            ref={drawerRef}
            className="expert-drawer"
            role="dialog"
            aria-modal="true"
            aria-labelledby={titleId}
            tabIndex={-1}
            initial={{ x: "100%" }}
            animate={{ x: 0 }}
            exit={{ x: "100%" }}
            transition={{ type: "spring", damping: 28, stiffness: 280 }}
          >
            <div className="expert-drawer__top">
              <span className="eyebrow">
                {choose("独立分析档案", "Independent analysis")}
              </span>
              <button
                ref={closeRef}
                type="button"
                className="icon-btn"
                onClick={onClose}
                aria-label={choose("关闭", "Close")}
              >
                <X size={19} aria-hidden="true" />
              </button>
            </div>
            <div className="expert-drawer__scroll">
              <header className="expert-profile">
                <div
                  className="expert-profile__avatar"
                  style={
                    {
                      "--node-accent": accentHex[expert.accent] ?? "var(--burgundy)",
                    } as React.CSSProperties
                  }
                >
                  {expert.initials}
                </div>
                <div>
                  <div className="expert-profile__tags">
                    <Badge tone={expert.kind === "permanent" ? "moss" : "burgundy"}>
                      {expert.kind === "permanent"
                        ? choose("常驻评审", "Permanent reviewer")
                        : expert.kind === "manual"
                          ? choose("人工提交", "Manual submission")
                          : choose("动态专家", "Domain expert")}
                    </Badge>
                    {expert.is_demo ? <DemoBadge label="DEMO" /> : null}
                  </div>
                  <h2 id={titleId}>{expert.name}</h2>
                  <p>{expert.role}</p>
                </div>
              </header>

              {isFailedExpert(expert) ? (
                <div className="expert-error" role="alert">
                  <AlertCircle size={17} aria-hidden="true" />
                  <div>
                    <strong>{choose("该专家调用失败", "This expert call failed")}</strong>
                    <p>
                      {expertFailureReason(expert) ||
                        choose("未返回结果，本报告不会伪造其意见。", "No result returned; its opinion is not fabricated.")}
                    </p>
                  </div>
                </div>
              ) : null}

              <ExpertProvenance expert={expert} />

              <dl className="expert-meta-grid">
                <div>
                  <dt>{choose("模型", "Model")}</dt>
                  <dd>{expert.assigned_model}</dd>
                </div>
                <div>
                  <dt>{choose("Provider", "Provider")}</dt>
                  <dd>{expert.assigned_provider}</dd>
                </div>
                <div>
                  <dt>{choose("状态", "Status")}</dt>
                  <dd>{localLabel(locale, expertStatusLabels[expert.status])}</dd>
                </div>
                <div>
                  <dt>{choose("响应时间", "Latency")}</dt>
                  <dd>{formatDuration(expert.response_time_ms)}</dd>
                </div>
              </dl>
              {expert.assigned_provider !== "demo" && !expert.is_demo ? (
                <p className="expert-usage-note">
                  {typeof expert.estimated_cost === "number"
                    ? choose(
                        `估算成本 ${expert.currency ?? ""} ${expert.estimated_cost.toFixed(4)} · ${
                          (expert.usage?.prompt_tokens ?? 0) +
                          (expert.usage?.completion_tokens ?? 0)
                        } tokens（按已配置价格表）`,
                        `Estimated cost ${expert.currency ?? ""} ${expert.estimated_cost.toFixed(4)} · ${
                          (expert.usage?.prompt_tokens ?? 0) +
                          (expert.usage?.completion_tokens ?? 0)
                        } tokens (configured price table)`,
                      )
                    : choose(
                        `价格表未配置，费用未估算 · ${
                          (expert.usage?.prompt_tokens ?? 0) +
                          (expert.usage?.completion_tokens ?? 0)
                        } tokens`,
                        `Pricing table not configured; cost not estimated · ${
                          (expert.usage?.prompt_tokens ?? 0) +
                          (expert.usage?.completion_tokens ?? 0)
                        } tokens`,
                      )}
                </p>
              ) : null}

              <section className="drawer-section">
                <h3>
                  <Sparkles size={14} aria-hidden="true" />
                  {choose("为何受邀", "Why this seat exists")}
                </h3>
                <p>{expert.selection_reason}</p>
                <div className="expertise-chips">
                  {expert.expertise.map((item) => (
                    <Badge tone="outline" key={item}>
                      {item}
                    </Badge>
                  ))}
                </div>
                {expert.objectives.length ? (
                  <ul className="fine-list">
                    {expert.objectives.map((item) => (
                      <li key={item}>{item}</li>
                    ))}
                  </ul>
                ) : null}
              </section>

              <section className="drawer-section">
                <h3>
                  <Eye size={14} aria-hidden="true" />
                  {choose("本次实际收到的背景", "What this expert actually received")}
                </h3>
                <ul className="context-list">
                  {expert.context_received.length ? (
                    expert.context_received.map((item) => (
                      <li key={item}>
                        <Check size={13} aria-hidden="true" />
                        {item}
                      </li>
                    ))
                  ) : (
                    <li>
                      <Check size={13} aria-hidden="true" />
                      {choose("仅收到当前问题与统一评价标准", "Only the current task and shared criteria")}
                    </li>
                  )}
                </ul>
                <p className="withheld-note">
                  <Lock size={12} aria-hidden="true" />
                  {choose(
                    "第一轮不会收到其他专家回答；默认也不会收到历史偏好。",
                    "No peer answers were shared in round one; history was withheld by default.",
                  )}
                </p>
              </section>

              {expert.findings ? (
                <>
                  <section className="drawer-section drawer-section--finding">
                    <p className="eyebrow">{choose("独立判断", "Independent finding")}</p>
                    <blockquote>{expert.findings.summary}</blockquote>
                  </section>
                  <section className="drawer-section">
                    <h3>{choose("主要论点", "Key points")}</h3>
                    <ol className="numbered-points">
                      {expert.findings.key_points.map((item, index) => (
                        <li key={item}>
                          <span>{String(index + 1).padStart(2, "0")}</span>
                          <p>{item}</p>
                        </li>
                      ))}
                    </ol>
                  </section>
                  <section className="drawer-section">
                    <h3>{choose("证据与论证基础", "Evidence & basis")}</h3>
                    <div className="evidence-stack">
                      {expert.findings.evidence.map((item) => (
                        <article className={`evidence-item evidence-item--${item.type}`} key={item.id}>
                          <div className="evidence-item__top">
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
                            <span>
                              {item.verification_status === "verified"
                                ? choose("已核实", "Verified")
                                : item.verification_status === "unverified"
                                  ? choose("尚未核实", "Unverified")
                                  : choose("无需外部核实", "Not applicable")}
                            </span>
                          </div>
                          <strong>{item.claim}</strong>
                          <p>{item.basis}</p>
                          {item.source_label ? (
                            <small>{choose("依据：", "Basis: ")}{item.source_label}</small>
                          ) : null}
                          {item.note ? <small>{item.note}</small> : null}
                          <EvidenceAnchorView anchor={item.anchor} />
                        </article>
                      ))}
                    </div>
                  </section>
                  <div className="drawer-two-col">
                    <section className="drawer-section">
                      <h3>{choose("不确定性", "Uncertainties")}</h3>
                      <ul className="fine-list fine-list--warning">
                        {expert.findings.uncertainties.map((item) => (
                          <li key={item}>{item}</li>
                        ))}
                      </ul>
                    </section>
                    <section className="drawer-section">
                      <h3>{choose("建议", "Recommendations")}</h3>
                      <ul className="fine-list">
                        {expert.findings.recommendations.map((item) => (
                          <li key={item}>{item}</li>
                        ))}
                      </ul>
                    </section>
                  </div>
                  {expert.findings.assumptions.length ? (
                    <section className="drawer-section">
                      <h3>{choose("关键假设", "Assumptions")}</h3>
                      <ul className="fine-list fine-list--muted">
                        {expert.findings.assumptions.map((item) => (
                          <li key={item}>{item}</li>
                        ))}
                      </ul>
                    </section>
                  ) : null}
                  <details className="raw-response">
                    <summary>
                      <BookOpenText size={14} aria-hidden="true" />
                      {choose("查看公开结构化原始回答", "View public structured response")}
                      <ChevronRight size={14} aria-hidden="true" />
                    </summary>
                    <pre>{JSON.stringify(expert.findings, null, 2)}</pre>
                  </details>
                </>
              ) : expert.status !== "error" ? (
                <div className="drawer-working">
                  <Spinner
                    label={choose(
                      "该专家正在独立完成评估，回答不会共享给其他专家…",
                      "This expert is working in isolation; its answer is not shared with peers…",
                    )}
                  />
                </div>
              ) : null}

              {relations.length ? (
                <section className="drawer-section">
                  <h3>
                    <GitCompareArrows size={14} aria-hidden="true" />
                    {choose("已记录的评审关系", "Recorded review relations")}
                  </h3>
                  <div className="relation-list">
                    {relations.map((relation) => {
                      const isFrom = relation.from === expert.id;
                      const peer = session.experts.find(
                        (item) => item.id === (isFrom ? relation.to : relation.from),
                      );
                      return (
                        <div className="relation-row" key={relation.id}>
                          <span
                            className="relation-row__mark"
                            style={{ background: relationColor(relation.type) }}
                          />
                          <div>
                            <strong>
                              {isFrom ? choose("我 → ", "This expert → ") : choose("→ 我 · ", "→ This expert · ")}
                              {peer?.name ?? choose("匿名评审对象", "Anonymous peer")}
                            </strong>
                            <span>{relationLabel(relation.type, locale)} · {relation.label}</span>
                            <p>{relation.rationale}</p>
                          </div>
                        </div>
                      );
                    })}
                  </div>
                </section>
              ) : null}
            </div>
          </motion.aside>
        </>
      ) : null}
    </AnimatePresence>
  );
}

export function ChamberPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const { choose, toast } = useApp();
  const [session, setSession] = useState<Session | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<{ message: string; notFound: boolean } | null>(null);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [refreshKey, setRefreshKey] = useState(0);
  const [panelOpen, setPanelOpen] = useState(false);
  const [panelSaving, setPanelSaving] = useState(false);
  const [panelError, setPanelError] = useState("");
  const panelSaveLockRef = useRef(false);
  const [expertDrafts, setExpertDrafts] = useState<
    Array<{
      id: string;
      name: string;
      role: string;
      expertise: string;
      objectives: string;
      assigned_provider: Expert["assigned_provider"];
      assigned_model: string;
      archetype: string;
    }>
  >([]);
  const [deletedExpertIds, setDeletedExpertIds] = useState<Set<string>>(new Set());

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
          timer = window.setTimeout(load, 550);
        }
      } catch (caught) {
        if (cancelled) return;
        setLoading(false);
        setError({
          message: errorMessage(caught),
          notFound: caught instanceof ApiError && caught.status === 404,
        });
      }
    }

    void load();
    return () => {
      cancelled = true;
      if (timer) window.clearTimeout(timer);
    };
  }, [id, refreshKey]);

  const closeDrawer = useCallback(() => setSelectedId(null), []);
  const selectedExpert = session?.experts.find((expert) => expert.id === selectedId) ?? null;

  function openPanelManager() {
    if (!session) return;
    setExpertDrafts(
      session.experts.map((expert) => ({
        id: expert.id,
        name: expert.name,
        role: expert.role,
        expertise: expert.expertise.join("，"),
        objectives: expert.objectives.join("，"),
        assigned_provider: expert.assigned_provider,
        assigned_model: expert.assigned_model,
        archetype: expert.archetype,
      })),
    );
    setDeletedExpertIds(new Set());
    setPanelError("");
    setPanelOpen(true);
  }

  function patchExpertDraft(
    expertId: string,
    update: Partial<(typeof expertDrafts)[number]>,
  ) {
    setExpertDrafts((current) =>
      current.map((draft) =>
        draft.id === expertId ? { ...draft, ...update } : draft,
      ),
    );
    setPanelError("");
  }

  function toggleExpertDeletion(expertId: string, archetype: string) {
    if (archetype === "chair") return;
    setDeletedExpertIds((current) => {
      const next = new Set(current);
      if (next.has(expertId)) next.delete(expertId);
      else next.add(expertId);
      return next;
    });
  }

  async function savePanelChanges() {
    if (!session || panelSaveLockRef.current) return;
    const remaining = expertDrafts.filter((draft) => !deletedExpertIds.has(draft.id));
    if (remaining.length < 3) {
      setPanelError(choose("委员会至少保留三位专家。", "A council must retain at least three experts."));
      return;
    }
    if (remaining.some((draft) => !draft.name.trim() || !draft.role.trim())) {
      setPanelError(choose("每位专家都需要姓名与专业角色。", "Every expert needs a name and role."));
      return;
    }
    panelSaveLockRef.current = true;
    setPanelSaving(true);
    setPanelError("");
    try {
      const updated = await api.updateSession(session.id, {
        experts: remaining.map((draft) => ({
          id: draft.id,
          name: draft.name.trim(),
          role: draft.role.trim(),
          expertise: draft.expertise
            .split(/[,，\n]/)
            .map((item) => item.trim())
            .filter(Boolean),
          objectives: draft.objectives
            .split(/[,，\n]/)
            .map((item) => item.trim())
            .filter(Boolean),
          assigned_provider: draft.assigned_provider,
          assigned_model: draft.assigned_model.trim(),
        })),
        delete_expert_ids: [...deletedExpertIds],
      });
      setSession(updated);
      setPanelOpen(false);
      if (selectedId && deletedExpertIds.has(selectedId)) setSelectedId(null);
      toast(
        choose("专家席设置已保存。", "Expert panel changes saved."),
        "success",
      );
    } catch (caught) {
      setPanelError(errorMessage(caught));
    } finally {
      panelSaveLockRef.current = false;
      setPanelSaving(false);
    }
  }

  if (loading && !session) {
    return <PageLoader label={choose("正在整理会议室…", "Preparing the council chamber…")} />;
  }
  if (error || !session) {
    return (
      <ErrorState
        title={
          error?.notFound
            ? choose("没有找到这次议会", "This council could not be found")
            : choose("暂时无法读取会议室", "The chamber is unavailable")
        }
        message={error?.message ?? choose("记录可能已被删除。", "The record may have been deleted.")}
        retry={() => setRefreshKey((value) => value + 1)}
        action={
          <Link to="/" className="btn btn--secondary btn--md">
            <span>{choose("发起新议题", "Start a new inquiry")}</span>
          </Link>
        }
      />
    );
  }

  const partial = session.status === "partial";
  const terminal = session.status === "complete" || partial;
  const failed = failedExperts(session);
  const progress =
    session.current_stage === "complete" || terminal
      ? 100
      : Math.max(4, ((stageIndex(session.current_stage) + 1) / STAGES.length) * 100);

  return (
    <div className="chamber-page">
      <SessionHeader
        session={session}
        active="chamber"
        onSessionUpdate={setSession}
      />
      <div className="editorial-container chamber-shell">
        <StageRail session={session} />
        <RunProvenanceBanner session={session} />
        <RunControlSummary session={session} />

        <div className="chamber-tools">
          <p>
            <span>{choose("你拥有专家席的编辑权", "You hold editorial control of the panel")}</span>
            {choose(
              "可调整职责、模型归属或移除专家；主席席位受保护。修改不会回写或伪造已完成的分析。",
              "Adjust remits, model assignments or remove seats; the Chair is protected. Edits never rewrite completed findings.",
            )}
          </p>
          <div className="button-row">
            <Button size="sm" onClick={openPanelManager}>
              <Settings2 size={13} aria-hidden="true" />
              {choose("管理专家席", "Manage panel")}
            </Button>
            <Link
              to={`/review/${session.id}?action=ask_expert`}
              className="btn btn--ghost btn--sm"
            >
              <UserPlus size={13} aria-hidden="true" />
              {choose("邀请新专家", "Invite expert")}
            </Link>
          </div>
        </div>

        {session.status === "failed" ? (
          <div className="run-failure" role="alert">
            <AlertCircle size={22} aria-hidden="true" />
            <div>
              <p className="eyebrow">{choose("RUN INTERRUPTED", "RUN INTERRUPTED")}</p>
              <h2>{choose("本次评估未能完成", "This evaluation did not complete")}</h2>
              <p>
                {session.error ||
                  choose(
                    "模型调用失败。系统保留了已经产生的记录，没有补写或伪造失败专家的回答。",
                    "A model call failed. Existing records are preserved; missing answers have not been invented.",
                  )}
              </p>
              <div className="button-row">
                <Link to="/" className="btn btn--primary btn--md">
                  <span>{choose("发起新评估", "Start a new evaluation")}</span>
                </Link>
                <Link to="/settings" className="btn btn--secondary btn--md">
                  <span>{choose("检查 Provider 设置", "Check provider settings")}</span>
                </Link>
              </div>
            </div>
          </div>
        ) : null}

        <div className="chamber-grid">
          <div className="chamber-grid__main">
            <CouncilRoundtable
              session={session}
              selectedId={selectedId}
              onSelect={(expertId) => setSelectedId(expertId)}
            />
            {terminal ? (
              <div className="chamber-complete-banner">
                <div className="chamber-complete-banner__seal">
                  {partial ? (
                    <AlertCircle size={24} strokeWidth={1.35} aria-hidden="true" />
                  ) : (
                    <ShieldCheck size={24} strokeWidth={1.35} aria-hidden="true" />
                  )}
                </div>
                <div>
                  <p className="eyebrow">
                    {partial
                      ? choose("部分完成 · 报告可用", "Partial completion · report available")
                      : choose("审议完成", "Deliberation complete")}
                  </p>
                  <h2>
                    {partial
                      ? choose(
                          "部分席位失败；已返回的判断仍被保留，缺口必须被看见。",
                          "Some seats failed. Returned findings are preserved—and the gaps stay visible.",
                        )
                      : choose(
                          "答案不是一个点，而是一张有边界的地图。",
                          "The result is not one point. It is a map with edges.",
                        )}
                  </h2>
                  <p>
                    {partial
                      ? choose(
                          `本次有 ${failed.length || "若干"} 位专家未成功返回；系统不会伪造其回答。请先在报告顶部核对失败与 fallback 记录。`,
                          `${failed.length || "Several"} expert(s) did not return usable output; no answer was fabricated. Check the failed and fallback record at the top of the report.`,
                        )
                      : choose(
                          "阅读匿名质询、偏见审计和保留的少数意见，再决定哪些判断值得继续追查。",
                          "Read the anonymous challenges, bias audit and retained minority views before deciding what deserves further inquiry.",
                        )}
                  </p>
                </div>
                <div className="chamber-complete-banner__actions">
                  <Link to={`/review/${session.id}`} className="btn btn--secondary btn--lg">
                    <span>{choose("进入交叉评审", "Open review")}</span>
                    <ArrowRight size={16} aria-hidden="true" />
                  </Link>
                  <Link to={`/report/${session.id}`} className="btn btn--primary btn--lg">
                    <span>
                      {partial
                        ? choose("阅读部分综合报告", "Read partial report")
                        : choose("阅读综合报告", "Read final report")}
                    </span>
                    <ArrowRight size={16} aria-hidden="true" />
                  </Link>
                </div>
              </div>
            ) : (
              <EventRecord session={session} className="event-record--mobile" />
            )}
          </div>
          <div className="chamber-grid__side">
            <div className="live-progress-card">
              <div className="live-progress-card__row">
                <span className="eyebrow">{choose("总体进度", "Overall progress")}</span>
                <strong>{Math.round(progress)}%</strong>
              </div>
              <div className="progress-track">
                <span style={{ width: `${progress}%` }} />
              </div>
              <dl>
                <div>
                  <dt>{choose("已用时间", "Elapsed")}</dt>
                  <dd>{formatDuration(session.elapsed_ms)}</dd>
                </div>
                <div>
                  <dt>{choose("补充轮次", "Rounds")}</dt>
                  <dd>
                    {session.rounds_completed} / {session.max_rounds}
                  </dd>
                </div>
                <div>
                  <dt>{choose("已完成专家", "Findings")}</dt>
                  <dd>
                    {session.experts.filter((expert) => expert.findings).length} /{" "}
                    {session.experts.length}
                  </dd>
                </div>
              </dl>
            </div>
            <EventRecord session={session} />
          </div>
        </div>

        <InterpretationNote session={session} />
        <SupplementalEvidence session={session} />

        <div className="chamber-footnote">
          <Info size={14} aria-hidden="true" />
          <p>
            {choose(
              "这里展示的是每位专家的公开判断、证据与不确定性，不展示或推断模型的隐藏思维链。",
              "This view exposes each expert's public claims, evidence and uncertainty—not hidden model reasoning.",
            )}
          </p>
          <Link to={`/review/${session.id}`} className="text-link">
            {choose("查看质询记录", "Inspect reviews")}
            <ChevronRight size={13} aria-hidden="true" />
          </Link>
        </div>
      </div>

      <ExpertDrawer expert={selectedExpert} session={session} onClose={closeDrawer} />

      <Modal
        open={panelOpen}
        onClose={() => {
          if (!panelSaving) setPanelOpen(false);
        }}
        eyebrow={choose("专家团队控制", "EXPERT PANEL CONTROL")}
        title={choose("调整会议室中的席位", "Shape the room")}
        width="lg"
        footer={
          <>
            <Button
              variant="ghost"
              disabled={panelSaving}
              onClick={() => {
                setPanelOpen(false);
                navigate(`/review/${session.id}?action=ask_expert`);
              }}
            >
              <UserPlus size={14} aria-hidden="true" />
              {choose("另请一位专家入席", "Invite another expert")}
            </Button>
            <Button
              variant="ghost"
              disabled={panelSaving}
              onClick={() => setPanelOpen(false)}
            >
              {choose("取消", "Cancel")}
            </Button>
            <Button
              variant="primary"
              loading={panelSaving}
              onClick={() => void savePanelChanges()}
            >
              <Save size={14} aria-hidden="true" />
              {choose("保存专家席", "Save panel")}
            </Button>
          </>
        }
      >
        <div className="panel-manager">
          <div className="panel-manager__note">
            <Info size={15} aria-hidden="true" />
            <p>
              {choose(
                "姓名、职责与模型归属会更新到本次档案；主席不可删除，专家总数不得少于三人。若需重新评估修改后的职责，请在保存后使用“重开讨论”或邀请新专家。",
                "Names, remits and model assignments update this record. The Chair cannot be removed and at least three experts must remain. To evaluate changed remits, use Reopen discussion or invite a new expert after saving.",
              )}
            </p>
          </div>
          <div className="panel-manager__list">
            {expertDrafts.map((draft) => {
              const deleted = deletedExpertIds.has(draft.id);
              const protectedChair = draft.archetype === "chair";
              const remainingCount = expertDrafts.length - deletedExpertIds.size;
              return (
                <article
                  className={cx("panel-editor", deleted && "is-deleted")}
                  key={draft.id}
                >
                  <header>
                    <div>
                      <span className="panel-editor__index">
                        {draft.archetype === "chair"
                          ? "CHAIR"
                          : draft.archetype.replaceAll("_", " ").toUpperCase()}
                      </span>
                      <strong>{deleted ? choose("保存后将移除", "Will be removed on save") : draft.name || choose("未命名专家", "Unnamed expert")}</strong>
                    </div>
                    {protectedChair ? (
                      <Badge tone="moss">
                        <ShieldCheck size={11} aria-hidden="true" />
                        {choose("主席受保护", "Chair protected")}
                      </Badge>
                    ) : deleted ? (
                      <Button
                        size="sm"
                        onClick={() => toggleExpertDeletion(draft.id, draft.archetype)}
                      >
                        {choose("恢复席位", "Restore seat")}
                      </Button>
                    ) : (
                      <Button
                        size="sm"
                        variant="danger"
                        disabled={remainingCount <= 3}
                        title={
                          remainingCount <= 3
                            ? choose("至少保留三位专家", "At least three experts must remain")
                            : undefined
                        }
                        onClick={() => toggleExpertDeletion(draft.id, draft.archetype)}
                      >
                        <Trash2 size={13} aria-hidden="true" />
                        {choose("移除", "Remove")}
                      </Button>
                    )}
                  </header>
                  {!deleted ? (
                    <div className="panel-editor__fields">
                      <label className="field">
                        <span className="field-label">{choose("姓名", "Name")}</span>
                        <input
                          className="text-input"
                          value={draft.name}
                          onChange={(event) =>
                            patchExpertDraft(draft.id, { name: event.target.value })
                          }
                          maxLength={100}
                        />
                      </label>
                      <label className="field">
                        <span className="field-label">{choose("专业角色", "Role")}</span>
                        <input
                          className="text-input"
                          value={draft.role}
                          onChange={(event) =>
                            patchExpertDraft(draft.id, { role: event.target.value })
                          }
                          maxLength={120}
                        />
                      </label>
                      <label className="field panel-editor__wide">
                        <span className="field-label">{choose("专长（逗号分隔）", "Expertise (comma separated)")}</span>
                        <input
                          className="text-input"
                          value={draft.expertise}
                          onChange={(event) =>
                            patchExpertDraft(draft.id, { expertise: event.target.value })
                          }
                        />
                      </label>
                      <label className="field panel-editor__wide">
                        <span className="field-label">{choose("评估目标（逗号分隔）", "Objectives (comma separated)")}</span>
                        <input
                          className="text-input"
                          value={draft.objectives}
                          onChange={(event) =>
                            patchExpertDraft(draft.id, { objectives: event.target.value })
                          }
                        />
                      </label>
                      <label className="field">
                        <span className="field-label">{choose("Provider", "Provider")}</span>
                        <select
                          className="select-input"
                          value={draft.assigned_provider}
                          onChange={(event) =>
                            patchExpertDraft(draft.id, {
                              assigned_provider: event.target.value as Expert["assigned_provider"],
                            })
                          }
                        >
                          <option value="demo">Demo</option>
                          <option value="openai">OpenAI</option>
                          <option value="deepseek">DeepSeek</option>
                          <option value="manual">Manual</option>
                        </select>
                      </label>
                      <label className="field">
                        <span className="field-label">{choose("模型标识", "Model label")}</span>
                        <input
                          className="text-input"
                          value={draft.assigned_model}
                          onChange={(event) =>
                            patchExpertDraft(draft.id, { assigned_model: event.target.value })
                          }
                          maxLength={160}
                        />
                      </label>
                    </div>
                  ) : null}
                </article>
              );
            })}
          </div>
          {panelError ? (
            <div className="inline-error" role="alert">
              <AlertCircle size={15} aria-hidden="true" />
              {panelError}
            </div>
          ) : null}
        </div>
      </Modal>
    </div>
  );
}

