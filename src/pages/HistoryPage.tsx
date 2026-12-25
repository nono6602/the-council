import {
  Archive,
  ArrowRight,
  Check,
  Clock3,
  FileText,
  Pencil,
  Search,
  Trash2,
  Users,
  X,
} from "lucide-react";
import { useEffect, useMemo, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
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
import { formatDate } from "../lib/format";
import { modeLabels, personalisationLabels } from "../lib/presentation";
import type { SessionSummary } from "../types";

type HistoryFilter = "all" | "demo" | "live" | "manual";

export function HistoryPage() {
  const { choose, locale, toast } = useApp();
  const navigate = useNavigate();
  const [items, setItems] = useState<SessionSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [query, setQuery] = useState("");
  const [filter, setFilter] = useState<HistoryFilter>("all");
  const [editingId, setEditingId] = useState<string | null>(null);
  const [draftTitle, setDraftTitle] = useState("");
  const [savingId, setSavingId] = useState<string | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<SessionSummary | null>(null);
  const [deleting, setDeleting] = useState(false);
  const [clearAllOpen, setClearAllOpen] = useState(false);
  const [clearing, setClearing] = useState(false);
  const [reloadKey, setReloadKey] = useState(0);
  const renameLockRef = useRef(false);
  const deleteLockRef = useRef(false);
  const clearLockRef = useRef(false);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError("");
    api
      .getSessions()
      .then((response) => {
        if (!cancelled) {
          setItems(response.items.filter((entry) => entry.is_saved !== false));
        }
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

  const filtered = useMemo(() => {
    const needle = query.trim().toLowerCase();
    return items.filter((item) => {
      const matchesQuery =
        !needle ||
        item.title.toLowerCase().includes(needle) ||
        item.question.toLowerCase().includes(needle) ||
        (item.domain ?? "").toLowerCase().includes(needle);
      const matchesFilter =
        filter === "all" ||
        (filter === "demo" && item.mode === "demo") ||
        (filter === "manual" && item.mode === "manual") ||
        (filter === "live" && (item.mode === "single_model" || item.mode === "multi_model"));
      return matchesQuery && matchesFilter;
    });
  }, [items, query, filter]);

  const counts = useMemo(
    () => ({
      all: items.length,
      demo: items.filter((item) => item.mode === "demo").length,
      live: items.filter(
        (item) => item.mode === "single_model" || item.mode === "multi_model",
      ).length,
      manual: items.filter((item) => item.mode === "manual").length,
    }),
    [items],
  );

  function startRename(item: SessionSummary) {
    setEditingId(item.id);
    setDraftTitle(item.title);
  }

  async function saveRename(item: SessionSummary) {
    if (renameLockRef.current) return;
    const clean = draftTitle.trim();
    if (!clean) {
      toast(choose("标题不能为空。", "Title cannot be empty."), "error");
      return;
    }
    if (clean === item.title) {
      setEditingId(null);
      return;
    }
    renameLockRef.current = true;
    setSavingId(item.id);
    try {
      const updated = await api.updateSession(item.id, { title: clean });
      setItems((current) =>
        current.map((entry) =>
          entry.id === item.id ? { ...entry, title: updated.title } : entry,
        ),
      );
      setEditingId(null);
      toast(choose("记录已重命名。", "Record renamed."), "success");
    } catch (caught) {
      toast(errorMessage(caught), "error");
    } finally {
      renameLockRef.current = false;
      setSavingId(null);
    }
  }

  async function confirmDelete() {
    if (!deleteTarget || deleteLockRef.current) return;
    deleteLockRef.current = true;
    setDeleting(true);
    try {
      await api.deleteSession(deleteTarget.id);
      setItems((current) => current.filter((item) => item.id !== deleteTarget.id));
      toast(choose("本地记录已删除。", "Local record deleted."), "success");
      setDeleteTarget(null);
    } catch (caught) {
      toast(errorMessage(caught), "error");
    } finally {
      deleteLockRef.current = false;
      setDeleting(false);
    }
  }

  async function confirmClearAll() {
    if (clearLockRef.current) return;
    clearLockRef.current = true;
    setClearing(true);
    try {
      await api.clearSessions();
      setItems([]);
      setClearAllOpen(false);
      toast(choose("全部已保存历史已清空。", "All saved history cleared."), "success");
    } catch (caught) {
      toast(errorMessage(caught), "error");
    } finally {
      clearLockRef.current = false;
      setClearing(false);
    }
  }

  function openRecord(item: SessionSummary) {
    if (item.status === "complete" || item.status === "partial") navigate(`/report/${item.id}`);
    else navigate(`/chamber/${item.id}`);
  }

  if (loading && !items.length) {
    return <PageLoader label={choose("正在翻阅研究档案…", "Opening the research archive…")} />;
  }
  if (error) {
    return (
      <ErrorState
        title={choose("暂时无法读取档案", "The archive is unavailable")}
        message={error}
        retry={() => setReloadKey((value) => value + 1)}
      />
    );
  }

  return (
    <div className="history-page">
      <div className="editorial-container history-shell">
        <header className="page-hero">
          <div>
            <div className="page-hero__index">
              <span>ARCHIVE</span>
              <i />
              <p className="eyebrow">{choose("研究档案 / SESSION HISTORY", "SESSION HISTORY")}</p>
            </div>
            <h1>
              {choose("每一次判断，", "Every judgement,")}
              <br />
              <em>{choose("都留下来路。", "keeps its provenance.")}</em>
            </h1>
          </div>
          <div className="page-hero__aside">
            <p>
              {choose(
                "这里只显示在运行中明确点击“保存本次运行”的记录。未保存草稿不会进入历史；已保存记录位于本机 SQLite，主题与语言则保存在浏览器 localStorage。",
                "Only runs explicitly saved with “Save this run” appear here. Unsaved drafts never enter History; saved records live in local SQLite, while theme and language use browser localStorage.",
              )}
            </p>
            <Link to="/" className="btn btn--primary btn--lg">
              <span>{choose("新建议题", "New inquiry")}</span>
              <ArrowRight size={15} aria-hidden="true" />
            </Link>
          </div>
        </header>

        {items.length === 0 ? (
          <EmptyState
            icon={<Archive size={22} aria-hidden="true" />}
            title={choose("档案还是空的", "The archive is empty")}
            description={choose(
              "未保存的运行不会出现在这里。从一份 Demo 开始，完成评估后在会议室点击“保存本次运行”。",
              "Unsaved runs do not appear here. Start a Demo, finish the evaluation, then choose “Save this run” in the chamber.",
            )}
            action={
              <Link to="/" className="btn btn--primary btn--md">
                <span>{choose("召开第一场议会", "Convene the first council")}</span>
                <ArrowRight size={16} aria-hidden="true" />
              </Link>
            }
          />
        ) : (
          <>
            <div className="history-toolbar">
              <label className="history-search">
                <Search size={16} aria-hidden="true" />
                <span className="sr-only">{choose("搜索档案", "Search archive")}</span>
                <input
                  value={query}
                  onChange={(event) => setQuery(event.target.value)}
                  placeholder={choose("搜索问题、标题或领域…", "Search questions, titles or domains…")}
                />
                {query ? (
                  <button
                    type="button"
                    onClick={() => setQuery("")}
                    aria-label={choose("清除搜索", "Clear search")}
                  >
                    <X size={14} aria-hidden="true" />
                  </button>
                ) : null}
              </label>
              <div
                className="history-filters"
                role="group"
                aria-label={choose("筛选记录", "Filter records")}
              >
                {(
                  [
                    ["all", "全部", "All"],
                    ["demo", "Demo", "Demo"],
                    ["live", "真实模型", "Live models"],
                    ["manual", "人工比较", "Manual"],
                  ] as const
                ).map(([key, zh, en]) => (
                  <button
                    type="button"
                    key={key}
                    aria-pressed={filter === key}
                    className={cx(filter === key && "is-active")}
                    onClick={() => setFilter(key)}
                  >
                    {choose(zh, en)}
                    <span>{counts[key]}</span>
                  </button>
                ))}
              </div>
            </div>

            <div className="history-summary">
              <span>
                {choose(
                  `显示 ${filtered.length} / ${items.length} 份记录`,
                  `Showing ${filtered.length} of ${items.length} records`,
                )}
              </span>
              <div className="history-summary__right">
                <span>{choose("仅显示已保存记录 · 按最近更新排序", "Saved records only · latest update first")}</span>
                <button
                  type="button"
                  className="history-clear-all"
                  onClick={() => setClearAllOpen(true)}
                  disabled={!items.length}
                >
                  <Trash2 size={13} aria-hidden="true" />
                  {choose("清空全部历史", "Clear all history")}
                </button>
              </div>
            </div>

            {filtered.length === 0 ? (
              <EmptyState
                icon={<Search size={21} aria-hidden="true" />}
                title={choose("没有匹配的记录", "No matching records")}
                description={choose(
                  "尝试清除搜索词或切换档案类型。",
                  "Clear the search or try another record type.",
                )}
                action={
                  <Button
                    onClick={() => {
                      setQuery("");
                      setFilter("all");
                    }}
                  >
                    {choose("清除筛选", "Clear filters")}
                  </Button>
                }
              />
            ) : (
              <div className="history-list">
                {filtered.map((item, index) => (
                  <article
                    key={item.id}
                    className={cx("history-row", `history-row--${item.status}`)}
                  >
                    <div className="history-row__number">
                      {String(index + 1).padStart(2, "0")}
                    </div>
                    <div className="history-row__main">
                      <div className="history-row__tags">
                        {item.is_demo ? <DemoBadge label="DEMO" /> : null}
                        <Badge tone={item.is_demo ? "outline" : "moss"}>
                          {choose(modeLabels[item.mode].zh, modeLabels[item.mode].en)}
                        </Badge>
                        <Badge tone="moss">
                          <Check size={10} aria-hidden="true" />
                          {choose("已保存", "Saved")}
                        </Badge>
                        {item.status === "running" || item.status === "queued" ? (
                          <Badge tone="ochre">
                            {choose("进行中", "In progress")}
                          </Badge>
                        ) : item.status === "failed" ? (
                          <Badge tone="danger">
                            {choose("未完成", "Incomplete")}
                          </Badge>
                        ) : item.status === "partial" ? (
                          <Badge tone="danger">
                            {choose("部分完成", "Partial")}
                          </Badge>
                        ) : null}
                        {item.fallback_from || item.degraded ? (
                          <Badge tone="ochre">
                            {choose("含 fallback / 降级", "Fallback / degraded")}
                          </Badge>
                        ) : null}
                      </div>
                      {editingId === item.id ? (
                        <form
                          className="history-rename"
                          onSubmit={(event) => {
                            event.preventDefault();
                            void saveRename(item);
                          }}
                        >
                          <input
                            className="text-input"
                            value={draftTitle}
                            onChange={(event) => setDraftTitle(event.target.value)}
                            maxLength={120}
                            autoFocus
                            aria-label={choose("记录标题", "Record title")}
                          />
                          <button
                            type="submit"
                            className="icon-btn"
                            disabled={savingId === item.id}
                            aria-label={choose("保存标题", "Save title")}
                          >
                            <Check size={16} aria-hidden="true" />
                          </button>
                          <button
                            type="button"
                            className="icon-btn"
                            onClick={() => setEditingId(null)}
                            aria-label={choose("取消重命名", "Cancel rename")}
                          >
                            <X size={16} aria-hidden="true" />
                          </button>
                        </form>
                      ) : (
                        <button
                          type="button"
                          className="history-row__title"
                          onClick={() => openRecord(item)}
                        >
                          {item.title}
                        </button>
                      )}
                      <p className="history-row__question">{item.question}</p>
                      <div className="history-row__meta">
                        <span>
                          <Clock3 size={12} aria-hidden="true" />
                          {choose("保存于 ", "Saved ")}
                          {formatDate(item.saved_at ?? item.updated_at, locale)}
                        </span>
                        <span>
                          <Users size={12} aria-hidden="true" />
                          {item.expert_count} {choose("位专家", "voices")}
                        </span>
                        <span>
                          <FileText size={12} aria-hidden="true" />
                          {item.disagreement_count} {choose("处分歧", "tensions")}
                        </span>
                        <span>
                          {choose(
                            personalisationLabels[item.personalization_mode].zh,
                            personalisationLabels[item.personalization_mode].en,
                          )}
                        {item.status === "partial"
                          ? choose(" · 部分专家失败", " · some experts failed")
                          : ""}
                        </span>
                        {item.domain ? <span>{item.domain}</span> : null}
                      </div>
                    </div>
                    <div className="history-row__actions">
                      <button
                        type="button"
                        className="history-action"
                        onClick={() => openRecord(item)}
                      >
                        <span>
                          {item.status === "complete"
                            ? choose("打开报告", "Open report")
                            : item.status === "partial"
                              ? choose("打开部分报告", "Open partial report")
                            : choose("查看进程", "Open record")}
                        </span>
                        <ArrowRight size={15} aria-hidden="true" />
                      </button>
                      <div className="history-row__icon-actions">
                        <button
                          type="button"
                          className="icon-btn"
                          onClick={() => startRename(item)}
                          aria-label={choose(`重命名：${item.title}`, `Rename: ${item.title}`)}
                          title={choose("重命名", "Rename")}
                        >
                          <Pencil size={14} aria-hidden="true" />
                        </button>
                        <button
                          type="button"
                          className="icon-btn history-delete"
                          onClick={() => setDeleteTarget(item)}
                          aria-label={choose(`删除：${item.title}`, `Delete: ${item.title}`)}
                          title={choose("删除", "Delete")}
                        >
                          <Trash2 size={14} aria-hidden="true" />
                        </button>
                      </div>
                    </div>
                  </article>
                ))}
              </div>
            )}
          </>
        )}
      </div>

      <Modal
        open={deleteTarget !== null}
        onClose={() => {
          if (!deleting) setDeleteTarget(null);
        }}
        eyebrow={choose("删除本地记录", "DELETE LOCAL RECORD")}
        title={choose("永久删除这次评估？", "Delete this evaluation permanently?")}
        width="sm"
        footer={
          <>
            <Button variant="ghost" disabled={deleting} onClick={() => setDeleteTarget(null)}>
              {choose("保留记录", "Keep record")}
            </Button>
            <Button variant="danger" loading={deleting} onClick={() => void confirmDelete()}>
              {choose("确认删除", "Delete permanently")}
            </Button>
          </>
        }
      >
        <div className="delete-confirm">
          <p>
            {choose("你将删除：", "You are about to delete:")}
            <strong>“{deleteTarget?.title}”</strong>
          </p>
          <p>
            {choose(
              "该记录中的原始专家回答、评审关系、报告与后续质询都会从此设备移除，且无法撤销。",
              "Original expert responses, review relations, report and follow-ups will be removed from this device. This cannot be undone.",
            )}
          </p>
        </div>
      </Modal>

      <Modal
        open={clearAllOpen}
        onClose={() => {
          if (!clearing) setClearAllOpen(false);
        }}
        eyebrow={choose("清空全部历史", "CLEAR ALL HISTORY")}
        title={choose("清空全部已保存记录？", "Clear every saved evaluation?")}
        width="sm"
        footer={
          <>
            <Button
              variant="ghost"
              disabled={clearing}
              onClick={() => setClearAllOpen(false)}
            >
              {choose("保留全部", "Keep everything")}
            </Button>
            <Button variant="danger" loading={clearing} onClick={() => void confirmClearAll()}>
              {choose(`清空 ${items.length} 份记录`, `Clear ${items.length} record${items.length === 1 ? "" : "s"}`)}
            </Button>
          </>
        }
      >
        <div className="delete-confirm">
          <p>
            {choose(
              `这将永久删除本机 SQLite 中全部 ${items.length} 份已保存评估。`,
              `This permanently deletes all ${items.length} saved evaluations from local SQLite.`,
            )}
          </p>
          <p>
            {choose(
              "包含专家原始回答、报告、人工评分与后续追问，且无法撤销。浏览器中的主题和语言偏好不会被清除。",
              "Expert responses, reports, human ratings and follow-ups will be removed without undo. Browser theme and language preferences are not touched.",
            )}
          </p>
        </div>
      </Modal>
    </div>
  );
}

