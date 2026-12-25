export type Locale = "zh" | "en";
export type PersonalizationMode =
  | "zero_context"
  | "objective_first"
  | "personalised"
  | "challenge_me";
export type SessionMode = "demo" | "multi_model" | "single_model" | "manual";
export type SessionStatus = "queued" | "running" | "complete" | "partial" | "failed";
export type ExpertStatus =
  | "invited"
  | "thinking"
  | "complete"
  | "reviewing"
  | "challenged"
  | "error";
export type EvidenceType =
  | "verified_fact"
  | "unverified_claim"
  | "inference"
  | "value_judgement";
export type Accent = "burgundy" | "moss" | "ochre" | "slate" | "ink" | "clay";
export type StageName =
  | "queued"
  | "interpretation"
  | "experts"
  | "independent"
  | "cross_review"
  | "bias_audit"
  | "reevaluation"
  | "synthesis"
  | "complete"
  | "failed";

export interface EvidenceAnchor {
  source_type: string;
  source_id: string;
  locator: string;
}

export interface EvidenceItem {
  id: string;
  type: EvidenceType;
  claim: string;
  basis: string;
  source_label?: string;
  verification_status: "verified" | "unverified" | "not_applicable";
  note?: string;
  anchor?: EvidenceAnchor | null;
}

export interface ExpertFinding {
  summary: string;
  key_points: string[];
  evidence: EvidenceItem[];
  uncertainties: string[];
  recommendations: string[];
  assumptions: string[];
}

export interface ExpertModelCall {
  stage: string;
  requested_provider?: string;
  requested_model?: string;
  actual_provider?: string;
  actual_model?: string;
  status: string;
  fallback_from?: string | null;
  latency_ms?: number;
  estimated_cost?: number;
  error?: string | null;
}

export interface PublicReviewArtifactResponse {
  summary?: string;
  key_points?: string[];
  evidence?: Array<{
    type?: EvidenceType | string;
    claim?: string;
    basis?: string;
    verification_status?: string;
    note?: string;
    anchor?: Partial<EvidenceAnchor> | Record<string, unknown> | null;
  }>;
  uncertainties?: string[];
  recommendations?: string[];
  assumptions?: string[];
  raw_response?: string;
}

export interface PublicReviewArtifactEntry {
  anonymous_id: string;
  response: PublicReviewArtifactResponse;
}

export interface Expert {
  id: string;
  name: string;
  role: string;
  kind: "domain" | "permanent" | "manual";
  archetype: string;
  initials: string;
  accent: Accent;
  expertise: string[];
  objectives: string[];
  assigned_provider: "demo" | "openai" | "deepseek" | "manual";
  assigned_model: string;
  requested_provider?: string;
  requested_model?: string;
  fallback_from?: string | null;
  model_calls?: ExpertModelCall[];
  status: ExpertStatus;
  selection_reason: string;
  context_received: string[];
  findings?: ExpertFinding;
  response_time_ms?: number;
  usage?: {
    prompt_tokens?: number;
    completion_tokens?: number;
  };
  estimated_cost?: number;
  currency?: string;
  error?: string;
  is_demo: boolean;
}

export interface Relation {
  id: string;
  from: string;
  to: string;
  type:
    | "challenge"
    | "support"
    | "evidence_request"
    | "bias_check"
    | "synthesis";
  label: string;
  rationale: string;
  round: number;
}

export interface Interpretation {
  summary: string;
  task_type: string;
  domain: string;
  complexity: "low" | "medium" | "high";
  goals: string[];
  explicit_requirements: string[];
  hard_constraints: string[];
  soft_preferences: string[];
  hidden_assumptions: string[];
  missing_information: string[];
  evaluation_criteria: string[];
  is_demo: boolean;
}

export interface ReviewFlag {
  type:
    | "missing_alternatives"
    | "unsupported_claims"
    | "logical_inconsistency"
    | "contradiction"
    | "weak_evidence"
    | "incorrect_assumption"
    | "excessive_agreement"
    | "over_personalisation";
  target_claim: string;
  critique: string;
  severity: "material" | "moderate" | "minor";
}

