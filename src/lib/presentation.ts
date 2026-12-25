import type {
  Accent,
  EvidenceType,
  ExpertStatus,
  Locale,
  PersonalizationMode,
  SessionMode,
  StageName,
} from "../types";

export const STAGES: Array<{
  id: Exclude<StageName, "queued" | "complete" | "failed">;
  number: string;
  zh: string;
  en: string;
}> = [
  { id: "interpretation", number: "01", zh: "问题诠释", en: "Interpretation" },
  { id: "experts", number: "02", zh: "专家组建", en: "Assembly" },
  { id: "independent", number: "03", zh: "独立盲评", en: "Blind review" },
  { id: "cross_review", number: "04", zh: "匿名质询", en: "Cross-review" },
  { id: "bias_audit", number: "05", zh: "偏见审计", en: "Bias audit" },
  { id: "reevaluation", number: "06", zh: "自适应复核", en: "Re-evaluation" },
  { id: "synthesis", number: "07", zh: "综合报告", en: "Synthesis" },
];

export function stageIndex(stage: StageName): number {
  if (stage === "queued") return -1;
  if (stage === "complete") return STAGES.length;
  return STAGES.findIndex((item) => item.id === stage);
}

export const modeLabels: Record<SessionMode, { zh: string; en: string }> = {
  demo: { zh: "演示模式", en: "Demo mode" },
  single_model: { zh: "单模型 · 多智能体", en: "Single-model council" },
  multi_model: { zh: "多模型 · 专家议会", en: "Multi-model council" },
  manual: { zh: "人工比较", en: "Manual comparison" },
};

export const personalisationLabels: Record<
  PersonalizationMode,
  { zh: string; en: string }
> = {
  zero_context: { zh: "零背景", en: "Zero context" },
  objective_first: { zh: "先客观，后排序", en: "Objective first" },
  personalised: { zh: "授权个性化", en: "Personalised" },
  challenge_me: { zh: "挑战我的观点", en: "Challenge me" },
};

export const expertStatusLabels: Record<
  ExpertStatus,
  { zh: string; en: string }
> = {
  invited: { zh: "已邀请", en: "Invited" },
  thinking: { zh: "独立评估中", en: "Thinking" },
  complete: { zh: "已完成", en: "Complete" },
  reviewing: { zh: "交叉质询中", en: "Reviewing" },
  challenged: { zh: "被质询", en: "Challenged" },
  error: { zh: "调用失败", en: "Error" },
};

export const evidenceLabels: Record<
  EvidenceType,
  { zh: string; en: string; short: string }
> = {
  verified_fact: { zh: "已核实事实", en: "Verified fact", short: "VF" },
  unverified_claim: { zh: "未核实说法", en: "Unverified claim", short: "UV" },
  inference: { zh: "推论", en: "Inference", short: "IN" },
  value_judgement: { zh: "价值判断", en: "Value judgement", short: "VJ" },
};

export const accentHex: Record<Accent, string> = {
  burgundy: "var(--burgundy)",
  moss: "var(--moss)",
  ochre: "var(--ochre)",
  slate: "var(--slate)",
  ink: "var(--ink)",
  clay: "var(--clay)",
};

export function localLabel(
  locale: Locale,
  value: { zh: string; en: string },
): string {
  return locale === "zh" ? value.zh : value.en;
}

export function relationColor(type: string): string {
  switch (type) {
    case "challenge":
      return "var(--burgundy)";
    case "support":
      return "var(--moss)";
    case "evidence_request":
      return "var(--ochre)";
    case "bias_check":
      return "var(--clay)";
    default:
      return "var(--slate)";
  }
}

export function relationLabel(
  type: string,
  locale: Locale,
): string {
  const labels: Record<string, { zh: string; en: string }> = {
    challenge: { zh: "挑战", en: "Challenge" },
    support: { zh: "支持", en: "Support" },
    evidence_request: { zh: "证据追问", en: "Evidence request" },
    bias_check: { zh: "偏见检查", en: "Bias check" },
    synthesis: { zh: "综合", en: "Synthesis" },
  };
  return localLabel(locale, labels[type] ?? { zh: type, en: type });
}

