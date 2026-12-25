import { ArrowLeft, Check, Clock3, Download, Save } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { api, errorMessage } from "../lib/api";
import { useApp } from "../lib/app-context";
import { formatDate } from "../lib/format";
import { modeLabels, personalisationLabels } from "../lib/presentation";
import type { Session } from "../types";
import { Badge, DemoBadge, cx } from "./ui";

export type SessionTab = "chamber" | "review" | "report";

export function SessionHeader({
  session,
  active,
  onSessionUpdate,
}: {
  session: Session;
  active: SessionTab;
  onSessionUpdate?: (session: Session) => void;
}) {
  const { choose, locale, toast } = useApp();
  const [saving, setSaving] = useState(false);
  const [saveError, setSaveError] = useState("");
  const saveLockRef = useRef(false);
  const exportLockRef = useRef(false);
  const saved = Boolean(session.is_saved);

  useEffect(() => {
    setSaveError("");
  }, [session.id, session.is_saved]);

  async function saveRun() {
    if (saveLockRef.current || saved) return;
    saveLockRef.current = true;
    setSaving(true);
    setSaveError("");
    try {
      const updated = await api.saveSession(session.id, session);
      onSessionUpdate?.(updated);
      toast(
        choose("本次运行已显式保存到本地档案。", "This run is saved to the local archive."),
        "success",
      );
    } catch (error) {
      const message = errorMessage(error);
      setSaveError(message);
      toast(message, "error");
    } finally {
      saveLockRef.current = false;
      setSaving(false);
    }
  }

  async function exportMarkdown() {
    if (exportLockRef.current) return;
    exportLockRef.current = true;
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
    } catch (error) {
      toast(errorMessage(error), "error");
    } finally {
      exportLockRef.current = false;
    }
  }

  return (
    <header className="session-header">
      <div className="editorial-container">
        <div className="session-header__top">
          <div className="session-header__top-left">
            <Link to="/" className="session-back">
              <ArrowLeft size={13} aria-hidden="true" />
              {choose("新议题", "New inquiry")}
            </Link>
            <span className="session-header__divider" aria-hidden="true" />
            <div className="session-save-control">
              <span className={`session-save-state ${saved ? "is-saved" : "is-unsaved"}`}>
                {saved ? <Check size={12} aria-hidden="true" /> : null}
                {saved
                  ? choose(
                      session.saved_at
                        ? `已保存 · ${formatDate(session.saved_at, locale)}`
                        : "已保存到本地档案",
                      session.saved_at
                        ? `Saved · ${formatDate(session.saved_at, locale)}`
                        : "Saved to local archive",
                    )
                  : choose("未保存草稿 · 仅本次运行", "Unsaved draft · this run only")}
              </span>
              <button
                type="button"
                className="session-save-btn"
                onClick={() => void saveRun()}
                disabled={saving || saved}
                aria-busy={saving}
                title={
                  saved
                    ? choose("本次运行已保存。", "This run is already saved.")
                    : choose("保存后才会出现在历史档案中。", "Only saved runs appear in History.")
                }
              >
                <Save size={12} aria-hidden="true" />
                {saving
                  ? choose("保存中…", "Saving…")
                  : saved
                    ? choose("已保存", "Saved")
                    : choose("保存本次运行", "Save this run")}
              </button>
            </div>
            {saveError ? (
              <span className="session-save-error" role="alert">
                {saveError}
              </span>
            ) : null}
          </div>
          <div className="session-header__meta">
            {session.is_demo ? (
              <DemoBadge label={choose("DEMO · 模拟演示", "DEMO · SIMULATED")} />
            ) : null}
            <Badge tone="outline">{choose(modeLabels[session.mode].zh, modeLabels[session.mode].en)}</Badge>
            <Badge tone="neutral">
              {choose(
                personalisationLabels[session.personalization_mode].zh,
                personalisationLabels[session.personalization_mode].en,
              )}
            </Badge>
          </div>
        </div>
        <div className="session-header__main">
          <div className="session-header__title">
            <p className="eyebrow">
              {choose("议会记录", "Council record")} · {session.id.slice(0, 8).toUpperCase()}
            </p>
            <h1>{session.title}</h1>
            <div className="session-header__submeta">
              <span>
                <Clock3 size={12} aria-hidden="true" />
                {formatDate(session.created_at, locale)}
              </span>
              <span>{session.provider_summary}</span>
              <span>
                {session.experts.length} {choose("位专家", "voices")}
              </span>
            </div>
          </div>
          <nav
            className="session-tabs"
            aria-label={choose("议会页面", "Council views")}
          >
            {(
              [
                { id: "chamber", to: `/chamber/${session.id}`, zh: "会议室", en: "Chamber", num: "01" },
                { id: "review", to: `/review/${session.id}`, zh: "交叉评审", en: "Review", num: "02" },
                { id: "report", to: `/report/${session.id}`, zh: "综合报告", en: "Report", num: "03" },
              ] as const
            ).map((tab) => (
              <Link
                key={tab.id}
                to={tab.to}
                className={cx("session-tab", active === tab.id && "is-active")}
              >
                <span>{tab.num}</span>
                {choose(tab.zh, tab.en)}
              </Link>
            ))}
            {(session.status === "complete" || session.status === "partial") &&
            session.report ? (
              <button
                type="button"
                className="session-tab session-tab--export"
                onClick={() => void exportMarkdown()}
                title={choose("导出 Markdown", "Export Markdown")}
              >
                <Download size={13} aria-hidden="true" />
                <span className="sr-only sm:not-sr-only">MD</span>
              </button>
            ) : null}
          </nav>
        </div>
      </div>
    </header>
  );
}