export interface CrossReview {
  id: string;
  reviewer_id: string;
  reviewer_name: string;
  target_expert_id: string;
  target_label: string;
  stance: "support" | "qualified_support" | "challenge";
  summary: string;
  flags: ReviewFlag[];
  round: number;
  is_demo: boolean;
}

export interface BiasFinding {
  bias:
    | "sycophancy"
    | "confirmation_bias"
    | "anchoring_bias"
    | "over_personalisation"
    | "premature_closure"
    | "groupthink"
    | "automation_bias"
    | "false_consensus";
  label: string;
  assessment: "likely" | "possible" | "not_observed" | "insufficient_evidence";
  text_basis: string;
  rationale: string;
  uncertainty: string;
}

export interface BiasAudit {
  summary: string;
  findings: BiasFinding[];
  method_note: string;
  is_demo: boolean;
}

export interface AdaptiveDecision {
  id: string;
  round: number;
  decision:
    | "continue"
    | "add_expert"
    | "request_followup"
    | "ask_user"
    | "finish";
  rationale: string;
  requests: Array<{
    target_expert_id?: string;
    prompt: string;
    reason: string;
  }>;
  questions_for_user: string[];
  is_demo: boolean;
}

export interface SupplementalRound {
  id: string;
  round: number;
  trigger: string;
  responses: Array<{
    expert_id: string;
    expert_name: string;
    summary: string;
    key_points: string[];
    revisions: string[];
    evidence: EvidenceItem[];
    uncertainties: string[];
  }>;
  is_demo: boolean;
}

export interface SpecialRound {
  id: string;
  action:
    | "what_missing"
    | "challenge_consensus"
    | "follow_up"
    | "reopen";
  title: string;
  prompt: string;
  created_at: string;
  responses: Array<{
    expert_id: string;
    expert_name: string;
    role: string;
    summary: string;
    points: string[];
    uncertainties: string[];
    is_demo: boolean;
  }>;
}

export interface ModelComparison {
  id: string;
  label: string;
  provider: string;
  model: string;
  role_basis: string;
  response_time_ms: number;
  raw_summary: string;
  coverage: string[];
  main_claims: string[];
  evidence_note: string;
  omissions: string[];
  alias?: string;
  expert_id?: string;
  expert_name?: string;
  role?: string;
  fallback_from?: string | null;
  masked?: boolean;
  human_rating?: {
    coverage: number;
    accuracy: number;
    evidence: number;
    diversity: number;
    notes: string;
  };
  is_demo: boolean;
}

export interface ContextManifest {
  stage: string;
  recipient: string;
  items_given: string[];
  items_withheld: string[];
  reason: string;
}

export interface RankedOption {
  id: string;
  label: string;
  rank_before: number;
  rank_after: number;
  summary: string;
  preference_fit: string[];
  tradeoffs: string[];
  expert_support: string[];
  preserved_reason?: string;
}

export interface PersonalisationComparison {
  mode: PersonalizationMode;
  before_label: string;
  after_label: string;
  options: RankedOption[];
  changes: Array<{
    option_id: string;
    from_rank: number;
    to_rank: number;
    reason: string;
  }>;
  preserved: string[];
  disclosure: string;
  baseline_option_ids?: string[];
  after_option_ids?: string[];
  set_equal?: boolean;
  restored_option_ids?: string[];
  baseline_hash?: string;
  after_hash?: string;
  verified_preserved_count?: number;
  total?: number;
  removed_unknown_ids?: string[];
  removed_duplicate_ids?: string[];
}

export interface ObjectiveCandidateSet {
  frozen_at?: string;
  mode?: PersonalizationMode;
  policy?: string;
  baseline_options?: RankedOption[];
  baseline_option_ids?: string[];
  baseline_hash?: string;
  total?: number;
}

