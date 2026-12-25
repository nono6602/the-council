import {
  ArrowRight,
  Check,
  Eye,
  EyeOff,
  Info,
  LockKeyhole,
  Plus,
  RotateCcw,
  Save,
  ShieldCheck,
  SlidersHorizontal,
  Trash2,
  UserRoundCog,
  X,
} from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import {
  Badge,
  Button,
  ErrorState,
  Modal,
  PageLoader,
  cx,
} from "../components/ui";
import { api, errorMessage } from "../lib/api";
import { useApp } from "../lib/app-context";
import type {
  PersonalizationMode,
  PersonalizationProfile,
} from "../types";

const modeCards: Array<{
  id: PersonalizationMode;
  number: string;
  titleZh: string;
  titleEn: string;
  descZh: string;
  descEn: string;
  icon: React.ReactNode;
}> = [
  {
    id: "objective_first",
    number: "01",
    titleZh: "先客观，后排序",
    titleEn: "Objective first",
    descZh: "盲评阶段完全隔离个人资料。仅当本次运行另行勾选附加背景，才在完整选项集形成后按偏好排序并解释变化。",
    descEn: "Personal data is isolated during blind review. Only when attached explicitly for this run are preferences used after the full option set exists.",
    icon: <SlidersHorizontal size={18} aria-hidden="true" />,
  },
  {
    id: "zero_context",
    number: "02",
    titleZh: "零背景",
    titleEn: "Zero context",
    descZh: "只使用你当下输入的问题与统一评价标准，完全忽略已保存的个人资料。",
    descEn: "Use only the question and shared criteria from this run. Every saved personal field is ignored.",
    icon: <EyeOff size={18} aria-hidden="true" />,
  },
  {
    id: "personalised",
    number: "03",
    titleZh: "授权个性化",
    titleEn: "Personalised",
    descZh: "只有在你保存授权并为某次运行手动打开“附加已保存背景”后，才将选定资料交给专家。",
    descEn: "When you also switch on per-run attachment, selected preferences, background, constraints and priorities enter the assessment.",
    icon: <UserRoundCog size={18} aria-hidden="true" />,
  },
  {
    id: "challenge_me",
    number: "04",
    titleZh: "挑战我的观点",
    titleEn: "Challenge me",
    descZh: "把你的既有立场作为挑战对象，主动寻找反例、替代解释与认知盲区。",
    descEn: "When explicitly attached for a run, your stance becomes a target for counterexamples, alternatives and blind spots.",
    icon: <ShieldCheck size={18} aria-hidden="true" />,
  },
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

interface TagFieldProps {
  label: string;
  hint: string;
  placeholder: string;
  values: string[];
  onChange: (values: string[]) => void;
  suggestions?: string[];
  tone?: "neutral" | "moss" | "burgundy" | "ochre";
}

function TagField({
  label,
  hint,
  placeholder,
  values,
  onChange,
  suggestions,
  tone = "neutral",
}: TagFieldProps) {
  const { choose } = useApp();
  const [draft, setDraft] = useState("");

  function add(raw: string) {
    const clean = raw.trim().replace(/[，,]$/, "");
    if (!clean) return;
    if (!values.includes(clean)) onChange([...values, clean]);
    setDraft("");
  }

  return (
    <div className="tag-field">
      <div className="tag-field__head">
        <div>
          <label>{label}</label>
          <p>{hint}</p>
        </div>
        <span>{values.length}</span>
      </div>
      <div className={cx("tag-input-shell", `tag-input-shell--${tone}`)}>
        {values.map((value) => (
          <span className="tag-chip" key={value}>
            {value}
            <button
              type="button"
              onClick={() => onChange(values.filter((entry) => entry !== value))}
              aria-label={choose(`移除 ${value}`, `Remove ${value}`)}
            >
              <X size={11} aria-hidden="true" />
            </button>
          </span>
        ))}
        <input
          value={draft}
          onChange={(event) => {
            const next = event.target.value;
            if (next.endsWith(",") || next.endsWith("，")) add(next);
            else setDraft(next);
          }}
          onKeyDown={(event) => {
            if (event.key === "Enter") {
              event.preventDefault();
              add(draft);
            } else if (event.key === "Backspace" && !draft && values.length) {
              onChange(values.slice(0, -1));
            }
          }}
          onBlur={() => {
            if (draft.trim()) add(draft);
          }}
          placeholder={values.length ? choose("继续添加…", "Add another…") : placeholder}
          aria-label={label}
        />
      </div>
      {suggestions?.length ? (
        <div className="tag-suggestions">
          <span>{choose("快速添加", "Quick add")}</span>
          {suggestions
            .filter((item) => !values.includes(item))
            .map((item) => (
              <button
                type="button"
                key={item}
                onClick={() => add(item)}
              >
                <Plus size={10} aria-hidden="true" />
                {item}
              </button>
            ))}
        </div>
      ) : null}
    </div>
  );
}

function ContextManifest({ mode, consent }: { mode: PersonalizationMode; consent: boolean }) {
  const { choose } = useApp();
  const rows: Array<{
    stageZh: string;
    stageEn: string;
    givenZh: string;
    givenEn: string;
    withheldZh: string;
    withheldEn: string;
  }> =
    mode === "objective_first"
      ? [
          {
            stageZh: "问题诠释与组建团队",
            stageEn: "Interpretation & assembly",
            givenZh: "当前问题；本次模式；评价目标",
            givenEn: "Current question; selected mode; evaluation goals",
            withheldZh: "所有已保存个人资料",
            withheldEn: "All saved personal fields",
          },
          {
            stageZh: "独立盲评与交叉质询",
            stageEn: "Blind review & cross-review",
            givenZh: "当前问题；统一评价标准；匿名回答",
            givenEn: "Current question; shared criteria; anonymised answers",
            withheldZh: "偏好、背景、约束、历史立场；其他专家身份",
            withheldEn: "Preferences, background, constraints, stance; peer identities",
          },
          {
            stageZh: "个性排序层（最后）",
            stageEn: "Personal ranking layer (last)",
            givenZh: consent
              ? "仅当本次运行勾选附加：偏好与优先级；完整初始选项集"
              : "无个人资料（全局保存许可关闭）",
            givenEn: consent
              ? "Only when attached for this run: preferences & priorities; complete option set"
              : "No personal fields (saved-context permission is off)",
            withheldZh: "不允许删除选项；不得改写原始专家判断",
            withheldEn: "No option deletion; original findings remain unchanged",
          },
        ]
      : mode === "zero_context"
        ? [
            {
              stageZh: "全部阶段",
              stageEn: "Every stage",
              givenZh: "当前问题、评价标准与本次新增信息",
              givenEn: "Current question, criteria and information added in this run",
              withheldZh: "全部保存的个人资料与历史评估",
              withheldEn: "All saved personal fields and report history",
            },
          ]
        : mode === "personalised"
          ? [
              {
                stageZh: "独立盲评",
                stageEn: "Blind review",
                givenZh: consent
                  ? "仅当本次运行勾选附加：当前问题；偏好、背景、硬约束、优先级"
                  : "当前问题与标准（全局保存许可关闭）",
                givenEn: consent
                  ? "Only when attached for this run: question; preferences, background, constraints, priorities"
                  : "Question and criteria only (saved-context permission is off)",
                withheldZh: "未保存的聊天历史；其他专家回答与身份",
                withheldEn: "Unsaved chat history; peer answers and identities",
              },
              {
                stageZh: "匿名交叉质询",
                stageEn: "Cross-review",
                givenZh: "匿名回答；当前问题与标准；授权个性化排序线索",
                givenEn: "Anonymised answers; question and criteria; authorised ranking context",
                withheldZh: "模型品牌；专家真实身份；未授权资料",
                withheldEn: "Model brands; expert identities; unauthorised fields",
              },
            ]
          : [
              {
                stageZh: "独立盲评",
                stageEn: "Blind review",
                givenZh: consent
                  ? "仅当本次运行勾选附加：当前问题；既有立场与授权背景"
                  : "当前问题与标准（未读取立场）",
                givenEn: consent
                  ? "Only when attached for this run: question; stance and authorised background"
                  : "Question and criteria only (stance withheld)",
                withheldZh: "为了制造冲突而编造的反例；其他专家回答",
                withheldEn: "Invented counterexamples; peer answers",
              },
              {
                stageZh: "交叉质询与综合",
                stageEn: "Cross-review & synthesis",
                givenZh: "主动挑战与反方视角；保留被证据支持的立场",
                givenEn: "Active challenge and dissenting perspectives; evidence-grounded positions",
                withheldZh: "把偏好当正确答案的目标；模型品牌在评审阶段被遮蔽",
                withheldEn: "Treating preference as the correct answer; model brands while reviewing",
              },
            ];
  return (
    <div className="context-manifest">
      {rows.map((row) => (
        <div className="context-manifest__row" key={row.stageEn}>
          <h4>{choose(row.stageZh, row.stageEn)}</h4>
          <div>
            <span className="manifest-label manifest-label--given">
              <Eye size={12} aria-hidden="true" />
              {choose("会获得", "Receives")}
            </span>
            <p>{choose(row.givenZh, row.givenEn)}</p>
          </div>
          <div>
            <span className="manifest-label manifest-label--withheld">
              <LockKeyhole size={12} aria-hidden="true" />
              {choose("不会获得", "Withheld")}
            </span>
            <p>{choose(row.withheldZh, row.withheldEn)}</p>
          </div>
        </div>
      ))}
    </div>
  );
}

export function PreferencesPage() {
  const { choose, toast } = useApp();
  const [profile, setProfile] = useState<PersonalizationProfile>(emptyProfile);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);
  const [dirty, setDirty] = useState(false);
  const [clearOpen, setClearOpen] = useState(false);
  const [reloadKey, setReloadKey] = useState(0);
  const saveLockRef = useRef(false);
  const clearLockRef = useRef(false);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError("");
    api
      .getPreferences()
      .then((response) => {
        if (!cancelled) {
          setProfile(response);
          setDirty(false);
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

  useEffect(() => {
    if (!dirty) return;
    const handleBeforeUnload = (event: BeforeUnloadEvent) => {
      event.preventDefault();
      event.returnValue = "";
    };
    window.addEventListener("beforeunload", handleBeforeUnload);
    return () => window.removeEventListener("beforeunload", handleBeforeUnload);
  }, [dirty]);

  function patch(update: Partial<PersonalizationProfile>) {
    setProfile((current) => ({ ...current, ...update }));
    setDirty(true);
  }

  async function save() {
    if (saveLockRef.current || clearLockRef.current) return;
    saveLockRef.current = true;
    setSaving(true);
    try {
      const { updated_at: _ignored, ...payload } = profile;
      void _ignored;
      const updated = await api.updatePreferences(payload);
      setProfile(updated);
      setDirty(false);
      toast(choose("个性化控制已保存。", "Personalisation controls saved."), "success");
    } catch (caught) {
      toast(errorMessage(caught), "error");
    } finally {
      saveLockRef.current = false;
      setSaving(false);
    }
  }

  async function clearProfile() {
    if (saveLockRef.current || clearLockRef.current) return;
    clearLockRef.current = true;
    setSaving(true);
    try {
      const cleaned = {
        ...emptyProfile,
        mode: profile.mode,
      };
      const { updated_at: _ignored, ...payload } = cleaned;
      void _ignored;
      const updated = await api.updatePreferences(payload);
      setProfile(updated);
      setDirty(false);
      setClearOpen(false);
      toast(choose("已清空保存的个人资料。", "Saved personal fields cleared."), "success");
    } catch (caught) {
      toast(errorMessage(caught), "error");
    } finally {
      clearLockRef.current = false;
      setSaving(false);
    }
  }

  if (loading) {
    return <PageLoader label={choose("正在读取背景控制规则…", "Loading context controls…")} />;
  }
  if (error) {
    return (
      <ErrorState
        title={choose("无法读取个性化设置", "Preferences are unavailable")}
        message={error}
        retry={() => setReloadKey((value) => value + 1)}
      />
    );
  }

  const selectedMode = modeCards.find((item) => item.id === profile.mode) ?? modeCards[0];
  const totalFields =
    profile.preferences.length +
    profile.background.length +
    profile.hard_constraints.length +
    profile.priorities.length +
    (profile.current_stance.trim() ? 1 : 0);

  return (
    <div className="preferences-page">
      <div className="editorial-container preferences-shell">
        <header className="page-hero page-hero--preferences">
          <div>
            <div className="page-hero__index">
              <span>CONTEXT</span>
              <i />
              <p className="eyebrow">{choose("个性化控制 / HUMAN AGENCY", "HUMAN AGENCY")}</p>
            </div>
            <h1>
              {choose("你的背景，", "Your context —")}
              <br />
              <em>{choose("由你决定何时入场。", "on your terms, on your cue.")}</em>
            </h1>
          </div>
          <div className="page-hero__aside">
            <p>
              {choose(
                "个性化可以改变建议的排序，却不应该悄悄删除其他合理可能。这里保存的每一项资料都可以独立编辑；默认的“先客观，后排序”会先把它们留在大门外。",
                "Personalisation can change what rises to the top, but it should never quietly erase plausible alternatives. Edit every field independently; Objective First keeps them outside the room until the analysis is complete.",
              )}
            </p>
            <div className="privacy-pill">
              <LockKeyhole size={14} aria-hidden="true" />
              {choose("仅保存在本地 SQLite", "Stored only in local SQLite")}
            </div>
          </div>
        </header>

        <section className="preferences-mode-section" aria-labelledby="mode-title">
          <div className="subsection-heading">
            <p className="eyebrow">{choose("默认背景模式", "Default context mode")}</p>
            <h2 id="mode-title">{choose("选择各阶段允许专家看到什么", "Choose what enters each stage")}</h2>
          </div>
          <div className="pref-mode-grid" role="radiogroup" aria-label={choose("默认个性化模式", "Default personalisation mode")}>
            {modeCards.map((card) => (
              <button
                type="button"
                key={card.id}
                role="radio"
                aria-checked={profile.mode === card.id}
                className={cx("pref-mode-card", profile.mode === card.id && "is-selected")}
                onClick={() => patch({ mode: card.id })}
              >
                <span className="pref-mode-card__number">{card.number}</span>
                <span className="pref-mode-card__icon">{card.icon}</span>
                <strong>{choose(card.titleZh, card.titleEn)}</strong>
                <p>{choose(card.descZh, card.descEn)}</p>
                <span className="pref-mode-card__check">
                  {profile.mode === card.id ? <Check size={13} aria-hidden="true" /> : null}
                </span>
              </button>
            ))}
          </div>
        </section>

        <div className="preferences-layout">
          <div className="preferences-editor">
            <div className="editor-section-head">
              <div>
                <p className="eyebrow">{choose("个人背景档案", "Personal context profile")}</p>
                <h2>{choose("编辑你的受控资料", "Edit your controlled context")}</h2>
              </div>
              <span>
                {totalFields} {choose("项已填写", "fields saved")}
              </span>
            </div>

            <div className={cx("consent-panel", profile.consent_to_use && "is-granted")}>
              <div className="consent-panel__copy">
                {profile.consent_to_use ? (
                  <ShieldCheck size={21} aria-hidden="true" />
                ) : (
                  <LockKeyhole size={21} aria-hidden="true" />
                )}
                <div>
                  <strong>
                    {profile.consent_to_use
                      ? choose("已允许保存并手动选用个人资料", "Saved context may be stored and manually selected")
                      : choose("尚未授权读取个人资料", "Personal context is not yet authorised")}
                  </strong>
                  <p>
                    {choose(
                      "此开关不会自动把资料送进评估。每次运行仍默认关闭，必须分别在首页或人工比较页明确打开“附加已保存背景到本次运行”；Zero Context 永远不读取资料。",
                      "This switch never injects context automatically. Every run still starts off and must be enabled explicitly on Home or Manual; Zero Context never reads saved fields.",
                    )}
                  </p>
                </div>
              </div>
              <button
                type="button"
                role="switch"
                aria-checked={profile.consent_to_use}
                className={cx("toggle-switch", profile.consent_to_use && "is-on")}
                onClick={() => patch({ consent_to_use: !profile.consent_to_use })}
                aria-label={choose(
                  "允许保存并由单次运行手动选用个人资料",
                  "Allow personal context to be saved and manually selected per run",
                )}
              >
                <span />
              </button>
            </div>

            <div className="context-card">
              <TagField
                label={choose("个人偏好 / Preferences", "Personal preferences")}
                hint={choose(
                  "你希望生活与选择呈现什么特征？这些内容影响排序，但不拥有删除选项的权力。",
                  "What qualities do you want your choices to support? These affect ranking, never option deletion.",
                )}
                placeholder={choose("例如：工作与生活边界清晰", "e.g. Clear work–life boundaries")}
                values={profile.preferences}
                onChange={(preferences) => patch({ preferences })}
                suggestions={[
                  choose("长期稳定", "Long-term stability"),
                  choose("创造性自主", "Creative autonomy"),
                  choose("社会影响", "Social impact"),
                ]}
                tone="burgundy"
              />
            </div>

            <div className="context-card">
              <TagField
                label={choose("个人背景 / Background", "Personal background")}
                hint={choose(
                  "只填写与你的问题真正相关的信息；无需暴露身份、学校、住址或财务账号。",
                  "Add only what genuinely matters to the question. Do not enter identity numbers, addresses or financial credentials.",
                )}
                placeholder={choose("例如：传播学本科，计划毕业后先工作", "e.g. Communications graduate planning to work first")}
                values={profile.background}
                onChange={(background) => patch({ background })}
                tone="moss"
              />
            </div>

            <div className="context-card">
              <TagField
                label={choose("硬约束 / Hard constraints", "Hard constraints")}
                hint={choose(
                  "不可妥协的现实边界。专家仍需指出约束带来的机会成本，而不能假装它不存在。",
                  "Non-negotiable boundaries. Experts must still name their opportunity costs rather than pretend they do not exist.",
                )}
                placeholder={choose("例如：未来 12 个月需要稳定收入", "e.g. Need stable income for 12 months")}
                values={profile.hard_constraints}
                onChange={(hard_constraints) => patch({ hard_constraints })}
                suggestions={[
                  choose("预算有限", "Limited budget"),
                  choose("不能搬迁", "Cannot relocate"),
                  choose("每周最多 20 小时", "Max 20 hours / week"),
                ]}
                tone="ochre"
              />
            </div>

            <div className="context-card">
              <TagField
                label={choose("评价优先级 / Priorities", "Evaluation priorities")}
                hint={choose(
                  "当选项各有代价时，你更看重什么？这些是价值排序，不代表事实可以任意改变。",
                  "When options carry trade-offs, what matters more? These are value priorities; they do not change facts.",
                )}
                placeholder={choose("例如：学习深度 > 起薪", "e.g. Learning depth > starting salary")}
                values={profile.priorities}
                onChange={(priorities) => patch({ priorities })}
                suggestions={[
                  choose("自主权", "Autonomy"),
                  choose("财务韧性", "Financial resilience"),
                  choose("成长速度", "Growth"),
                  choose("公共价值", "Public value"),
                ]}
                tone="moss"
              />
            </div>

            <div className="context-card context-card--stance">
              <div className="tag-field__head">
                <div>
                  <label htmlFor="current-stance">
                    {choose("当前立场 / Current stance", "Current stance")}
                  </label>
                  <p>
                    {choose(
                      "主要用于 Challenge Me：你此刻倾向相信什么？系统会认真寻找反例，而不是简单反驳。",
                      "Primarily used by Challenge Me: what do you currently believe? The council seeks serious counterevidence rather than lazy contrarianism.",
                    )}
                  </p>
                </div>
                <Badge tone={profile.current_stance.trim() ? "burgundy" : "outline"}>
                  {profile.current_stance.trim() ? choose("已填写", "Saved") : choose("可选", "Optional")}
                </Badge>
              </div>
              <textarea
                id="current-stance"
                className="text-area"
                value={profile.current_stance}
                onChange={(event) => patch({ current_stance: event.target.value })}
                maxLength={900}
                placeholder={choose(
                  "例如：我认为更个性化的 AI 总体上会让决策更好，因为它减少了信息过载。",
                  "e.g. I think more personalised AI generally improves decisions by reducing information overload.",
                )}
              />
            </div>

            <div className="editor-save-bar">
              <div>
                <span className={cx("save-state", dirty && "is-dirty")}>
                  <i />
                  {dirty
                    ? choose("有尚未保存的更改", "Unsaved changes")
                    : choose("所有更改已保存", "All changes saved")}
                </span>
                <button
                  type="button"
                  className="text-danger"
                  onClick={() => setClearOpen(true)}
                >
                  <Trash2 size={13} aria-hidden="true" />
                  {choose("清空全部个人资料", "Clear all personal fields")}
                </button>
              </div>
              <Button
                variant="primary"
                size="lg"
                loading={saving}
                disabled={!dirty}
                onClick={() => void save()}
              >
                <Save size={14} aria-hidden="true" />
                {choose("保存控制设置", "Save controls")}
              </Button>
            </div>
          </div>

          <aside className="preferences-manifest">
            <div className="preferences-manifest__head">
              <div className="preferences-manifest__icon">{selectedMode.icon}</div>
              <div>
                <p className="eyebrow">{choose("当前模式", "Selected mode")}</p>
                <h2>{choose(selectedMode.titleZh, selectedMode.titleEn)}</h2>
              </div>
            </div>
            <p className="preferences-manifest__intro">
              {choose(
                "这张清单直接描述专家在每一阶段实际收到的上下文，而不是抽象承诺。",
                "This manifest describes the context experts actually receive at each stage, rather than making an abstract promise.",
              )}
            </p>
            <ContextManifest mode={profile.mode} consent={profile.consent_to_use} />
            <div className="manifest-rules">
              <h3>{choose("四条不可越过的规则", "Four non-negotiable rules")}</h3>
              {[
                choose("偏好排序不得删除初始选项。", "Preference ranking never deletes an initial option."),
                choose("盲评阶段不读取其他专家或你的历史。", "Blind review never reads peers or your history."),
                choose("专家是模拟角色，不是真人或外部权威。", "Experts are simulated roles, not humans or external authorities."),
                choose("没有外部检索时，事实保持“未核实”。", "Without live retrieval, external facts stay marked unverified."),
              ].map((rule) => (
                <p key={rule}>
                  <Check size={13} aria-hidden="true" />
                  {rule}
                </p>
              ))}
            </div>
            <Link to="/" className="btn btn--primary btn--lg preferences-manifest__cta">
              <span>{choose("带着这些规则开始", "Start with these rules")}</span>
              <ArrowRight size={15} aria-hidden="true" />
            </Link>
            <div className="preferences-manifest__note">
              <Info size={13} aria-hidden="true" />
              <p>
                {choose(
                  "只有本次运行显式打开附加开关时，才会在启动时记录一份背景快照；未打开时不会发送任何已保存字段。之后修改设置也不会追溯改变旧报告。",
                  "Only when this run's attachment switch is on does launch snapshot these fields; otherwise no saved field is sent. Later edits do not retroactively change old reports.",
                )}
              </p>
            </div>
          </aside>
        </div>
      </div>

      <Modal
        open={clearOpen}
        onClose={() => {
          if (!saving) setClearOpen(false);
        }}
        eyebrow={choose("清除个人资料", "CLEAR PERSONAL DATA")}
        title={choose("清空所有已保存的背景？", "Clear every saved context field?")}
        width="sm"
        footer={
          <>
            <Button variant="ghost" disabled={saving} onClick={() => setClearOpen(false)}>
              {choose("保留", "Keep fields")}
            </Button>
            <Button variant="danger" loading={saving} onClick={() => void clearProfile()}>
              <RotateCcw size={14} aria-hidden="true" />
              {choose("清空并关闭授权", "Clear and revoke consent")}
            </Button>
          </>
        }
      >
        <div className="delete-confirm">
          <p>
            {choose(
              "偏好、背景、硬约束、优先级与当前立场都会被清空，授权开关也会关闭。",
              "Preferences, background, hard constraints, priorities and current stance will be cleared, and consent will be switched off.",
            )}
          </p>
          <p>
            {choose(
              "你选定的默认背景模式会保留；旧评估里的背景快照不会改变。",
              "Your selected default mode remains; snapshots inside earlier evaluations are unchanged.",
            )}
          </p>
        </div>
      </Modal>
    </div>
  );
}

