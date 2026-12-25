import {
  AlertCircle,
  ArrowRightLeft,
  Clock3,
  FlaskConical,
  Gauge,
  ShieldAlert,
} from "lucide-react";
import { useApp } from "../lib/app-context";
import { formatDate, formatDuration } from "../lib/format";
import { modeLabels } from "../lib/presentation";
import type { EvidenceAnchor, Expert, ExpertModelCall, Session } from "../types";
import { Badge, DemoBadge, cx } from "./ui";

function callFailed(call: ExpertModelCall): boolean {
  return ["failed", "error"].includes(String(call.status).toLowerCase());
}

function callSucceeded(call: ExpertModelCall): boolean {
  return ["complete", "completed", "success", "succeeded"].includes(
    String(call.status).toLowerCase(),
  );
}

export function isFailedExpert(expert: Expert): boolean {
  if (expert.status === "error") return true;
  const calls = expert.model_calls ?? [];
  return calls.some(callFailed) && !calls.some(callSucceeded);
}

export function failedExperts(session: Session): Expert[] {
  return session.experts.filter(isFailedExpert);
}

export function formatFallback(value: unknown): string {
  if (!value) return "";
  if (typeof value === "string") return value;
  if (typeof value === "object") {
    const record = value as Record<string, unknown>;
    const parts = [
      record.provider ?? record.from_provider ?? record.requested_provider,
      record.model ?? record.from_model ?? record.requested_model,
    ].filter(Boolean);
    if (parts.length) return parts.join(" / ");
    return JSON.stringify(value);
  }
  return String(value);
}

export function collectFallbackNotes(session: Session): string[] {
  const notes = new Set<string>();
  const sessionFallback = formatFallback((session as unknown as Record<string, unknown>).fallback_from);
  if (sessionFallback) notes.add(sessionFallback);
  for (const call of session.model_calls ?? []) {
    const callFallback = formatFallback(call.fallback_from);
    if (callFallback) notes.add(callFallback);
  }
  for (const expert of session.experts) {
    const fallback = formatFallback(expert.fallback_from);
    if (fallback) notes.add(fallback);
    for (const call of expert.model_calls ?? []) {
      const callFallback = formatFallback(call.fallback_from);
      if (callFallback) notes.add(callFallback);
    }
  }
  for (const comparison of session.model_comparison ?? []) {
    const fallback = formatFallback(comparison.fallback_from);
    if (fallback) notes.add(fallback);
  }
  const identityMapping = session.identity_reveal?.mapping ?? session.report?.identity_reveal?.mapping;
  if (identityMapping) {
    for (const entry of Object.values(identityMapping)) {
      const fallback = formatFallback(entry?.fallback_from);
      if (fallback) notes.add(fallback);
    }
  }
  return [...notes];
}

export function expertFailureReason(expert: Expert): string {
  const callError =
    expert.model_calls?.map((call) => call.error).find((value): value is string => Boolean(value)) ??
    "";
  return expert.error || callError || "";
}