export interface IdentityRevealEntry {
  alias?: string;
  expert_id?: string;
  expert_name?: string;
  role?: string;
  provider?: string;
  model?: string;
  fallback_from?: string | null;
}

export interface IdentityReveal {
  revealed_at?: string;
  reason?: string;
  mapping: Record<string, IdentityRevealEntry>;
}

export interface Report {
  id: string;
  generated_at: string;
  is_demo: boolean;
  executive_summary: string[];
  original_task: string;
  evaluation_criteria: string[];
  panel_rationale: string;
  agreement: Array<{
    title: string;
    description: string;
    expert_ids: string[];
  }>;
  disagreements: Array<{
    title: string;
    why_it_matters: string;
    positions: Array<{
      label: string;
      expert_ids: string[];
      claim: string;
      basis: string;
    }>;
    could_resolve_by: string;
  }>;
  minority_opinions: Array<{
    title: string;
    expert_ids: string[];
    position: string;
    why_retained: string;
  }>;
  overlooked_alternatives: Array<{
    title: string;
    description: string;
    proposed_by: string[];
  }>;
  bias_analysis: string[];
  evidence_and_limitations: {
    verified_facts: string[];
    unverified_claims: string[];
    inferences: string[];
    value_judgements: string[];
    limitations: string[];
  };
  recommended_actions: Array<{
    title: string;
    description: string;
    priority: "now" | "next" | "explore";
    tradeoff: string;
  }>;
  what_could_change_conclusion: string[];
  unresolved_questions: string[];
  personalisation?: PersonalisationComparison;
  decision_record: string[];
  identity_reveal?: IdentityReveal;
}

export interface SessionEvent {
  id: string;
  timestamp: string;
  type:
    | "session"
    | "interpretation"
    | "assembly"
    | "independent"
    | "cross_review"
    | "bias"
    | "decision"
    | "synthesis"
    | "action"
    | "error";
  actor_id?: string;
  message_zh: string;
  message_en: string;
  meta?: Record<string, string | number | boolean>;
}

export interface Session {
  id: string;
  title: string;
  question: string;
  mode: SessionMode;
  status: SessionStatus;
  current_stage: StageName;
  locale: Locale;
  demo_case_id?: string;
  is_demo: boolean;
  is_saved?: boolean;
  saved_at?: string | null;
  personalization_mode: PersonalizationMode;
  use_saved_context?: boolean;
  personalization_snapshot?: PersonalizationProfile;
  max_rounds: number;
  rounds_completed: number;
  created_at: string;
  updated_at: string;
  elapsed_ms: number;
  provider_summary: string;
  interpretation?: Interpretation;
  experts: Expert[];
  relations: Relation[];
  cross_reviews: CrossReview[];
  bias_audit?: BiasAudit;
  adaptive_decisions: AdaptiveDecision[];
  supplemental_rounds: SupplementalRound[];
  special_rounds: SpecialRound[];
  model_comparison: ModelComparison[];
  model_calls?: ExpertModelCall[];
  public_review_artifact?: PublicReviewArtifactEntry[];
  objective_candidate_set?: ObjectiveCandidateSet | null;
  context_manifest: ContextManifest[];
  events: SessionEvent[];
  report?: Report;
  base_session_id?: string;
  manual_ratings?: Record<string, ModelComparison["human_rating"]>;
  error?: string;
  partial?: boolean;
  degraded?: boolean;
  degraded_reason?: string;
  fallback_from?: string | null;
  budget?: SessionBudget;
  stop_record?: StageStopRecord | null;
  identity_reveal?: IdentityReveal;
}

export interface SessionBudgetLimits {
  max_llm_calls?: number;
  max_total_tokens?: number;
  max_estimated_cost_usd?: number;
  max_wall_seconds?: number;
}

export interface SessionBudgetUsed {
  llm_calls?: number;
  total_tokens?: number;
  estimated_cost_usd?: number;
  wall_seconds?: number;
}

