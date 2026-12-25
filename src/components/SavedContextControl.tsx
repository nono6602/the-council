import { LockKeyhole, ShieldCheck } from "lucide-react";
import { Link } from "react-router-dom";
import { useApp } from "../lib/app-context";
import type { PersonalizationMode, PersonalizationProfile } from "../types";
import { cx } from "./ui";

export interface SavedContextField {
  key: "preferences" | "background" | "hard_constraints" | "priorities" | "current_stance";
  labelZh: string;
  labelEn: string;
  values: string[];
}

export function savedContextFields(
  profile: PersonalizationProfile | null,
): SavedContextField[] {
  if (!profile) return [];
  const fields: SavedContextField[] = [
    { key: "preferences", labelZh: "偏好", labelEn: "Preferences", values: profile.preferences },
    { key: "background", labelZh: "背景", labelEn: "Background", values: profile.background },
    {
      key: "hard_constraints",
      labelZh: "硬约束",
      labelEn: "Hard constraints",
      values: profile.hard_constraints,
    },
    { key: "priorities", labelZh: "评价优先级", labelEn: "Priorities", values: profile.priorities },
  ];
  if (profile.current_stance.trim()) {
    fields.push({
      key: "current_stance",
      labelZh: "当前立场",
      labelEn: "Current stance",
      values: [profile.current_stance.trim()],
    });
  }
  return fields.filter((field) => field.values.length > 0);
}

export function canAttachSavedContext(
  profile: PersonalizationProfile | null,
  mode: PersonalizationMode,
): boolean {
  if (!profile || mode === "zero_context") return false;
  if (!profile.consent_to_use) return false;
  return savedContextFields(profile).length > 0;
}

export function contextWillAttach(
  profile: PersonalizationProfile | null,
  mode: PersonalizationMode,
  checked: boolean,
): boolean {
  return checked && canAttachSavedContext(profile, mode);
}

function stageDisclosure(mode: PersonalizationMode): { zh: string; en: string } {
  if (mode === "objective_first") {
    return {
      zh: "盲评、交叉质询与偏见审计阶段完全隔离这些字段；仅在最终个性化排序层使用，且不会删除任何初始选项。",
      en: "Blind review, anonymous cross-review and bias audit stay isolated from these fields. They enter only the final personalisation ranking layer, which never removes an initial option.",
    };
  }
  if (mode === "personalised") {
    return {
      zh: "勾选后，以下字段会进入本次评估的独立判断与交叉质询；Outsider 席位始终隔离个人背景。",
      en: "When attached, these fields enter independent judgement and cross-review for this run. The Outsider seat remains isolated from personal context.",
    };
  }
  if (mode === "challenge_me") {
    return {
      zh: "勾选后，当前立场会成为反方寻找反例的目标；偏好、背景与约束用于校验权衡，而不是被当作正确答案。",
      en: "When attached, your current stance becomes a target for counterevidence; preferences, background and constraints calibrate trade-offs rather than becoming the answer.",
    };
  }
  return {
    zh: "Zero Context 会忽略所有已保存字段，因此本次不能附加个人背景。",
    en: "Zero Context ignores every saved field, so personal context cannot be attached to this run.",
  };
}

export function SavedContextControl({
  profile,
  mode,
  checked,
  onChange,
}: {
  profile: PersonalizationProfile | null;
  mode: PersonalizationMode;
  checked: boolean;
  onChange: (checked: boolean) => void;
}) {
  const { choose } = useApp();
  const fields = savedContextFields(profile);
  const eligible = canAttachSavedContext(profile, mode);
  const attached = eligible && checked;
  const disabledReason = !profile
    ? choose("个人资料尚未读取。", "Your saved profile is not available.")
    : !fields.length
      ? choose("尚未保存任何个人资料。", "No saved context fields exist yet.")
      : !profile.consent_to_use
        ? choose(
            "个性化页中的资料保存许可仍关闭；请先明确授权。",
            "Context permission is still off in Preferences; grant it first.",
          )
        : mode === "zero_context"
          ? choose("Zero Context 不会读取个人背景。", "Zero Context never reads personal fields.")
          : "";
  const stage = stageDisclosure(mode);

  return (
    <section
      className={cx("context-attach", attached && "is-attached")}
      aria-labelledby="context-attach-heading"
    >
      <div className="context-attach__head">
        <div>
          <p className="eyebrow">{choose("本次运行背景 / RUN CONTEXT", "CONTEXT FOR THIS RUN")}</p>
          <h3 id="context-attach-heading">
            {choose("附加已保存背景到本次运行", "Attach saved context to this run")}
          </h3>
        </div>
        <button
          type="button"
          role="switch"
          className={cx("toggle-switch", attached && "is-on")}
          aria-checked={attached}
          aria-describedby="context-attach-disclosure"
          disabled={!eligible}
          onClick={() => onChange(!checked)}
          aria-label={choose(
            "附加已保存背景到本次运行",
            "Attach saved context to this run",
          )}
        >
          <span />
        </button>
      </div>
      <p className="context-attach__status">
        {attached ? <ShieldCheck size={13} aria-hidden="true" /> : <LockKeyhole size={13} aria-hidden="true" />}
        <strong>
          {attached
            ? choose("仅本次运行已附加；每次新评估默认关闭。", "Attached for this run only; every new run starts off.")
            : choose("默认关闭 · 本次不会读取任何已保存个人资料。", "Off by default · No saved personal context will be sent for this run.")}
        </strong>
      </p>
      <p className="context-attach__disclosure" id="context-attach-disclosure">
        {choose(stage.zh, stage.en)}
      </p>
      <p className="context-attach__note">
        {choose(
          "长期保存许可不会自动把资料送入评估；必须同时打开此处的单次运行开关。关闭后，本次只使用当前输入。",
          "Saved consent never injects context automatically. This per-run switch must also be on; when off, only the current input is used.",
        )}
      </p>
      {fields.length ? (
        <div className="context-attach__fields">
          <p className="eyebrow">
            {attached
              ? choose("将附加的确切字段", "Exact fields that will be attached")
              : choose("已保存字段预览（当前不附加）", "Saved field preview (not attached)")}
          </p>
          <dl>
            {fields.map((field) => (
              <div key={field.key}>
                <dt>{choose(field.labelZh, field.labelEn)}</dt>
                <dd>
                  {field.values.map((value) => (
                    <span key={value}>{value}</span>
                  ))}
                </dd>
              </div>
            ))}
          </dl>
          {mode === "objective_first" &&
          fields.some((field) =>
            ["background", "hard_constraints", "current_stance"].includes(field.key),
          ) ? (
            <p className="context-attach__note">
              {choose(
                "Objective First 排序层以偏好与评价优先级为主；背景、硬约束与立场不会改写盲评结果。",
                "The Objective First ranking layer uses preferences and priorities; background, constraints and stance never rewrite blind findings.",
              )}
            </p>
          ) : null}
        </div>
      ) : null}
      {disabledReason ? (
        <p className="context-attach__reason">
          {disabledReason}{" "}
          <Link to="/preferences" className="text-link">
            {choose("管理个人资料", "Manage profile")}
          </Link>
        </p>
      ) : null}
    </section>
  );
}