export function RunProvenanceBanner({
  session,
  className,
}: {
  session: Session;
  className?: string;
}) {
  const { choose, locale } = useApp();
  const failed = failedExperts(session);
  const fallbackNotes = collectFallbackNotes(session);
  const partial = session.status === "partial" || Boolean(session.partial);
  const degraded = Boolean(session.degraded);
  const failedRun = session.status === "failed";
  const manual = session.mode === "manual";

  if (
    !session.is_demo &&
    !manual &&
    !partial &&
    !degraded &&
    !failedRun &&
    !fallbackNotes.length
  ) {
    return null;
  }

  const alert = partial || degraded || failedRun || failed.length > 0;

  return (
    <section
      className={cx(
        "provenance-banner",
        alert && "provenance-banner--alert",
        session.is_demo && "provenance-banner--demo",
        className,
      )}
      aria-label={choose("运行来源与完整性", "Run provenance and integrity")}
      role={alert ? "alert" : "status"}
    >
      <div className="provenance-banner__lead">
        {alert ? (
          <ShieldAlert size={17} aria-hidden="true" />
        ) : (
          <FlaskConical size={17} aria-hidden="true" />
        )}
        <div>
          <p className="eyebrow">
            {choose("来源与完整性 / PROVENANCE", "PROVENANCE & INTEGRITY")}
          </p>
          <div className="provenance-banner__badges">
            {session.is_demo ? (
              <DemoBadge label={choose("DEMO · 模拟结果", "DEMO · SIMULATED RESULT")} />
            ) : null}
            {manual ? (
              <Badge tone="moss">
                {choose("人工材料 · 非模型生成", "Manual material · not model-generated")}
              </Badge>
            ) : null}
            <Badge tone="outline">
              {choose(modeLabels[session.mode].zh, modeLabels[session.mode].en)}
            </Badge>
            {partial ? (
              <Badge tone="danger">
                {choose("部分完成 · 有专家失败", "Partial · expert failure(s)")}
              </Badge>
            ) : null}
            {degraded && !partial ? (
              <Badge tone="ochre">
                {choose("降级结果", "Degraded result")}
              </Badge>
            ) : null}
            {failedRun ? (
              <Badge tone="danger">{choose("运行失败", "Run failed")}</Badge>
            ) : null}
            {session.is_saved ? (
              <Badge tone="moss">{choose("已保存", "Saved")}</Badge>
            ) : (
              <Badge tone="ochre">{choose("仅内存草稿 · 未保存", "In-memory draft · unsaved")}</Badge>
            )}
          </div>
        </div>
      </div>

      {session.degraded_reason ? (
        <p className="provenance-banner__reason">{session.degraded_reason}</p>
      ) : null}

      {failed.length ? (
        <div className="provenance-banner__group provenance-banner__group--failed">
          <strong>
            <AlertCircle size={13} aria-hidden="true" />
            {choose(`失败专家 (${failed.length})`, `Failed experts (${failed.length})`)}
          </strong>
          <ul>
            {failed.map((expert) => (
              <li key={expert.id}>
                <span>
                  {expert.name} · {expert.role}
                </span>
                <small>{expertFailureReason(expert) || "Expert call failed"}</small>
              </li>
            ))}
          </ul>
        </div>
      ) : partial ? (
        <p className="provenance-banner__reason">
          {choose(
            "本次运行被标记为部分完成；部分专家没有返回可用分析，报告只综合已成功返回的内容。",
            "This run is marked partial. Some expert calls did not return usable analysis; the report synthesises only successful outputs.",
          )}
        </p>
      ) : null}

      {fallbackNotes.length ? (
        <div className="provenance-banner__group">
          <strong>
            <ArrowRightLeft size={13} aria-hidden="true" />
            {choose("Fallback 记录", "Fallback record")}
          </strong>
          <div className="provenance-banner__chips">
            {fallbackNotes.map((note) => (
              <code key={note}>{note}</code>
            ))}
          </div>
        </div>
      ) : null}

      {session.stop_record ? (
        <p className="provenance-banner__meta">
          <Clock3 size={12} aria-hidden="true" />
          {choose("停止原因：", "Stop reason: ")}
          {session.stop_record.reason}
          {session.stop_record.terminated_at
            ? ` · ${formatDate(session.stop_record.terminated_at, locale)}`
            : ""}
        </p>
      ) : null}
    </section>
  );
}

function numberValue(value: unknown): string {
  if (typeof value === "number") return value.toLocaleString();
  return value === undefined || value === null ? "—" : String(value);
}