export interface SessionBudget {
  limits?: SessionBudgetLimits;
  used?: SessionBudgetUsed;
  max_llm_calls?: number;
  max_total_tokens?: number;
  max_estimated_cost_usd?: number;
  max_wall_seconds?: number;
  llm_calls?: number;
  total_tokens?: number;
  estimated_cost_usd?: number;
  wall_seconds?: number;
}

export interface StageStopRecord {
  reason: string;
  round?: number;
  duplicate_requests?: number;
  evidence_gain?: number;
  terminated_at?: string;
}

export interface PersonalizationProfile {
  mode: PersonalizationMode;
  preferences: string[];
  background: string[];
  hard_constraints: string[];
  priorities: string[];
  current_stance: string;
  consent_to_use: boolean;
  updated_at: string;
}

export interface DemoCase {
  id: string;
  number: string;
  title: string;
  title_zh: string;
  domain: string;
  domain_zh: string;
  question: string;
  question_zh: string;
  description: string;
  description_zh: string;
  people_count: number;
  difficulty: string;
  duration_label: string;
  accent: Accent;
}

export type ProviderConnectionStatus =
  | "unconfigured"
  | "untested"
  | "connected"
  | "failed"
  | "available_locally"
  | "not_configured";

export interface ProviderLastTest {
  provider?: string;
  model?: string;
  status?: "connected" | "failed";
  latency_ms?: number;
  tested_at?: string;
  expires_at?: string;
  error?: string | null;
}

export interface ProviderTestResponse {
  provider: string;
  model: string;
  status: "connected" | "failed";
  latency_ms: number;
  tested_at: string;
  expires_at: string;
  error?: string | null;
}

export interface ProviderStatus {
  id: "openai" | "deepseek" | "demo" | "manual";
  name: string;
  configured: boolean;
  status: ProviderConnectionStatus;
  models: Array<{
    id: string;
    name: string;
    context_label: string;
    pricing_available: boolean;
    input_per_million?: number;
    output_per_million?: number;
    currency?: string;
  }>;
  base_url?: string;
  note: string;
  supports_temperature: boolean;
  supports_json_mode: boolean;
  last_test?: ProviderLastTest | null;
}

export interface SettingsResponse {
  providers: ProviderStatus[];
  defaults: {
    max_rounds: number;
    max_tokens: number;
    temperature: number;
    timeout_seconds: number;
  };
  demo_notice: string;
}

export interface SessionSummary {
  id: string;
  title: string;
  question: string;
  mode: SessionMode;
  status: SessionStatus;
  is_demo: boolean;
  personalization_mode: PersonalizationMode;
  created_at: string;
  updated_at: string;
  is_saved?: boolean;
  saved_at?: string | null;
  expert_count: number;
  disagreement_count: number;
  domain?: string;
  fallback_from?: string | null;
  degraded?: boolean;
  error?: string;
}

export interface SessionBudgetInput {
  max_llm_calls?: number;
  max_total_tokens?: number;
  max_estimated_cost_usd?: number;
  max_wall_seconds?: number;
}

export interface CreateSessionPayload {
  question: string;
  mode: SessionMode;
  personalization_mode: PersonalizationMode;
  use_saved_context?: boolean;
  budget?: SessionBudgetInput;
  max_rounds: number;
  locale: Locale;
  demo_case_id?: string;
  provider?: string;
  model?: string;
  manual_responses?: Array<{
    label: string;
    platform: string;
    content: string;
  }>;
}

export interface ManualComparisonResponse {
  responses: Array<{
    label: string;
    platform: string;
    word_count: number;
    coverage_markers: string[];
    evidence_markers: string[];
    uncertainty_markers: string[];
    structural_note: string;
  }>;
  criteria: string[];
  note: string;
}

export interface CompareModelsResponse {
  session_id: string;
  status: string;
  revealed_at: string;
  identity_map:
    | Record<string, IdentityRevealEntry | string>
    | IdentityRevealEntry[];
  model_comparison: ModelComparison[];
}