export function RunControlSummary({ session }: { session: Session }) {
  const { choose, locale } = useApp();
  const budget = session.budget;
  const stop = session.stop_record;
  const sessionCalls = session.model_calls ?? [];
  if (!budget && !stop && !sessionCalls.length) return null;

  const limits = budget?.limits ?? budget;
  const used = budget?.used ?? budget;
  const maxCalls = limits?.max_llm_calls ?? budget?.max_llm_calls;
  const usedCalls = used?.llm_calls ?? budget?.llm_calls;
  const maxTokens = limits?.max_total_tokens ?? budget?.max_total_tokens;
  const usedTokens = used?.total_tokens ?? budget?.total_tokens;
  const maxCost = limits?.max_estimated_cost_usd ?? budget?.max_estimated_cost_usd;
  const usedCost = used?.estimated_cost_usd ?? budget?.estimated_cost_usd;
  const maxWall = limits?.max_wall_seconds ?? budget?.max_wall_seconds;
  const usedWall = used?.wall_seconds ?? budget?.wall_seconds;
  const failedCalls = sessionCalls.filter(callFailed).length;
  const fallbackCalls = sessionCalls.filter((call) => Boolean(call.fallback_from)).length;

  return (
    <section className="run-control-summary" aria-label={choose("阶段停止与预算", "Stage stop record and budget")}>
      <div className="run-control-summary__head">
        <Gauge size={16} aria-hidden="true" />
        <div>
          <p className="eyebrow">{choose("运行控制 / RUN CONTROLS", "RUN CONTROLS")}</p>
          <h3>{choose("阶段停止记录与预算", "Stage stop record & budget")}</h3>
        </div>
      </div>
      {stop ? (
        <dl className="run-control-summary__stop">
          <div>
            <dt>{choose("停止原因", "Stop reason")}</dt>
            <dd>{stop.reason}</dd>
          </div>
          {stop.round !== undefined ? (
            <div>
              <dt>{choose("终止轮次", "Round")}</dt>
              <dd>R{stop.round}</dd>
            </div>
          ) : null}
          {stop.duplicate_requests !== undefined ? (
            <div>
              <dt>{choose("重复请求", "Duplicate requests")}</dt>
              <dd>{numberValue(stop.duplicate_requests)}</dd>
            </div>
          ) : null}
          {stop.evidence_gain !== undefined ? (
            <div>
              <dt>{choose("新增证据", "Evidence gain")}</dt>
              <dd>{numberValue(stop.evidence_gain)}</dd>
            </div>
          ) : null}
          {stop.terminated_at ? (
            <div>
              <dt>{choose("终止时间", "Terminated")}</dt>
              <dd>{formatDate(stop.terminated_at, locale)}</dd>
            </div>
          ) : null}
        </dl>
      ) : null}
      {budget ? (
        <dl className="run-control-summary__budget">
          <div>
            <dt>{choose("LLM 调用上限 / 已用", "LLM calls limit / used")}</dt>
            <dd>
              {numberValue(maxCalls)} / {numberValue(usedCalls)}
            </dd>
          </div>
          <div>
            <dt>{choose("Token 预算 / 已用", "Token budget / used")}</dt>
            <dd>
              {numberValue(maxTokens)} / {numberValue(usedTokens)}
            </dd>
          </div>
          <div>
            <dt>{choose("估算成本上限 / 已用", "Estimated cost cap / used")}</dt>
            <dd>
              {maxCost === undefined && usedCost === undefined
                ? "—"
                : `$${numberValue(maxCost)} / $${numberValue(usedCost)}`}
            </dd>
          </div>
          <div>
            <dt>{choose("墙钟时间上限 / 已用", "Wall-clock limit / used")}</dt>
            <dd>
              {maxWall !== undefined && maxWall !== null ? `${numberValue(maxWall)}s` : "—"} /{" "}
              {typeof usedWall === "number" ? formatDuration(usedWall * 1000) : "—"}
            </dd>
          </div>
        </dl>
      ) : null}
      {sessionCalls.length ? (
        <details className="run-control-summary__ledger">
          <summary>
            {choose("模型调用账本", "Model call ledger")}
            <span>
              {sessionCalls.length} calls
              {failedCalls ? ` · ${failedCalls} failed` : ""}
              {fallbackCalls ? ` · ${fallbackCalls} fallback` : ""}
            </span>
          </summary>
          <div className="expert-model-calls">
            {sessionCalls.map((call, index) => (
              <article key={`${call.stage}-${call.actual_model ?? index}-${index}`}>
                <header>
                  <strong>{call.stage}</strong>
                  <Badge tone={callFailed(call) ? "danger" : "moss"}>{call.status}</Badge>
                </header>
                <p>
                  {call.requested_provider ?? "—"} / {call.requested_model ?? "—"}
                  {call.actual_provider || call.actual_model ? (
                    <>
                      {" "}
                      → {call.actual_provider ?? "—"} / {call.actual_model ?? "—"}
                    </>
                  ) : null}
                </p>
                <small>
                  {call.latency_ms !== undefined ? formatDuration(call.latency_ms) : "—"}
                  {call.estimated_cost !== undefined ? ` · $${call.estimated_cost}` : ""}
                  {call.fallback_from
                    ? ` · fallback: ${formatFallback(call.fallback_from)}`
                    : ""}
                </small>
                {call.error ? <em>{call.error}</em> : null}
              </article>
            ))}
          </div>
        </details>
      ) : null}
    </section>
  );
}

export function ExpertProvenance({ expert }: { expert: Expert }) {
  const { choose } = useApp();
  const calls = expert.model_calls ?? [];
  const fallback = formatFallback(expert.fallback_from);
  const requestedProvider = expert.requested_provider ?? expert.assigned_provider;
  const requestedModel = expert.requested_model ?? expert.assigned_model;

  if (
    !fallback &&
    !calls.length &&
    requestedProvider === expert.assigned_provider &&
    requestedModel === expert.assigned_model
  ) {
    return null;
  }

  return (
    <section className="expert-provenance">
      <h3>{choose("调用与 fallback 记录", "Call & fallback record")}</h3>
      <dl>
        <div>
          <dt>{choose("请求模型", "Requested model")}</dt>
          <dd>
            {requestedProvider} / {requestedModel}
          </dd>
        </div>
        <div>
          <dt>{choose("实际分配", "Assigned model")}</dt>
          <dd>
            {expert.assigned_provider} / {expert.assigned_model}
          </dd>
        </div>
        {fallback ? (
          <div>
            <dt>{choose("Fallback from", "Fallback from")}</dt>
            <dd>{fallback}</dd>
          </div>
        ) : null}
      </dl>
      {calls.length ? (
        <div className="expert-model-calls">
          {calls.map((call, index) => (
            <article key={`${call.stage}-${call.actual_model ?? index}-${index}`}>
              <header>
                <strong>{call.stage}</strong>
                <Badge tone={callFailed(call) ? "danger" : "moss"}>{call.status}</Badge>
              </header>
              <p>
                {call.requested_provider ?? requestedProvider} /{" "}
                {call.requested_model ?? requestedModel}
                {call.actual_provider || call.actual_model ? (
                  <>
                    {" "}
                    → {call.actual_provider ?? requestedProvider} /{" "}
                    {call.actual_model ?? requestedModel}
                  </>
                ) : null}
              </p>
              <small>
                {call.latency_ms !== undefined ? formatDuration(call.latency_ms) : "—"}
                {call.estimated_cost !== undefined ? ` · $${call.estimated_cost}` : ""}
                {call.fallback_from ? ` · fallback: ${formatFallback(call.fallback_from)}` : ""}
              </small>
              {call.error ? <em>{call.error}</em> : null}
            </article>
          ))}
        </div>
      ) : null}
    </section>
  );
}

export function EvidenceAnchorView({ anchor }: { anchor?: EvidenceAnchor | null }) {
  if (!anchor) return null;
  return (
    <small className="evidence-anchor">
      <strong>Anchor:</strong> {anchor.source_type} · {anchor.source_id}
      {anchor.locator ? ` · ${anchor.locator}` : ""}
    </small>
  );
}
