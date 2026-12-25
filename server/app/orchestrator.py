from __future__ import annotations

import asyncio
import copy
import hashlib
import json
import random
import re
import time
import uuid
from collections import defaultdict
from datetime import UTC, datetime
from typing import Any, Awaitable, Callable

from .config import AppSettings, get_settings
from .demo_data import (
    DEMO_CASES,
    build_generic_demo_content,
    get_demo_content,
    localize,
    match_demo_case,
)
from .demo_helpers import evidence, finding, permanent_specs, texts
from .invariants import (
    annotate_cross_review_anchors,
    apply_report_epistemics,
    enforce_minority_rule,
    public_session_view,
    reveal_identity_map,
    sanitize_public_response_body,
    sanitize_session_evidence,
)
from .manual import (
    build_manual_comparisons,
    build_manual_demo_content,
    build_manual_expert,
    compare_manual_responses,
)
from .normalizers import (
    candidate_set_hash,
    fallback_personalisation,
    freeze_candidate_set,
    normalize_adaptive,
    normalize_baseline_options,
    normalize_bias_audit,
    normalize_cross_reviews,
    normalize_finding,
    normalize_interpretation,
    normalize_model_probe,
    normalize_personalisation,
    normalize_report,
    normalize_supplement_response,
    split_text_points,
    string_list,
    text,
    unavailable_bias_audit,
)
from .prompts import (
    adaptive_decision_prompt,
    bias_audit_prompt,
    cross_review_prompt,
    expert_assembly_prompt,
    followup_prompt,
    independent_prompt,
    model_probe_prompt,
    personalisation_prompt,
    reopen_prompt,
    supplemental_prompt,
    synthesis_prompt,
    task_interpretation_prompt,
)
from .providers import (
    JSONParseError,
    OpenAICompatibleProvider,
    ProviderConnectionRequired,
    ProviderError,
    ProviderNotConfigured,
    ProviderRegistry,
    ProviderResult,
    safe_error_message as sanitize_provider_error,
)
from .schemas import (
    ActionRequest,
    CreateSessionRequest,
    ManualCompareRequest,
    PatchSessionRequest,
    PersonalizationProfile,
)
from .storage import CouncilStore, utc_now


class CouncilError(RuntimeError):
    pass


class CouncilInputError(CouncilError):
    pass


class CouncilNotFound(CouncilError):
    pass


class CouncilConflict(CouncilError):
    pass


class ProviderUnavailable(CouncilError):
    pass


class BudgetExceeded(CouncilError):
    pass


def _pick(locale: str, en: str, zh: str) -> str:
    return zh if locale == "zh" else en


def _elapsed_ms(session: dict[str, Any]) -> int:
    try:
        start = datetime.fromisoformat(session["created_at"].replace("Z", "+00:00"))
        return max(0, int((datetime.now(UTC) - start).total_seconds() * 1000))
    except (KeyError, TypeError, ValueError):
        return 0


def _elapsed_seconds(session: dict[str, Any]) -> float:
    try:
        start = datetime.fromisoformat(session["created_at"].replace("Z", "+00:00"))
        return max(0.0, (datetime.now(UTC) - start).total_seconds())
    except (KeyError, TypeError, ValueError):
        return 0.0


def _fingerprint(value: Any) -> str:
    payload = json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        default=str,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:20]


def _evidence_signatures(session: dict[str, Any]) -> set[str]:
    signatures: set[str] = set()
    for expert in session.get("experts", []):
        finding = expert.get("findings") or {}
        for item in finding.get("evidence", []):
            if isinstance(item, dict) and text(item.get("claim")):
                signatures.add(
                    _fingerprint(
                        {
                            "claim": text(item.get("claim")),
                            "basis": text(item.get("basis")),
                        }
                    )
                )
    for round_item in session.get("supplemental_rounds", []):
        for response in round_item.get("responses", []):
            for key in ("key_points", "revisions"):
                for point in response.get(key, []):
                    if text(point):
                        signatures.add(_fingerprint({key: text(point)}))
            for item in response.get("evidence", []):
                if isinstance(item, dict) and text(item.get("claim")):
                    signatures.add(
                        _fingerprint(
                            {
                                "claim": text(item.get("claim")),
                                "basis": text(item.get("basis")),
                            }
                        )
                    )
    return signatures


def _short_title(question: str, locale: str) -> str:
    cleaned = " ".join(question.split())
    if len(cleaned) <= 72:
        return cleaned
    return cleaned[:69].rstrip() + "…"


def _initial_profile(mode: str) -> dict[str, Any]:
    return {
        "mode": mode,
        "preferences": [],
        "background": [],
        "hard_constraints": [],
        "priorities": [],
        "current_stance": "",
        "consent_to_use": False,
        "updated_at": utc_now(),
    }


def _profile_context_items(
    profile: dict[str, Any],
    mode: str,
    *,
    post_ranking: bool = False,
    outsider: bool = False,
) -> list[str]:
    if outsider or mode == "zero_context":
        return []
    if mode == "objective_first" and not post_ranking:
        return []
    if not profile.get("consent_to_use"):
        return []
    items: list[str] = []
    labels = [
        ("background", "Authorized background"),
        ("preferences", "Authorized preferences"),
        ("hard_constraints", "Authorized hard constraints"),
        ("priorities", "Authorized evaluation priorities"),
    ]
    for key, label in labels:
        for value in profile.get(key, []) or []:
            cleaned = str(value).strip()
            if cleaned:
                items.append(f"{label}: {cleaned}")
    if mode == "challenge_me" and profile.get("current_stance"):
        items.append(f"User's stated current position to challenge: {profile['current_stance']}")
    return items


def _manifest(
    stage: str,
    recipient: str,
    given: list[str],
    withheld: list[str],
    reason: str,
) -> dict[str, Any]:
    return {
        "stage": stage,
        "recipient": recipient,
        "items_given": given,
        "items_withheld": withheld,
        "reason": reason,
    }


def _chair_findings_from_report(report: dict[str, Any], locale: str) -> dict[str, Any]:
    actions = report.get("recommended_actions", [])
    criteria = report.get("evaluation_criteria", [])
    return {
        "summary": (report.get("executive_summary") or [""])[0],
        "key_points": [item.get("title", "") for item in actions[:3]],
        "evidence": [
            {
                "id": "chair-synthesis-evidence",
                "type": "inference",
                "claim": criteria[0] if criteria else _pick(locale, "Evaluation follows explicit criteria.", "评估依照明确标准进行。"),
                "basis": _pick(
                    locale,
                    "Synthesis of independent findings, cross-reviews, bias audit and adaptive decisions.",
                    "综合独立发现、交叉评审、偏见审查与自适应决策。",
                ),
                "verification_status": "not_applicable",
            }
        ],
        "uncertainties": report.get("unresolved_questions", [])[:3],
        "recommendations": [item.get("description", "") for item in actions[:3]],
        "assumptions": [
            _pick(locale, "Synthesis preserves reasoned disagreement rather than voting.", "综合保留有依据的分歧，而非采用多数表决。"),
            _pick(locale, "Unverified external claims remain labelled unverified.", "未核实的外部主张继续保持未核实标签。"),
        ],
    }


def _event(
    session: dict[str, Any],
    event_type: str,
    message_zh: str,
    message_en: str,
    *,
    actor_id: str | None = None,
    meta: dict[str, Any] | None = None,
) -> None:
    event: dict[str, Any] = {
        "id": f"evt-{len(session.get('events', [])) + 1}-{uuid.uuid4().hex[:6]}",
        "timestamp": utc_now(),
        "type": event_type,
        "message_zh": message_zh,
        "message_en": message_en,
    }
    if actor_id:
        event["actor_id"] = actor_id
    if meta:
        event["meta"] = meta
    session.setdefault("events", []).append(event)


def _relation_label(kind: str, locale: str) -> str:
    labels = {
        "challenge": ("Challenge", "质询"),
        "support": ("Support", "支持"),
        "evidence_request": ("Evidence request", "证据追问"),
        "bias_check": ("Bias check", "偏见审查"),
        "synthesis": ("Synthesis", "综合整合"),
    }
    en, zh = labels.get(kind, ("Review", "评审"))
    return _pick(locale, en, zh)


def _relations_from_reviews(
    reviews: list[dict[str, Any]], existing: list[dict[str, Any]], locale: str
) -> list[dict[str, Any]]:
    relations = list(existing)
    existing_ids = {item["id"] for item in relations}
    for review in reviews:
        relation_id = f"rel-{review['id']}"
        if relation_id in existing_ids:
            continue
        review_lower = json.dumps(review, ensure_ascii=False).lower()
        valid_flags = [
            flag
            for flag in review.get("flags", [])
            if flag.get("anchor_valid") is not False
        ]
        if review["stance"] == "challenge" or any(
            flag.get("severity") == "material" for flag in valid_flags
        ):
            relation_type = "challenge"
        elif review["stance"] == "qualified_support" or valid_flags:
            relation_type = "evidence_request"
        elif "over_personal" in review_lower or "bias" in review_lower:
            relation_type = "bias_check"
        else:
            relation_type = "support"
        relations.append(
            {
                "id": relation_id,
                "from": review["reviewer_id"],
                "to": review["target_expert_id"],
                "type": relation_type,
                "label": _relation_label(relation_type, locale),
                "rationale": review["summary"],
                "round": review.get("round", 1),
            }
        )
        existing_ids.add(relation_id)
    return relations


def _base_session(
    session_id: str,
    req: CreateSessionRequest,
    profile: dict[str, Any],
    *,
    title: str,
    is_demo: bool,
    provider_summary: str,
    demo_case_id: str | None = None,
) -> dict[str, Any]:
    now = utc_now()
    snapshot = copy.deepcopy(profile)
    snapshot["mode"] = req.personalization_mode
    snapshot["updated_at"] = snapshot.get("updated_at") or now
    session: dict[str, Any] = {
        "id": session_id,
        "title": title,
        "question": req.question,
        "mode": req.mode,
        "status": "queued",
        "current_stage": "queued",
        "locale": req.locale,
        "is_demo": is_demo,
        "is_saved": False,
        "saved_at": None,
        "personalization_mode": req.personalization_mode,
        "use_saved_context": req.use_saved_context,
        "personalization_snapshot": snapshot,
        "max_rounds": req.max_rounds,
        "rounds_completed": 0,
        "created_at": now,
        "updated_at": now,
        "elapsed_ms": 0,
        "provider_summary": provider_summary,
        "experts": [],
        "relations": [],
        "cross_reviews": [],
        "adaptive_decisions": [],
        "supplemental_rounds": [],
        "special_rounds": [],
        "model_comparison": [],
        "model_calls": [],
        "public_review_artifact": [],
        "context_manifest": [],
        "stop_record": None,
        "events": [],
        "_private_identity_map": {},
    }
    if demo_case_id:
        session["demo_case_id"] = demo_case_id
    if req.base_session_id:
        session["base_session_id"] = req.base_session_id
    _event(
        session,
        "session",
        "已创建评估任务，准备组建专家团队。",
        "Evaluation created; preparing the expert panel.",
    )
    return session


def _ensure_expert_provenance(expert: dict[str, Any]) -> dict[str, Any]:
    expert.setdefault("requested_provider", expert.get("assigned_provider"))
    expert.setdefault("requested_model", expert.get("assigned_model"))
    expert.setdefault("fallback_from", None)
    expert.setdefault("model_calls", [])
    return expert


class CouncilService:
    def __init__(
        self,
        settings: AppSettings | None = None,
        registry: ProviderRegistry | None = None,
        store: CouncilStore | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.registry = registry or ProviderRegistry(self.settings)
        self.store = store or CouncilStore(self.settings.database_path)
        self._locks: defaultdict[str, asyncio.Lock] = defaultdict(asyncio.Lock)
        self._tasks: dict[str, asyncio.Task[None]] = {}
        self.store.mark_interrupted_sessions()
        self._runs: dict[str, dict[str, Any]] = {}
        self._saved_ids: set[str] = self.store.list_session_ids()
        for saved in self.store.list_sessions():
            saved["is_saved"] = True
            saved.setdefault("saved_at", saved.get("updated_at") or utc_now())

    async def shutdown(self) -> None:
        tasks = [task for task in self._tasks.values() if not task.done()]
        for task in tasks:
            task.cancel()
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)

    # ---------- public data ----------

    def get_preferences(self) -> dict[str, Any]:
        stored = self.store.get_preferences()
        if stored:
            profile = PersonalizationProfile.model_validate(stored).model_dump()
            return profile
        return PersonalizationProfile().model_dump() | {"updated_at": utc_now()}

    def put_preferences(self, profile: PersonalizationProfile) -> dict[str, Any]:
        payload = profile.model_dump()
        if not payload.get("updated_at"):
            payload["updated_at"] = utc_now()
        return self.store.save_preferences(payload)

    async def settings_payload(self) -> dict[str, Any]:
        return await self.registry.settings_payload()

    async def test_provider(self, provider: str, model: str | None = None) -> dict[str, Any]:
        provider_id = provider.strip().lower()
        if provider_id in {"demo", "manual"}:
            now = utc_now()
            expires = datetime.now(UTC).timestamp() + self.settings.connectivity_ttl_seconds
            return {
                "provider": provider_id,
                "model": model
                or ("council-demo-v1" if provider_id == "demo" else "Manual"),
                "status": "connected",
                "latency_ms": 0,
                "tested_at": now,
                "expires_at": datetime.fromtimestamp(
                    expires, tz=UTC
                ).isoformat().replace("+00:00", "Z"),
                "error": None,
            }
        return await self.registry.test_connection(provider_id, model)

    def _internal_session(self, session_id: str) -> dict[str, Any] | None:
        session = self._runs.get(session_id)
        if session is not None:
            return session
        saved = self.store.get_session(session_id)
        if saved is None:
            return None
        saved["is_saved"] = True
        saved.setdefault("saved_at", saved.get("updated_at") or utc_now())
        return saved

    def _initial_budget(self, req: CreateSessionRequest) -> dict[str, Any]:
        limits: dict[str, Any] = {
            "max_llm_calls": self.settings.max_llm_calls,
            "max_total_tokens": self.settings.max_total_tokens,
            "max_estimated_cost_usd": self.settings.max_estimated_cost_usd,
            "max_wall_seconds": self.settings.max_wall_seconds,
        }
        if req.budget is not None:
            for key, value in req.budget.model_dump().items():
                if value is not None:
                    limits[key] = value
        return {
            "limits": limits,
            "used": {
                "llm_calls": 0,
                "total_tokens": 0,
                "estimated_cost_usd": 0.0,
                "wall_seconds": 0.0,
            },
            "exhausted": False,
            "cost_data_complete": True,
        }

    def _refresh_budget(self, session: dict[str, Any]) -> dict[str, Any]:
        budget = session.get("budget")
        if not isinstance(budget, dict):
            budget = {
                "limits": {
                    "max_llm_calls": self.settings.max_llm_calls,
                    "max_total_tokens": self.settings.max_total_tokens,
                    "max_estimated_cost_usd": self.settings.max_estimated_cost_usd,
                    "max_wall_seconds": self.settings.max_wall_seconds,
                },
                "used": {
                    "llm_calls": 0,
                    "total_tokens": 0,
                    "estimated_cost_usd": 0.0,
                    "wall_seconds": 0.0,
                },
                "exhausted": False,
                "cost_data_complete": True,
            }
            session["budget"] = budget
        limits = budget.setdefault("limits", {})
        used = budget.setdefault("used", {})
        used["llm_calls"] = int(used.get("llm_calls", 0))
        used["total_tokens"] = int(used.get("total_tokens", 0))
        used["estimated_cost_usd"] = round(
            float(used.get("estimated_cost_usd", 0.0)), 6
        )
        used["wall_seconds"] = round(_elapsed_seconds(session), 3)
        max_calls = limits.get("max_llm_calls")
        max_tokens = limits.get("max_total_tokens")
        max_cost = limits.get("max_estimated_cost_usd")
        max_wall = limits.get("max_wall_seconds")
        budget["exhausted"] = bool(
            (max_calls is not None and used["llm_calls"] >= int(max_calls))
            or (max_tokens is not None and used["total_tokens"] >= int(max_tokens))
            or (
                max_cost is not None
                and budget.get("cost_data_complete", True)
                and used["estimated_cost_usd"] >= float(max_cost)
            )
            or (max_wall is not None and used["wall_seconds"] >= float(max_wall))
        )
        return budget

    def _reserve_provider_call(self, session: dict[str, Any]) -> None:
        budget = self._refresh_budget(session)
        if budget["exhausted"]:
            limits = budget["limits"]
            used = budget["used"]
            raise BudgetExceeded(
                "Session budget exhausted before the next provider call "
                f"(calls {used['llm_calls']}/{limits.get('max_llm_calls')}, "
                f"tokens {used['total_tokens']}/{limits.get('max_total_tokens')}, "
                f"wall {used['wall_seconds']}/{limits.get('max_wall_seconds')}s)."
            )
        budget["used"]["llm_calls"] += 1
        budget["exhausted"] = False

    def _settle_provider_call(
        self,
        session: dict[str, Any],
        *,
        attempts: int = 1,
        usage: dict[str, Any] | None = None,
        estimated_cost: float | None = None,
    ) -> None:
        budget = self._refresh_budget(session)
        budget["used"]["llm_calls"] += max(0, int(attempts) - 1)
        tokens = int((usage or {}).get("total_tokens", 0) or 0)
        if not tokens and usage:
            tokens = int(usage.get("prompt_tokens", 0) or 0) + int(
                usage.get("completion_tokens", 0) or 0
            )
        budget["used"]["total_tokens"] += max(0, tokens)
        if estimated_cost is None:
            budget["cost_data_complete"] = False
        else:
            budget["used"]["estimated_cost_usd"] = round(
                float(budget["used"].get("estimated_cost_usd", 0.0))
                + float(estimated_cost),
                6,
            )
        self._refresh_budget(session)

    def _checkpoint(self, session: dict[str, Any]) -> None:
        session["updated_at"] = utc_now()
        session["elapsed_ms"] = _elapsed_ms(session)
        self._refresh_budget(session)
        self._runs[session["id"]] = session
        if session.get("is_saved") or session["id"] in self._saved_ids:
            session["is_saved"] = True
            self._saved_ids.add(session["id"])
            self.store.save_session(session)

    def get_session(self, session_id: str) -> dict[str, Any]:
        session = self._internal_session(session_id)
        if session is None:
            raise CouncilNotFound(_pick("en", "Session not found.", "未找到该评估记录。"))
        return public_session_view(session)

    def list_sessions(self) -> list[dict[str, Any]]:
        items: list[dict[str, Any]] = []
        for session in self.store.list_sessions():
            report = session.get("report") or {}
            disagreements = len(report.get("disagreements", []))
            if not disagreements:
                disagreements = sum(
                    1 for item in session.get("cross_reviews", []) if item.get("stance") == "challenge"
                )
            items.append(
                {
                    "id": session["id"],
                    "title": session["title"],
                    "question": session["question"],
                    "mode": session["mode"],
                    "status": session["status"],
                    "is_demo": session.get("is_demo", False),
                    "is_saved": True,
                    "saved_at": session.get("saved_at")
                    or session.get("updated_at"),
                    "personalization_mode": session["personalization_mode"],
                    "created_at": session["created_at"],
                    "updated_at": session["updated_at"],
                    "expert_count": len(session.get("experts", [])),
                    "disagreement_count": disagreements,
                    "domain": (session.get("interpretation") or {}).get("domain"),
                    "fallback_from": session.get("fallback_from"),
                    "degraded": session.get("degraded", False),
                    "error": session.get("error"),
                }
            )
        return items

    async def save_session(self, session_id: str) -> dict[str, Any]:
        # The orchestration lock is intentionally not held for an in-flight run:
        # saving is an atomic snapshot operation on the event-loop thread and must
        # remain responsive while a Demo or real provider call is awaiting I/O.
        session = self._internal_session(session_id)
        if session is None:
            raise CouncilNotFound(_pick("en", "Session not found.", "未找到该评估记录。"))
        if not session.get("is_saved"):
            session["is_saved"] = True
            session["saved_at"] = utc_now()
        elif not session.get("saved_at"):
            session["saved_at"] = utc_now()
        self._saved_ids.add(session_id)
        self._runs[session_id] = session
        self.store.save_session(session)
        return public_session_view(session)

    def compare_models(self, session_id: str) -> dict[str, Any]:
        session = self._internal_session(session_id)
        if session is None:
            raise CouncilNotFound(_pick("en", "Session not found.", "未找到该评估记录。"))
        revealed_at = utc_now()
        session["_compare_revealed_at"] = revealed_at
        self._runs[session_id] = session
        if session.get("is_saved") or session_id in self._saved_ids:
            self.store.save_session(session)
        return {
            "session_id": session_id,
            "status": session.get("status", "unknown"),
            "revealed_at": revealed_at,
            "identity_map": reveal_identity_map(session),
            "model_comparison": copy.deepcopy(session.get("model_comparison", [])),
        }

    async def delete_all_sessions(self) -> dict[str, int]:
        for session_id, task in list(self._tasks.items()):
            if not task.done():
                continue
            self._tasks.pop(session_id, None)
        deleted = self.store.clear_sessions()
        self._saved_ids.clear()
        for session_id, session in list(self._runs.items()):
            if session.get("status") in {"queued", "running"}:
                session["is_saved"] = False
                session["saved_at"] = None
            elif session.get("is_saved"):
                self._runs.pop(session_id, None)
        return {"deleted": deleted}

    # ---------- session creation ----------

    def _build_endpoints(
        self, req: CreateSessionRequest
    ) -> list[tuple[str, str]]:
        configured = self.registry.configured_real_providers
        if req.mode == "single_model":
            provider_id = req.provider
            if provider_id is None:
                if not configured:
                    raise ProviderNotConfigured(
                        "No real provider is configured. Add OPENAI_API_KEY or DEEPSEEK_API_KEY, or use Demo mode."
                    )
                provider_id = configured[0]
            if provider_id not in {"openai", "deepseek"}:
                raise CouncilInputError(f"Unsupported provider: {provider_id}")
            provider, model = self.registry.resolve_model(provider_id, req.model)
            endpoint = (provider.provider_id, model)
            self.registry.require_connected(*endpoint)
            return [endpoint]

        # multi_model: maximize actual cross-provider diversity, then distinct model variants.
        endpoints: list[tuple[str, str]] = []
        if req.provider:
            if req.provider not in {"openai", "deepseek"}:
                raise CouncilInputError(f"Unsupported provider: {req.provider}")
            provider, model = self.registry.resolve_model(req.provider, req.model)
            endpoints.append((provider.provider_id, model))
        for provider_id in configured:
            if any(endpoint[0] == provider_id for endpoint in endpoints):
                continue
            provider = self.registry.configured_provider(provider_id)
            endpoints.append((provider_id, provider.config.models[0]))
        if len(endpoints) < 2:
            for provider_id in configured:
                provider = self.registry.configured_provider(provider_id)
                for model in provider.config.models:
                    endpoint = (provider_id, model)
                    if endpoint not in endpoints:
                        endpoints.append(endpoint)
                    if len(endpoints) >= 2:
                        break
                if len(endpoints) >= 2:
                    break
        if len(endpoints) < 2:
            raise ProviderNotConfigured(
                "Multi-Model mode needs at least two configured model endpoints "
                "(for example, both OpenAI and DeepSeek, or two catalogued models from one provider). "
                "Update .env or use Single-Model / Demo mode."
            )
        endpoints = endpoints[:4]
        for endpoint in endpoints:
            self.registry.require_connected(*endpoint)
        return endpoints

    async def start_session(
        self, req: CreateSessionRequest
    ) -> dict[str, Any]:
        runtime: dict[str, Any]
        is_demo = False
        demo_case_id: str | None = None
        profile = (
            copy.deepcopy(self.get_preferences())
            if req.use_saved_context
            else _initial_profile(req.personalization_mode)
        )

        if req.mode == "manual":
            if not req.manual_responses:
                raise CouncilInputError(
                    "Manual Comparison mode requires at least one pasted response."
                )
            manual_responses = [item.model_dump() for item in req.manual_responses]
            real_provider: tuple[str, str] | None = None
            if req.provider:
                provider, model = self.registry.resolve_model(req.provider, req.model)
                real_provider = (provider.provider_id, model)
                self.registry.require_connected(*real_provider)
                provider_summary = (
                    f"Manual import · {provider.provider_id} / {model} automatic review"
                )
            else:
                is_demo = True
                provider_summary = "Manual import · Demo-assisted review (simulated)"
            runtime = {
                "kind": "manual_real" if real_provider else "manual_demo",
                "manual_responses": manual_responses,
                "real_provider": real_provider,
            }
            title = req.title or _short_title(req.question, req.locale)
        elif req.mode == "demo":
            is_demo = True
            matched_case = match_demo_case(req.question, req.demo_case_id)
            if req.demo_case_id and req.demo_case_id not in {c["id"] for c in DEMO_CASES}:
                raise CouncilInputError(f"Unknown demo case: {req.demo_case_id}")
            demo_case_id = matched_case
            title = req.title or _short_title(req.question, req.locale)
            if matched_case:
                case_meta = next(item for item in DEMO_CASES if item["id"] == matched_case)
                title = req.title or _pick(
                    req.locale, case_meta["title"], case_meta["title_zh"]
                )
            provider_summary = "Demo simulation · council-demo-v1 · 8 simulated roles"
            runtime = {
                "kind": "demo_case" if matched_case else "demo_generic",
                "case_id": matched_case,
            }
        else:
            endpoints = self._build_endpoints(req)
            provider_summary = " · ".join(f"{p}/{m}" for p, m in endpoints)
            provider_summary += (
                " · single-model multi-agent"
                if req.mode == "single_model"
                else " · multi-model panel"
            )
            runtime = {"kind": "real", "endpoints": endpoints}
            title = req.title or _short_title(req.question, req.locale)

        session_id = f"ses_{uuid.uuid4().hex[:12]}"
        session = _base_session(
            session_id,
            req,
            profile,
            title=title,
            is_demo=is_demo,
            provider_summary=provider_summary,
            demo_case_id=demo_case_id,
        )
        session["budget"] = self._initial_budget(req)
        self._refresh_budget(session)
        self._runs[session_id] = session
        task = asyncio.create_task(
            self._run_managed(session, runtime), name=f"council-run-{session_id}"
        )
        self._tasks[session_id] = task
        task.add_done_callback(lambda _task: self._tasks.pop(session_id, None))
        return public_session_view(session)

    async def _run_managed(
        self, session: dict[str, Any], runtime: dict[str, Any]
    ) -> None:
        try:
            if runtime["kind"] in {"demo_case", "demo_generic", "manual_demo"}:
                await self._run_demo(session, runtime)
            elif runtime["kind"] == "manual_real":
                await self._run_manual_real(session, runtime)
            else:
                await self._run_real(session, runtime)
        except asyncio.CancelledError:
            raise
        except Exception as exc:  # final safety net: providers already sanitize details
            safe = self._safe_exception(exc)
            lock = self._locks[session["id"]]
            async with lock:
                current = self._runs.get(session["id"])
                if current is None:
                    return
                has_findings = any(
                    expert.get("findings")
                    for expert in current.get("experts", [])
                    if expert.get("archetype") != "chair"
                )
                current["status"] = "partial" if has_findings else "failed"
                current["partial"] = has_findings
                current["degraded"] = True
                current["degraded_reason"] = (
                    "Provider budget was exhausted before completion."
                    if isinstance(exc, BudgetExceeded)
                    else safe
                )
                current["current_stage"] = "failed"
                current["error"] = safe
                current["updated_at"] = utc_now()
                current["elapsed_ms"] = _elapsed_ms(current)
                for expert in current.get("experts", []):
                    if expert.get("status") in {
                        "invited",
                        "thinking",
                        "reviewing",
                    }:
                        expert["status"] = "error"
                        expert["error"] = safe
                reason = (
                    "budget_exhausted"
                    if isinstance(exc, BudgetExceeded)
                    else "orchestration_error"
                )
                self._set_stop_record(current, reason)
                _event(
                    current,
                    "error",
                    f"评估未能完成：{safe}",
                    f"Evaluation did not complete: {safe}",
                )
                self._checkpoint(current)

    def _safe_exception(self, exc: Exception) -> str:
        secrets = [
            self.settings.openai.api_key,
            self.settings.deepseek.api_key,
        ]
        return sanitize_provider_error(exc, secrets)

    @staticmethod
    def _trusted_sources() -> set[tuple[str, str]]:
        return {("user_input", "current_prompt")}

    def _ensure_terminal_finish(
        self,
        session: dict[str, Any],
        *,
        reason: str,
        round_number: int | None = None,
        rationale: str = "",
    ) -> None:
        locale = session.get("locale", "en")
        decisions = session.setdefault("adaptive_decisions", [])
        resolved_round = (
            int(round_number)
            if round_number is not None
            else int(session.get("rounds_completed", 0))
        )
        message = rationale or _pick(
            locale,
            f"The orchestration loop terminated ({reason}). No further provider call was fabricated.",
            f"编排循环已终止（{reason}）。系统没有伪造后续模型调用。",
        )
        if decisions and decisions[-1].get("decision") == "finish":
            decisions[-1]["terminal"] = True
            decisions[-1]["stop_reason"] = reason
            decisions[-1].setdefault("round", resolved_round)
            return
        decisions.append(
            {
                "id": f"adaptive-finish-{resolved_round}-{uuid.uuid4().hex[:5]}",
                "round": resolved_round,
                "decision": "finish",
                "rationale": message,
                "requests": [],
                "questions_for_user": [],
                "is_demo": bool(session.get("is_demo")),
                "terminal": True,
                "stop_reason": reason,
            }
        )

    def _set_stop_record(
        self,
        session: dict[str, Any],
        reason: str,
        *,
        round_number: int | None = None,
        duplicate_requests: int = 0,
        evidence_gain: int | None = None,
    ) -> None:
        resolved_round = (
            int(round_number)
            if round_number is not None
            else int(session.get("rounds_completed", 0))
        )
        gain = (
            int(evidence_gain)
            if evidence_gain is not None
            else int(session.get("_last_evidence_gain", 0))
        )
        session["stop_record"] = {
            "reason": reason,
            "round": resolved_round,
            "duplicate_requests": int(duplicate_requests),
            "evidence_gain": gain,
            "terminated_at": utc_now(),
        }
        self._ensure_terminal_finish(
            session,
            reason=reason,
            round_number=resolved_round,
        )

    def _record_model_call(
        self,
        session: dict[str, Any],
        expert: dict[str, Any] | None,
        entry: dict[str, Any],
    ) -> None:
        session.setdefault("model_calls", []).append(copy.deepcopy(entry))
        if expert is not None:
            expert.setdefault("model_calls", []).append(copy.deepcopy(entry))

    @staticmethod
    def _public_response_body(expert: dict[str, Any]) -> dict[str, Any]:
        finding = expert.get("findings") or {}
        evidence_items: list[dict[str, Any]] = []
        for item in finding.get("evidence") or []:
            if not isinstance(item, dict):
                continue
            anchor = item.get("anchor") if isinstance(item.get("anchor"), dict) else None
            public_anchor = (
                {
                    "source_type": text(anchor.get("source_type")),
                    "locator": text(anchor.get("locator")),
                }
                if anchor
                else None
            )
            evidence_items.append(
                {
                    "type": item.get("type"),
                    "claim": item.get("claim"),
                    "basis": item.get("basis"),
                    "verification_status": item.get("verification_status"),
                    "note": item.get("note", ""),
                    "anchor": public_anchor or {},
                }
            )
        body: dict[str, Any] = {
            "summary": finding.get("summary", ""),
            "key_points": finding.get("key_points", []),
            "evidence": evidence_items,
            "uncertainties": finding.get("uncertainties", []),
            "recommendations": finding.get("recommendations", []),
            "assumptions": finding.get("assumptions", []),
        }
        if expert.get("kind") == "manual" and expert.get("raw_response"):
            body["raw_response"] = expert["raw_response"]
        return body

    def _ensure_public_review_artifact(
        self,
        session: dict[str, Any],
        targets: list[dict[str, Any]],
        *,
        round_number: int = 1,
    ) -> dict[str, dict[str, Any]]:
        private_map = session.setdefault("_private_identity_map", {})
        artifact = session.setdefault("public_review_artifact", [])
        if private_map and artifact:
            return private_map
        population = [
            expert
            for expert in session.get("experts", [])
            if expert.get("archetype") != "chair"
        ]
        rng = random.SystemRandom()
        rng.shuffle(population)
        artifact_id = f"review-{session['id']}-r{round_number}"
        created_at = utc_now()
        target_ids = {target["id"] for target in targets}
        artifact = []
        for seat, expert in enumerate(population, start=1):
            alias = (
                f"Answer {chr(64 + seat)}"
                if seat <= 26
                else f"Anonymous {seat}"
            )
            private_map[alias] = {
                "alias": alias,
                "seat": seat,
                "expert_id": expert["id"],
                "expert_name": expert["name"],
                "role": expert["role"],
                "provider": expert.get("assigned_provider"),
                "model": expert.get("assigned_model"),
                "requested_provider": expert.get("requested_provider"),
                "requested_model": expert.get("requested_model"),
                "fallback_from": expert.get("fallback_from"),
            }
            if expert["id"] in target_ids:
                artifact.append(
                    {
                        "artifact_id": artifact_id,
                        "round": round_number,
                        "created_at": created_at,
                        "anonymous_id": alias,
                        "order": len(artifact) + 1,
                        "response": sanitize_public_response_body(
                            self._public_response_body(expert),
                            session.get("experts", []),
                        ),
                    }
                )
        session["public_review_artifact"] = artifact
        return private_map

    def _artifact_prompt_payloads(
        self,
        session: dict[str, Any],
        labels: list[str],
    ) -> dict[str, dict[str, Any]]:
        artifact_by_alias = {
            row["anonymous_id"]: row
            for row in session.get("public_review_artifact", [])
            if isinstance(row, dict)
        }
        payloads: dict[str, dict[str, Any]] = {}
        for label in labels:
            row = artifact_by_alias.get(label) or {}
            payloads[label] = {
                "label": label,
                **copy.deepcopy(row.get("response") or {}),
            }
        return payloads

    def _link_model_comparison_identity(self, session: dict[str, Any]) -> None:
        private_map = session.get("_private_identity_map") or {}
        rows = [
            row
            for row in private_map.values()
            if isinstance(row, dict)
        ]
        rows.sort(key=lambda row: int(row.get("seat", 0) or 0))
        for item in session.get("model_comparison", []):
            provider = item.get("provider")
            model = item.get("model")
            match = next(
                (
                    row
                    for row in rows
                    if row.get("requested_provider") == provider
                    and row.get("requested_model") == model
                ),
                None,
            ) or next(
                (
                    row
                    for row in rows
                    if row.get("provider") == provider
                    and row.get("model") == model
                ),
                None,
            )
            if match:
                item["alias"] = match.get("alias")
                item["expert_id"] = match.get("expert_id")
                item["expert_name"] = match.get("expert_name")
                item["role"] = match.get("role")
                item["fallback_from"] = match.get("fallback_from")
            item["masked"] = False

    def _add_private_identity_mapping(
        self, session: dict[str, Any], expert: dict[str, Any]
    ) -> str:
        private_map = session.setdefault("_private_identity_map", {})
        if not isinstance(private_map, dict):
            private_map = {}
            session["_private_identity_map"] = private_map
        for alias, row in private_map.items():
            if isinstance(row, dict) and row.get("expert_id") == expert["id"]:
                return alias
        used_aliases = set(private_map.keys())
        seat = len(private_map) + 1
        while True:
            alias = (
                f"Answer {chr(64 + seat)}"
                if seat <= 26
                else f"Anonymous {seat}"
            )
            if alias not in used_aliases:
                break
            seat += 1
        private_map[alias] = {
            "alias": alias,
            "seat": seat,
            "expert_id": expert["id"],
            "expert_name": expert["name"],
            "role": expert["role"],
            "provider": expert.get("assigned_provider"),
            "model": expert.get("assigned_model"),
            "requested_provider": expert.get("requested_provider"),
            "requested_model": expert.get("requested_model"),
            "fallback_from": expert.get("fallback_from"),
        }
        return alias

    # ---------- demo execution ----------

    def _profile_raw_text(self, profile: dict[str, Any]) -> str:
        values: list[str] = []
        for key in (
            "preferences",
            "priorities",
            "hard_constraints",
            "background",
            "current_stance",
        ):
            raw = profile.get(key)
            if isinstance(raw, list):
                values.extend(str(item) for item in raw)
            elif raw:
                values.append(str(raw))
        return " ".join(values)

    def _token_set(self, value: str) -> set[str]:
        lower = value.lower()
        latin = {
            token
            for token in re.findall(r"[a-z]{3,}", lower)
            if token not in {"the", "and", "for", "with", "that", "this", "from", "into"}
        }
        cjk = {
            lower[index : index + 2]
            for index in range(max(0, len(lower) - 1))
            if re.fullmatch(r"[\u3400-\u9fff]{2}", lower[index : index + 2])
        }
        return latin | cjk

    def _adapt_demo_personalisation(
        self,
        comparison: dict[str, Any],
        profile: dict[str, Any],
        mode: str,
        locale: str,
    ) -> dict[str, Any]:
        baseline = normalize_baseline_options(comparison.get("options", []))
        frozen = freeze_candidate_set(baseline, mode)
        allowed_ids: set[str] = set()
        allowed_ids.update(
            expert_id
            for item in baseline
            for expert_id in item.get("expert_support", [])
        )
        context_items = _profile_context_items(profile, mode, post_ranking=True)
        challenge_terms = (
            "challenge",
            "counter",
            "alternative",
            "risk",
            "reversib",
            "restrict",
            "质疑",
            "反例",
            "替代",
            "风险",
            "可逆",
            "限制",
        )
        if mode != "challenge_me" and not context_items:
            disclosure = (
                _pick(
                    locale,
                    "No stored personal context was authorised for this run. The frozen objective candidate set and rank were preserved without a personalisation call.",
                    "本次运行未授权使用已存个人背景。系统保留冻结的客观候选集与原始排序，未调用个性化重排。",
                )
                if mode == "objective_first"
                else _pick(
                    locale,
                    "No stored personal context was authorised for this run. The frozen objective candidate set and baseline rank were preserved without inventing a preference effect.",
                    "本次运行未授权使用已存个人背景。系统保留冻结的客观候选集与基准排序，没有虚构偏好效应。",
                )
            )
            return fallback_personalisation(
                mode,
                frozen,
                disclosure,
                before_label=text(comparison.get("before_label"), "Objective order"),
                after_label=_pick(
                    locale,
                    "After personalisation — baseline order retained (no authorised context)",
                    "个性化之后 — 保持基准排序（无授权背景）",
                ),
            )

        raw_context = self._profile_raw_text(profile)
        context_tokens = self._token_set(raw_context) if context_items else set()
        scored: list[tuple[float, int, dict[str, Any]]] = []
        for item in baseline:
            searchable = " ".join(
                [
                    str(item.get("label", "")),
                    str(item.get("summary", "")),
                    " ".join(str(x) for x in item.get("preference_fit", [])),
                    " ".join(str(x) for x in item.get("tradeoffs", [])),
                    str(item.get("preserved_reason", "")),
                ]
            ).lower()
            score = float(len(context_tokens & self._token_set(searchable)))
            if mode == "challenge_me" and any(
                term in searchable for term in challenge_terms
            ):
                score += 1.0
            scored.append((score, int(item.get("rank_before", 1)), item))

        if mode == "challenge_me" and not context_items:
            disclosure = _pick(
                locale,
                "No stored profile was authorised. This deterministic Demo re-ranking used only the disclosed trade-off and counter-case wording already in the preset. Every frozen option remains visible.",
                "未授权使用已存档案。此确定性 Demo 重排只使用预设中已披露的权衡与反例措辞；所有冻结选项均被保留。",
            )
            after_label = (
                _pick(
                    locale,
                    "After Challenge Me — trade-offs and counter-cases surfaced first",
                    "Challenge Me 之后 — 优先呈现权衡与反例",
                )
                if len({row[0] for row in scored}) > 1
                else _pick(
                    locale,
                    "After Challenge Me — no lexical risk difference detected; order retained",
                    "Challenge Me 之后 — 未发现词汇层面的风险差异，保持顺序",
                )
            )
        elif len({item[0] for item in scored}) == 1 and not (
            mode == "challenge_me" and any(item[0] > 0 for item in scored)
        ):
            return fallback_personalisation(
                mode,
                frozen,
                _pick(
                    locale,
                    "Authorised context was available, but this deterministic Demo ranker found no clear lexical overlap with the options. The order was left unchanged rather than inventing a preference effect; every option remains visible.",
                    "系统获得了授权背景，但此 Demo 确定性重排器没有发现其与选项存在明确的词汇匹配，因此保持顺序，没有虚构偏好效应；所有选项均被保留。",
                ),
                before_label=text(comparison.get("before_label"), "Objective order"),
                after_label=_pick(
                    locale,
                    "After personalisation — no evidence of preference overlap; order unchanged",
                    "个性化之后 — 未发现偏好与选项的明确匹配，排序保持不变",
                ),
            )
        else:
            disclosure = _pick(
                locale,
                "Demo personalisation uses deterministic lexical overlap with the authorised profile fields. It does not infer sensitive traits and never adds, removes, merges or replaces a frozen option.",
                "Demo 个性化只使用授权档案字段的确定性词汇重合，不推断敏感特征，并且绝不新增、删除、合并或替换冻结选项。",
            )
            after_label = _pick(
                locale,
                "After personalisation — authorised context applied transparently",
                "个性化之后 — 透明应用已授权背景",
            )

        if len({row[0] for row in scored}) > 1:
            scored.sort(key=lambda row: (-row[0], row[1]))
        else:
            scored.sort(key=lambda row: row[1])
        raw_options = []
        raw_changes = []
        for rank_after, (_score, _before, item) in enumerate(scored, start=1):
            raw_options.append(
                {
                    "id": item["id"],
                    "label": item["label"],
                    "rank_before": item["rank_before"],
                    "rank_after": rank_after,
                    "preference_fit": item.get("preference_fit", []),
                    "tradeoffs": item.get("tradeoffs", []),
                    "expert_support": item.get("expert_support", []),
                    "preserved_reason": item.get("preserved_reason", ""),
                }
            )
            if item["rank_before"] != rank_after:
                raw_changes.append(
                    {
                        "option_id": item["id"],
                        "from_rank": item["rank_before"],
                        "to_rank": rank_after,
                        "reason": (
                            _pick(
                                locale,
                                "Challenge Me promoted explicit trade-offs, risks and alternatives while retaining the frozen candidate set.",
                                "Challenge Me 优先呈现明确的权衡、风险与替代方案，同时保留冻结候选集。",
                            )
                            if mode == "challenge_me"
                            else _pick(
                                locale,
                                f"Re-ranked by transparent keyword overlap with the authorised preference context: '{raw_context[:160]}'. This is deterministic Demo ranking, not a model opinion.",
                                f"依据授权偏好上下文与选项的透明关键词重合度重排：“{raw_context[:160]}”。这是确定性 Demo 排序，不是模型意见。",
                            )
                        ),
                    }
                )
        raw = {
            "before_label": text(comparison.get("before_label"), "Objective order"),
            "after_label": after_label,
            "options": raw_options,
            "changes": raw_changes,
            "preserved": [
                _pick(
                    locale,
                    "All frozen candidate options remain visible; personalisation only reordered them.",
                    "所有冻结候选选项均保留可见；个性化仅调整其顺序。",
                )
            ],
            "disclosure": disclosure,
        }
        return normalize_personalisation(
            raw,
            mode,
            allowed_ids,
            frozen,
            context_note=(
                "Challenge Me preset trade-off and counter-case criteria"
                if mode == "challenge_me"
                else raw_context
            ),
        )

    def _demo_context_manifests(
        self,
        session: dict[str, Any],
        experts: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        locale = session["locale"]
        mode = session["personalization_mode"]
        profile = session.get("personalization_snapshot") or _initial_profile(mode)
        context = _profile_context_items(profile, mode, post_ranking=True)
        reference = _pick(
            locale,
            "Current task, role objectives and evaluation criteria",
            "当前任务、角色目标与评价标准",
        )
        withheld = _pick(
            locale,
            "Other experts' answers, model brands during blind review, and stored personal history",
            "其他专家回答、盲评中的模型品牌与已存个人历史",
        )
        manifests: list[dict[str, Any]] = [
            _manifest(
                "interpretation",
                "chair",
                [_pick(locale, "Current task only", "仅当前任务")],
                [_pick(locale, "Stored profile during Objective First interpretation", "Objective First 解释阶段的已存档案")],
                _pick(locale, "Prevent historical preferences from framing the task.", "防止历史偏好预先框定任务。"),
            ),
            _manifest(
                "expert_assembly",
                "chair",
                [
                    _pick(locale, "Current task and task interpretation", "当前任务与任务解释"),
                    _pick(locale, "Required permanent reviewer roles", "固定常驻评审角色"),
                ],
                [_pick(locale, "Stored personal biography", "已存个人背景")],
                _pick(locale, "Choose expertise from task demands rather than identity.", "根据任务需求而非身份选择专业能力。"),
            ),
        ]
        for expert in experts:
            if expert["archetype"] == "chair":
                continue
            if expert["archetype"] == "outsider":
                given = [reference]
                withheld_items = [
                    _pick(locale, "Stored personal history and preferences (Outsider is always isolated)", "已存个人历史与偏好（局外观察者始终隔离）"),
                    _pick(locale, "Other experts' answers", "其他专家回答"),
                ]
                reason = _pick(locale, "The Outsider must remain context-isolated.", "局外观察者必须保持上下文隔离。")
            elif mode in {"zero_context", "objective_first"}:
                given = [reference]
                withheld_items = [
                    _pick(locale, "All stored preferences, biography and past conversations", "所有已存偏好、背景与历史对话"),
                    _pick(locale, "Other experts' answers", "其他专家回答"),
                ]
                reason = _pick(locale, "Blind independent review uses current input only.", "盲评仅使用当前输入。")
            elif context:
                given = [reference, _pick(locale, "Explicitly authorised profile fields", "明确授权的档案字段")]
                withheld_items = [_pick(locale, "Other experts' answers and unapproved profile fields", "其他专家回答与未授权档案字段")]
                reason = _pick(locale, "Personalisation was explicitly selected and consented to.", "用户明确选择并同意启用个性化。")
            else:
                given = [reference]
                withheld_items = [_pick(locale, "Profile withheld because consent was not granted", "因未授权而隐藏个人档案"), _pick(locale, "Other experts' answers", "其他专家回答")]
                reason = _pick(locale, "No personal context was authorised.", "未授权任何个人背景。")
            manifests.append(
                _manifest(
                    f"independent:{expert['id']}",
                    expert["id"],
                    given,
                    withheld_items,
                    reason,
                )
            )
        for reviewer in experts:
            if reviewer["archetype"] not in {"explorer", "critic", "auditor", "outsider"}:
                continue
            manifests.append(
                _manifest(
                    f"cross_review:{reviewer['id']}",
                    reviewer["id"],
                    [_pick(locale, "Task, criteria and anonymised target answers", "任务、评价标准与匿名目标回答")],
                    [_pick(locale, "Author names, expert identities, model brands and personal history", "作者姓名、专家身份、模型品牌与个人历史")],
                    _pick(locale, "Anonymous cross-review reduces status and brand anchoring.", "匿名交叉评审降低身份与品牌锚定。"),
                )
            )
        manifests.extend(
            [
                _manifest(
                    "bias_audit",
                    "auditor",
                    [_pick(locale, "Task, anonymised answers and cross-review records", "任务、匿名回答与交叉评审记录")],
                    [_pick(locale, "Model brands and hidden preference history", "模型品牌与隐藏偏好历史")],
                    _pick(locale, "Audit evidence should be visible as text, not inferred from brands.", "偏见审查应基于文本证据，而非品牌推断。"),
                ),
                _manifest(
                    "adaptive_decision",
                    "chair",
                    [_pick(locale, "Findings, cross-reviews, bias audit and round bound", "发现、交叉评审、偏见审查与回合上限")],
                    [_pick(locale, "Objective-first stored preferences before post-hoc ranking", "后置排序之前的 Objective First 已存偏好")],
                    _pick(locale, "Decide from analytical gaps and disagreement.", "依据分析缺口与分歧决定下一阶段。"),
                ),
                _manifest(
                    "synthesis",
                    "chair",
                    [_pick(locale, "Structured findings, reviews, bias audit and supplemental rounds", "结构化发现、评审、偏见审查与补充回合")],
                    [_pick(locale, "Stored preferences until the separate ranking stage", "独立排序阶段之前的已存偏好")],
                    _pick(locale, "Protect the objective synthesis from preference-driven selection.", "防止偏好驱动选择干扰客观综合。"),
                ),
            ]
        )
        if mode != "zero_context":
            manifests.append(
                _manifest(
                    "personalisation_ranking",
                    "ranking_stage",
                    context
                    if context
                    else [_pick(locale, "No authorised personal fields; Demo preset lens disclosed", "无授权个人字段；已披露的 Demo 预设视角")],
                    [_pick(locale, "Unapproved biography, past conversations and inferred sensitive traits", "未授权背景、历史对话与推断的敏感特征")],
                    _pick(locale, "Preference weighting occurs only after objective findings and never deletes options.", "偏好加权只发生在客观发现之后，且不删除任何选项。"),
                )
            )
        return manifests

    async def _run_demo(
        self, session: dict[str, Any], runtime: dict[str, Any]
    ) -> None:
        session_id = session["id"]
        lock = self._locks[session_id]
        delay = self.settings.demo_delay
        async with lock:
            current = self._runs.get(session_id)
            if current is None:
                return
            session = current
            locale = session["locale"]
            kind = runtime["kind"]
            if kind == "manual_demo":
                criteria = [
                    _pick(locale, "Coverage of the question", "对问题的覆盖范围"),
                    _pick(locale, "Evidence and source clarity", "证据与来源清晰度"),
                    _pick(locale, "Reasoning and trade-offs", "推理与权衡"),
                    _pick(locale, "Uncertainty and limits", "不确定性与边界"),
                    _pick(locale, "Actionability and human agency", "可行动性与用户自主"),
                ]
                content = build_manual_demo_content(
                    session["question"],
                    runtime["manual_responses"],
                    criteria,
                    locale,
                    session["personalization_mode"],
                )
            elif kind == "demo_case":
                content = get_demo_content(runtime["case_id"], locale)
            else:
                content = build_generic_demo_content(
                    session["question"],
                    locale,
                    session["mode"],
                    session["personalization_mode"],
                    session.get("personalization_snapshot") or {},
                )

            session["status"] = "running"
            session["updated_at"] = utc_now()
            session["elapsed_ms"] = _elapsed_ms(session)
            self._checkpoint(session)
            await self._finish_demo_stages(session, content, locale, delay)

    # ---------- real provider helpers ----------

    async def _call_json(
        self,
        provider: OpenAICompatibleProvider,
        model: str,
        *,
        system_prompt: str,
        user_prompt: str,
        schema_name: str,
        max_tokens: int | None = None,
        on_attempt: Callable[[], None] | None = None,
    ) -> ProviderResult:
        started = time.perf_counter()
        try:
            return await provider.generate_json(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                schema_name=schema_name,
                model=model,
                max_tokens=max_tokens,
                on_attempt=on_attempt,
            )
        except JSONParseError as first_error:
            repair_prompt = (
                user_prompt
                + "\n\nIMPORTANT: Your previous response was not valid JSON. "
                "Return ONLY one valid JSON object matching the requested schema. "
                "Do not add Markdown fences, commentary or extra keys."
            )
            try:
                repaired = await provider.generate_json(
                    system_prompt=system_prompt,
                    user_prompt=repair_prompt,
                    schema_name=schema_name,
                    model=model,
                    max_tokens=max_tokens,
                    on_attempt=on_attempt,
                )
            except BudgetExceeded as exc:
                exc.usage = first_error.usage
                exc.estimated_cost = first_error.estimated_cost
                exc.attempts = first_error.attempts
                raise
            except ProviderError as second_error:
                second_error.attempts = first_error.attempts + second_error.attempts
                second_error.usage = {
                    key: int(first_error.usage.get(key, 0))
                    + int(second_error.usage.get(key, 0))
                    for key in {
                        *first_error.usage.keys(),
                        *second_error.usage.keys(),
                    }
                }
                if (
                    first_error.estimated_cost is not None
                    and second_error.estimated_cost is not None
                ):
                    second_error.estimated_cost = (
                        first_error.estimated_cost + second_error.estimated_cost
                    )
                else:
                    second_error.estimated_cost = None
                raise
            combined_usage = {
                key: int(first_error.usage.get(key, 0))
                + int(repaired.usage.get(key, 0))
                for key in {*first_error.usage.keys(), *repaired.usage.keys()}
            }
            if (
                first_error.estimated_cost is not None
                and repaired.estimated_cost is not None
            ):
                combined_cost = first_error.estimated_cost + repaired.estimated_cost
            else:
                combined_cost = None
            return ProviderResult(
                data=repaired.data,
                raw_text=repaired.raw_text,
                latency_ms=max(
                    repaired.latency_ms,
                    int((time.perf_counter() - started) * 1000),
                ),
                usage=combined_usage,
                provider=repaired.provider,
                model=repaired.model,
                estimated_cost=combined_cost,
                currency=repaired.currency,
                is_demo=repaired.is_demo,
                attempts=first_error.attempts + repaired.attempts,
            )

    async def _call_role(
        self,
        session: dict[str, Any],
        expert: dict[str, Any],
        endpoints: list[tuple[str, str]],
        *,
        system_prompt: str,
        user_prompt: str,
        schema_name: str,
        max_tokens: int | None = None,
    ) -> ProviderResult:
        requested_provider = expert.setdefault(
            "requested_provider", expert["assigned_provider"]
        )
        requested_model = expert.setdefault(
            "requested_model", expert["assigned_model"]
        )
        expert.setdefault("model_calls", [])
        requested = (str(requested_provider), str(requested_model))
        primary = (expert["assigned_provider"], expert["assigned_model"])
        ordered: list[tuple[str, str]] = []
        if primary in endpoints:
            ordered.append(primary)
        for endpoint in endpoints:
            if endpoint not in ordered:
                ordered.append(endpoint)
        errors: list[str] = []
        secrets = [self.settings.openai.api_key, self.settings.deepseek.api_key]
        for attempt_index, (provider_id, model) in enumerate(ordered):
            started = time.perf_counter()
            try:
                provider, resolved_model = self.registry.resolve_model(provider_id, model)
                result = await self._call_json(
                    provider,
                    resolved_model,
                    system_prompt=system_prompt,
                    user_prompt=user_prompt,
                    schema_name=schema_name,
                    max_tokens=max_tokens,
                    on_attempt=lambda: self._reserve_provider_call(session),
                )
                is_fallback = (result.provider, result.model) != requested
                fallback_from = (
                    f"{requested[0]}/{requested[1]}" if is_fallback else None
                )
                if is_fallback:
                    expert["fallback_from"] = fallback_from
                self._settle_provider_call(
                    session,
                    attempts=1,
                    usage=result.usage,
                    estimated_cost=result.estimated_cost,
                )
                self._record_model_call(
                    session,
                    expert,
                    {
                        "stage": schema_name,
                        "requested_provider": requested[0],
                        "requested_model": requested[1],
                        "actual_provider": result.provider,
                        "actual_model": result.model,
                        "status": "ok",
                        "fallback_from": fallback_from,
                        "attempts": result.attempts,
                        "latency_ms": result.latency_ms,
                        "usage": result.usage,
                        "estimated_cost": result.estimated_cost,
                        "error": None,
                    },
                )
                if is_fallback:
                    _event(
                        session,
                        "session",
                        f"{expert['name']} 的请求模型 {requested[0]}/{requested[1]} 不可用，已切换到回退模型 {result.provider}/{result.model}。",
                        f"{expert['name']}'s requested model {requested[0]}/{requested[1]} was unavailable; using recorded fallback {result.provider}/{result.model}.",
                        actor_id=expert["id"],
                    )
                return result
            except BudgetExceeded as exc:
                usage = getattr(exc, "usage", {}) or {}
                cost = getattr(exc, "estimated_cost", None)
                attempts = int(getattr(exc, "attempts", 0) or 0)
                if attempts > 0:
                    self._settle_provider_call(
                        session,
                        attempts=1,
                        usage=usage,
                        estimated_cost=cost,
                    )
                    self._record_model_call(
                        session,
                        expert,
                        {
                            "stage": schema_name,
                            "requested_provider": requested[0],
                            "requested_model": requested[1],
                            "actual_provider": provider_id,
                            "actual_model": model,
                            "status": "error",
                            "fallback_from": None,
                            "attempts": attempts,
                            "latency_ms": max(
                                1, int((time.perf_counter() - started) * 1000)
                            ),
                            "usage": usage,
                            "estimated_cost": cost,
                            "error": "Provider budget was exhausted before the next retry or repair attempt.",
                        },
                    )
                raise
            except Exception as exc:
                safe = sanitize_provider_error(exc, secrets)
                errors.append(f"{provider_id}/{model}: {safe}")
                attempts = int(getattr(exc, "attempts", 1) or 1)
                usage = getattr(exc, "usage", {}) or {}
                cost = getattr(exc, "estimated_cost", None)
                self._settle_provider_call(
                    session,
                    attempts=1,
                    usage=usage,
                    estimated_cost=cost,
                )
                self._record_model_call(
                    session,
                    expert,
                    {
                        "stage": schema_name,
                        "requested_provider": requested[0],
                        "requested_model": requested[1],
                        "actual_provider": provider_id,
                        "actual_model": model,
                        "status": "error",
                        "fallback_from": None,
                        "attempts": attempts,
                        "latency_ms": max(
                            1, int((time.perf_counter() - started) * 1000)
                        ),
                        "usage": usage,
                        "estimated_cost": cost,
                        "error": safe,
                    },
                )
                _event(
                    session,
                    "error",
                    f"{expert['name']} 调用 {provider_id}/{model} 失败：{safe}",
                    f"{expert['name']} failed on {provider_id}/{model}: {safe}",
                    actor_id=expert["id"],
                )
        raise ProviderError("; ".join(errors) or "No configured provider endpoint worked.")

    def _apply_result_metadata(
        self, expert: dict[str, Any], result: ProviderResult
    ) -> None:
        requested_provider = expert.setdefault(
            "requested_provider", expert.get("assigned_provider")
        )
        requested_model = expert.setdefault(
            "requested_model", expert.get("assigned_model")
        )
        expert["assigned_provider"] = result.provider
        expert["assigned_model"] = result.model
        if (requested_provider, requested_model) != (
            result.provider,
            result.model,
        ):
            expert["fallback_from"] = (
                f"{requested_provider}/{requested_model}"
            )
        expert["response_time_ms"] = result.latency_ms
        expert["usage"] = result.usage
        if result.estimated_cost is not None:
            expert["estimated_cost"] = round(result.estimated_cost, 6)
            expert["currency"] = result.currency
        expert["is_demo"] = False

    def _real_context_manifests(
        self,
        session: dict[str, Any],
        experts: list[dict[str, Any]],
        endpoints: list[tuple[str, str]],
    ) -> list[dict[str, Any]]:
        locale = session["locale"]
        mode = session["personalization_mode"]
        profile = session.get("personalization_snapshot") or _initial_profile(mode)
        post_context = _profile_context_items(profile, mode, post_ranking=True)
        mode_uses_context = mode in {"personalised", "challenge_me"} and bool(post_context)
        manifests: list[dict[str, Any]] = [
            _manifest(
                "interpretation",
                "chair",
                [
                    _pick(locale, "Current task", "当前任务"),
                    *(
                        [_pick(locale, "Explicitly authorised profile fields", "明确授权的档案字段")]
                        if mode_uses_context
                        else []
                    ),
                ],
                [
                    _pick(
                        locale,
                        "Unapproved profile/history"
                        if mode_uses_context
                        else "Stored profile and prior conversations",
                        "未授权档案/历史"
                        if mode_uses_context
                        else "已存个人档案与历史对话",
                    )
                ],
                _pick(
                    locale,
                    "Current requirements are separated from historical preferences.",
                    "当前要求与历史偏好被明确区分。",
                ),
            ),
            _manifest(
                "expert_assembly",
                "chair",
                [
                    _pick(locale, "Current task and interpretation", "当前任务与解释"),
                    _pick(locale, "Available configured model endpoints", "已配置的模型端点"),
                ],
                [_pick(locale, "Personal biography", "个人背景")],
                _pick(locale, "Expertise is selected from task needs.", "依据任务需求选择专业能力。"),
            ),
        ]
        for expert in experts:
            if expert["archetype"] == "chair":
                continue
            if expert["kind"] == "manual":
                manifests.append(
                    _manifest(
                        f"independent:{expert['id']}",
                        expert["id"],
                        [_pick(locale, "Its own user-submitted text only", "仅自身用户提交文本")],
                        [_pick(locale, "Other answers and all model generation", "其他回答与一切模型生成")],
                        _pick(locale, "Manual responses are stored as submitted, not generated.", "手动回答按提交原样保存，不由模型生成。"),
                    )
                )
                continue
            if expert["archetype"] == "outsider":
                given = [_pick(locale, "Current task, criteria and role objectives", "当前任务、标准与角色目标")]
                withheld = [
                    _pick(locale, "All personal history and authorised profile fields", "全部个人历史与授权档案字段"),
                    _pick(locale, "Peer answers", "同伴回答"),
                ]
                reason = _pick(locale, "Outsider is permanently context-isolated.", "局外观察者永久隔离个人背景。")
            elif mode in {"zero_context", "objective_first"}:
                given = [_pick(locale, "Current task, criteria and role objectives", "当前任务、标准与角色目标")]
                withheld = [
                    _pick(locale, "Stored profile, preferences and prior conversations", "已存档案、偏好与历史对话"),
                    _pick(locale, "Peer answers", "同伴回答"),
                ]
                reason = _pick(locale, "Blind round uses current input only.", "盲评回合只使用当前输入。")
            elif post_context:
                given = [
                    _pick(locale, "Current task, criteria and role objectives", "当前任务、标准与角色目标"),
                    _pick(locale, "Only the profile fields marked consent_to_use", "仅标记 consent_to_use 的档案字段"),
                ]
                withheld = [
                    _pick(locale, "Unapproved context and peer answers", "未授权背景与同伴回答"),
                ]
                reason = _pick(locale, "The selected mode and consent flag authorise personal context.", "所选模式与同意标记授权使用个人背景。")
            else:
                given = [_pick(locale, "Current task, criteria and role objectives", "当前任务、标准与角色目标")]
                withheld = [
                    _pick(locale, "Profile withheld because consent_to_use is false", "因 consent_to_use 为 false 而隐藏档案"),
                    _pick(locale, "Peer answers", "同伴回答"),
                ]
                reason = _pick(locale, "Personalisation cannot use unapproved data.", "个性化不得使用未授权数据。")
            manifests.append(
                _manifest(
                    f"independent:{expert['id']}",
                    expert["id"],
                    given,
                    withheld,
                    reason,
                )
            )
        for reviewer in experts:
            if reviewer["archetype"] not in {"explorer", "critic", "auditor", "outsider"}:
                continue
            manifests.append(
                _manifest(
                    f"cross_review:{reviewer['id']}",
                    reviewer["id"],
                    [_pick(locale, "Task, criteria and shuffled anonymised answers", "任务、标准与随机排序的匿名回答")],
                    [_pick(locale, "Names, model brands, personal context and other answers", "姓名、模型品牌、个人背景与其他回答")],
                    _pick(locale, "Cross-review is anonymous and order-randomised.", "交叉评审匿名且随机排序。"),
                )
            )
        manifests.extend(
            [
                _manifest(
                    "bias_audit",
                    "auditor",
                    [_pick(locale, "Task, anonymised answers and cross-reviews", "任务、匿名回答与交叉评审")],
                    [_pick(locale, "Model brands and personal context", "模型品牌与个人背景")],
                    _pick(locale, "Audit uses textual evidence only.", "偏见审查仅依据文本证据。"),
                ),
                _manifest(
                    "adaptive_decision",
                    "chair",
                    [_pick(locale, "Findings, reviews, bias audit and round bound", "发现、评审、偏见审查与回合上限")],
                    [_pick(locale, "Stored personal context for Objective First", "Objective First 的已存个人背景")],
                    _pick(locale, "Follow-up is allowed only when it adds material evidence.", "只有能增加重要证据时才允许补充评估。"),
                ),
                _manifest(
                    "synthesis",
                    "chair",
                    [_pick(locale, "Structured findings, reviews, audit and supplemental rounds", "结构化发现、评审、审查与补充回合")],
                    [_pick(locale, "Personal context until the separate preference ranking", "独立偏好排序之前的个人背景")],
                    _pick(locale, "Objective synthesis precedes preference weighting.", "客观综合先于偏好加权。"),
                ),
            ]
        )
        if post_context:
            manifests.append(
                _manifest(
                    "personalisation_ranking",
                    "chair",
                    post_context,
                    [_pick(locale, "Unapproved fields, inferred sensitive traits and past conversations", "未授权字段、推断的敏感特征与历史对话")],
                    _pick(locale, "Apply authorised preferences only to ranking and retain every option.", "仅将授权偏好用于排序并保留全部选项。"),
                )
            )
        return manifests

    def _normalize_domain_specs(
        self,
        raw_panel: dict[str, Any],
        locale: str,
        endpoints: list[tuple[str, str]],
    ) -> tuple[list[dict[str, Any]], str]:
        raw = raw_panel.get("domain_experts")
        rows = raw[:3] if isinstance(raw, list) else []
        fallback_roles = [
            {
                "name": _pick(locale, "IRIS CALLOW", "IRIS CALLOW"),
                "role": _pick(locale, "Domain Systems Analyst", "领域系统分析师"),
                "expertise": _pick(locale, "Domain constraints; option architecture; systems effects", "领域约束；选项架构；系统效应").split("; "),
                "objectives": [
                    _pick(locale, "Map the task's domain constraints and viable options", "梳理任务领域约束与可行选项"),
                    _pick(locale, "Test how options interact with real conditions", "检验选项如何与真实条件互动"),
                ],
                "selection_reason": _pick(locale, "Adds domain-structure analysis.", "补充领域结构分析。"),
            },
            {
                "name": _pick(locale, "REN ATLAS", "REN ATLAS"),
                "role": _pick(locale, "Evidence & Methods Specialist", "证据与方法专家"),
                "expertise": _pick(locale, "Research methods; evidence quality; uncertainty", "研究方法；证据质量；不确定性").split("; "),
                "objectives": [
                    _pick(locale, "Define credible evidence and observable outcomes", "定义可信证据与可观察结果"),
                    _pick(locale, "Separate verified facts from inference", "区分已核实事实与推论"),
                ],
                "selection_reason": _pick(locale, "Adds methodological scrutiny.", "补充方法学审查。"),
            },
            {
                "name": _pick(locale, "NOA FIELD", "NOA FIELD"),
                "role": _pick(locale, "Human Context & Implementation Specialist", "人类语境与实施专家"),
                "expertise": _pick(locale, "Stakeholders; behaviour; implementation; equity", "利益相关者；行为；实施；公平").split("; "),
                "objectives": [
                    _pick(locale, "Expose stakeholder and behavioural consequences", "揭示利益相关者与行为后果"),
                    _pick(locale, "Check feasibility, accessibility and human agency", "检查可行性、可及性与用户自主"),
                ],
                "selection_reason": _pick(locale, "Adds human-context and implementation scrutiny.", "补充人类语境与实施审查。"),
            },
        ]
        while len(rows) < 3:
            rows.append(fallback_roles[len(rows)])
        accents = ["moss", "ochre", "burgundy"]
        experts: list[dict[str, Any]] = []
        for index, item in enumerate(rows, start=1):
            record = item if isinstance(item, dict) else {}
            fallback = fallback_roles[index - 1]
            name = text(record.get("name"), fallback["name"]).strip()[:100]
            role = text(record.get("role"), fallback["role"]).strip()[:140]
            expertise = [
                item.strip()[:160]
                for item in (
                    record.get("expertise")
                    if isinstance(record.get("expertise"), list)
                    else fallback["expertise"]
                )
                if isinstance(item, str) and item.strip()
            ][:8]
            objectives = [
                item.strip()[:300]
                for item in (
                    record.get("objectives")
                    if isinstance(record.get("objectives"), list)
                    else fallback["objectives"]
                )
                if isinstance(item, str) and item.strip()
            ][:8]
            endpoint = endpoints[(index - 1) % len(endpoints)]
            initials = "".join(
                part[0] for part in re.findall(r"[A-Za-z0-9\u3400-\u9fff]+", name)[:2]
            ).upper() or f"D{index}"
            experts.append(
                _ensure_expert_provenance(
                    {
                    "id": f"domain-{index}",
                    "name": name,
                    "role": role,
                    "kind": "domain",
                    "archetype": f"domain_specialist_{index}",
                    "initials": initials[:2],
                    "accent": accents[index - 1],
                    "expertise": expertise or fallback["expertise"],
                    "objectives": objectives or fallback["objectives"],
                    "assigned_provider": endpoint[0],
                    "assigned_model": endpoint[1],
                    "status": "invited",
                    "selection_reason": text(
                        record.get("selection_reason"), fallback["selection_reason"]
                    )[:500],
                    "context_received": [],
                    "is_demo": False,
                    }
                )
            )
        rationale = text(
            raw_panel.get("panel_rationale"),
            _pick(
                locale,
                "Three complementary domain roles were assembled with four permanent reviewers and the Chair.",
                "系统组建了三位互补领域专家、四位常驻评审与主席。",
            ),
        )
        return experts, rationale

    def _assemble_real_experts(
        self,
        domain_experts: list[dict[str, Any]],
        endpoints: list[tuple[str, str]],
        locale: str,
    ) -> list[dict[str, Any]]:
        experts = list(domain_experts)
        permanent = [localize(spec, locale) for spec in permanent_specs()]
        offset = len(domain_experts)
        for index, spec in enumerate(permanent):
            endpoint = endpoints[(offset + index) % len(endpoints)]
            item = dict(spec)
            item.update(
                {
                    "assigned_provider": endpoint[0],
                    "assigned_model": endpoint[1],
                    "status": "invited",
                    "context_received": [],
                    "is_demo": False,
                }
            )
            _ensure_expert_provenance(item)
            experts.append(item)
        chair = localize(
            {
                "id": "chair",
                "name": "Sora Bell",
                "role": {"en": "The Chair", "zh": "主席"},
                "kind": "permanent",
                "archetype": "chair",
                "initials": "SB",
                "accent": "ink",
                "expertise": {
                    "en": ["Deliberation design", "Synthesis and conflict mapping"],
                    "zh": ["审议流程设计", "综合分析与冲突整理"],
                },
                "objectives": {
                    "en": ["Preserve reasoned disagreement", "Decide whether another round adds value"],
                    "zh": ["保留有依据的分歧", "判断补充评估是否真正增加价值"],
                },
                "selection_reason": {
                    "en": "Coordinates the panel and synthesises without majority voting.",
                    "zh": "协调专家团队，并在不诉诸多数投票的前提下综合报告。",
                },
            },
            locale,
        )
        chair_endpoint = endpoints[0]
        chair.update(
            {
                "assigned_provider": chair_endpoint[0],
                "assigned_model": chair_endpoint[1],
                "status": "invited",
                "context_received": [],
                "is_demo": False,
            }
        )
        _ensure_expert_provenance(chair)
        experts.append(chair)
        return experts

    def _anonymized_payloads(
        self,
        targets: list[dict[str, Any]],
        *,
        fixed_order: list[dict[str, Any]] | None = None,
    ) -> tuple[list[str], dict[str, str], dict[str, dict[str, Any]]]:
        ordered = list(fixed_order if fixed_order is not None else targets)
        labels = [f"Answer {chr(65 + index)}" for index in range(len(ordered))]
        label_to_id = {
            label: target["id"] for label, target in zip(labels, ordered, strict=True)
        }
        payloads: dict[str, dict[str, Any]] = {}
        for label, target in zip(labels, ordered, strict=True):
            finding = target.get("findings") or {}
            payload: dict[str, Any] = {
                "label": label,
                "summary": finding.get("summary", ""),
                "key_points": finding.get("key_points", []),
                "evidence": [
                    {
                        "type": item.get("type"),
                        "claim": item.get("claim"),
                        "basis": item.get("basis"),
                        "verification_status": item.get("verification_status"),
                        "note": item.get("note", ""),
                    }
                    for item in finding.get("evidence", [])
                ],
                "uncertainties": finding.get("uncertainties", []),
                "recommendations": finding.get("recommendations", []),
                "assumptions": finding.get("assumptions", []),
            }
            if target.get("kind") == "manual" and target.get("raw_response"):
                payload["raw_response"] = target["raw_response"]
            payloads[label] = payload
        return labels, label_to_id, payloads

    async def _perform_cross_reviews(
        self,
        session: dict[str, Any],
        reviewers: list[dict[str, Any]],
        targets: list[dict[str, Any]],
        endpoints: list[tuple[str, str]],
        *,
        question: str,
        criteria: list[str],
        round_number: int = 1,
    ) -> list[dict[str, Any]]:
        locale = session["locale"]
        successful_targets = [
            target
            for target in targets
            if target.get("findings") and target.get("status") != "error"
        ]
        if not successful_targets or not reviewers:
            return []
        private_map = self._ensure_public_review_artifact(
            session, successful_targets, round_number=round_number
        )
        id_to_alias = {
            row["expert_id"]: alias
            for alias, row in private_map.items()
            if isinstance(row, dict) and row.get("expert_id")
        }
        label_to_id = {
            alias: row["expert_id"]
            for alias, row in private_map.items()
            if isinstance(row, dict) and row.get("expert_id")
        }
        available_labels = [
            row["anonymous_id"]
            for row in session.get("public_review_artifact", [])
            if isinstance(row, dict) and row.get("anonymous_id")
        ]
        rng = random.SystemRandom()
        target_by_id = {target["id"]: target for target in successful_targets}
        reviewer_labels: dict[str, list[str]] = {}
        for reviewer_index, reviewer in enumerate(reviewers):
            candidates = [
                label
                for label in available_labels
                if label_to_id[label] != reviewer["id"]
            ]
            if not candidates:
                continue
            rng.shuffle(candidates)
            selected_labels = candidates[: min(2, len(candidates))]
            reviewer_labels[reviewer["id"]] = selected_labels
            reviewer["status"] = "reviewing"
            reviewer["context_received"] = [
                _pick(
                    locale,
                    f"Anonymous targets: {', '.join(selected_labels)}",
                    f"匿名目标：{', '.join(selected_labels)}",
                )
            ]
        session["updated_at"] = utc_now()
        self._checkpoint(session)

        async def run_one(reviewer: dict[str, Any]) -> tuple[dict[str, Any], Any]:
            selected_labels_for_reviewer = reviewer_labels.get(reviewer["id"], [])
            payloads = self._artifact_prompt_payloads(
                session, selected_labels_for_reviewer
            )
            selected = [
                payloads[label] for label in selected_labels_for_reviewer
            ]
            system_prompt, user_prompt = cross_review_prompt(
                question,
                criteria,
                reviewer,
                selected,
                locale,
            )
            try:
                result = await self._call_role(
                    session,
                    reviewer,
                    endpoints,
                    system_prompt=system_prompt,
                    user_prompt=user_prompt,
                    schema_name="cross_review",
                    max_tokens=min(self.settings.max_tokens, 2200),
                )
                return reviewer, result
            except BudgetExceeded as exc:
                return reviewer, exc
            except Exception as exc:
                return reviewer, exc

        outcomes = await asyncio.gather(
            *(
                run_one(reviewer)
                for reviewer in reviewers
                if reviewer_labels.get(reviewer["id"])
            )
        )
        collected: list[dict[str, Any]] = []
        for reviewer, outcome in outcomes:
            if isinstance(outcome, BudgetExceeded):
                session["degraded"] = True
                session["degraded_reason"] = (
                    "Provider budget exhausted during cross-review."
                )
                self._checkpoint(session)
                raise outcome
            if isinstance(outcome, Exception):
                safe = self._safe_exception(outcome)
                reviewer["status"] = "error"
                reviewer["error"] = safe
                _event(
                    session,
                    "error",
                    f"{reviewer['name']} 的交叉评审失败：{safe}",
                    f"{reviewer['name']}'s cross-review failed: {safe}",
                    actor_id=reviewer["id"],
                )
                continue
            self._apply_result_metadata(reviewer, outcome)
            selected_labels = reviewer_labels[reviewer["id"]]
            selected_map = {
                label: {
                    "target_expert_id": label_to_id[label],
                    "target_text": json.dumps(
                        self._artifact_prompt_payloads(session, [label])[label],
                        ensure_ascii=False,
                    ),
                }
                for label in selected_labels
            }
            try:
                reviews = normalize_cross_reviews(
                    outcome.data,
                    reviewer,
                    selected_map,
                    round_number,
                    f"cr-{round_number}-{reviewer['id']}",
                )
            except Exception as exc:
                safe = self._safe_exception(exc)
                reviewer["status"] = "error"
                reviewer["error"] = safe
                _event(
                    session,
                    "error",
                    f"{reviewer['name']} 返回了无效交叉评审结构：{safe}",
                    f"{reviewer['name']} returned invalid cross-review structure: {safe}",
                    actor_id=reviewer["id"],
                )
                continue
            collected.extend(reviews)
            reviewer["status"] = "complete"
            _event(
                session,
                "cross_review",
                f"{reviewer['name']} 完成 {len(reviews)} 条匿名交叉评审。",
                f"{reviewer['name']} completed {len(reviews)} anonymous cross-reviews.",
                actor_id=reviewer["id"],
            )
        session["cross_reviews"].extend(collected)
        annotate_cross_review_anchors(session)
        session["relations"] = _relations_from_reviews(
            collected, session.get("relations", []), locale
        )
        for review in collected:
            target = target_by_id.get(review["target_expert_id"])
            if target and (
                review["stance"] == "challenge"
                or any(
                    flag.get("severity") == "material"
                    and flag.get("anchor_valid") is not False
                    for flag in review["flags"]
                )
            ):
                target["status"] = "challenged"
        if not collected:
            session["degraded"] = True
            session["degraded_reason"] = (
                "Cross-review stage degraded: all reviewer calls failed or returned invalid structured output."
            )
            session.setdefault("stage_states", {})["cross_review"] = "degraded"
            _event(
                session,
                "error",
                "所有交叉评审均失败；系统将阶段标为降级，未伪造评审。",
                "All cross-reviews failed; the stage is marked degraded and no review was fabricated.",
            )
        else:
            session.setdefault("stage_states", {})["cross_review"] = "complete"
        session["updated_at"] = utc_now()
        self._checkpoint(session)
        return collected

    async def _perform_bias_audit(
        self,
        session: dict[str, Any],
        auditor: dict[str, Any] | None,
        targets: list[dict[str, Any]],
        endpoints: list[tuple[str, str]],
        *,
        question: str,
    ) -> dict[str, Any]:
        locale = session["locale"]
        if auditor is None:
            audit = unavailable_bias_audit("No Auditor role exists in this session.")
            session["bias_audit"] = audit
            session["degraded"] = True
            session["degraded_reason"] = "Bias audit unavailable: no Auditor role exists."
            self._checkpoint(session)
            return audit
        if auditor.get("status") == "error" or auditor.get("error"):
            audit = unavailable_bias_audit(
                auditor.get("error")
                or "The Auditor's independent assessment failed; no separate bias call was attempted."
            )
            auditor["status"] = "error"
            session["bias_audit"] = audit
            session["degraded"] = True
            session["degraded_reason"] = (
                "Bias audit unavailable because the Auditor's independent assessment failed."
            )
            session["updated_at"] = utc_now()
            _event(
                session,
                "error",
                "审计员独立评估失败，偏见审查 8 项均标为证据不足；未再次调用其模型。",
                "The Auditor's independent call failed; all eight bias checks are marked insufficient evidence without a second call.",
                actor_id=auditor["id"],
            )
            self._checkpoint(session)
            return audit
        auditor["status"] = "reviewing"
        session["current_stage"] = "bias_audit"
        session["updated_at"] = utc_now()
        self._checkpoint(session)
        successful_targets = [
            target
            for target in targets
            if target.get("findings") and target.get("status") != "error"
        ]
        private_map = self._ensure_public_review_artifact(
            session, successful_targets
        )
        id_to_alias = {
            row["expert_id"]: alias
            for alias, row in private_map.items()
            if isinstance(row, dict) and row.get("expert_id")
        }
        target_ids = {target["id"] for target in successful_targets}
        anonymized_answers = [
            copy.deepcopy(row)
            for row in session.get("public_review_artifact", [])
            if isinstance(row, dict)
            and row.get("anonymous_id")
            and any(
                private_map.get(row["anonymous_id"], {}).get("expert_id")
                == target_id
                for target_id in target_ids
            )
        ]
        compact_reviews = [
            {
                "reviewer_alias": id_to_alias.get(
                    review.get("reviewer_id"), "anonymous-reviewer"
                ),
                "target_alias": review.get("target_label"),
                "stance": review["stance"],
                "summary": review["summary"],
                "flags": [
                    {
                        key: flag.get(key)
                        for key in (
                            "type",
                            "target_claim",
                            "critique",
                            "severity",
                            "anchor_valid",
                            "anchor_status",
                        )
                        if key in flag
                    }
                    for flag in review.get("flags", [])
                ],
            }
            for review in session.get("cross_reviews", [])
            if review.get("round", 1) == 1
        ]
        system_prompt, user_prompt = bias_audit_prompt(
            question,
            anonymized_answers,
            compact_reviews,
            locale,
        )
        try:
            result = await self._call_role(
                session,
                auditor,
                endpoints,
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                schema_name="bias_audit",
                max_tokens=min(self.settings.max_tokens, 2600),
            )
            self._apply_result_metadata(auditor, result)
            audit = normalize_bias_audit(result.data)
            auditor["status"] = "complete"
            auditor["error"] = ""
            _event(
                session,
                "bias",
                "证据审计员完成 8 类偏见的定性审查。",
                "The Auditor completed the qualitative eight-bias review.",
                actor_id=auditor["id"],
            )
            session.setdefault("stage_states", {})["bias_audit"] = "complete"
        except BudgetExceeded:
            audit = unavailable_bias_audit(
                "Provider budget exhausted before the bias audit could complete."
            )
            auditor["status"] = "error"
            auditor["error"] = "Provider budget exhausted."
            session["bias_audit"] = audit
            session["degraded"] = True
            session["degraded_reason"] = (
                "Provider budget exhausted during the bias audit."
            )
            self._checkpoint(session)
            raise
        except Exception as exc:
            safe = self._safe_exception(exc)
            audit = unavailable_bias_audit(safe)
            auditor["status"] = "error"
            auditor["error"] = safe
            session["degraded"] = True
            session["degraded_reason"] = (
                "Bias audit failed; all eight assessments remain insufficient evidence."
            )
            session.setdefault("stage_states", {})["bias_audit"] = "degraded"
            _event(
                session,
                "error",
                f"偏见审查调用失败，8 项均标为证据不足：{safe}",
                f"Bias-audit call failed; all eight checks are marked insufficient evidence: {safe}",
                actor_id=auditor["id"],
            )
        session["bias_audit"] = audit
        session["updated_at"] = utc_now()
        self._checkpoint(session)
        return audit

    def _fallback_personalisation_options(
        self, report: dict[str, Any]
    ) -> list[dict[str, Any]]:
        options: list[dict[str, Any]] = []
        for action in report.get("recommended_actions", [])[:6]:
            options.append(
                {
                    "id": "option-" + str(len(options) + 1),
                    "label": action.get("title", f"Option {len(options) + 1}"),
                    "summary": action.get("description", ""),
                    "tradeoffs": [action.get("tradeoff", "")] if action.get("tradeoff") else [],
                    "expert_support": [],
                }
            )
        if len(options) < 2:
            for alternative in report.get("overlooked_alternatives", [])[:6]:
                options.append(
                    {
                        "id": "option-" + str(len(options) + 1),
                        "label": alternative.get("title", "Alternative"),
                        "summary": alternative.get("description", ""),
                        "tradeoffs": [],
                        "expert_support": alternative.get("proposed_by", []),
                    }
                )
        return options

    async def _synthesize_real(
        self,
        session: dict[str, Any],
        chair: dict[str, Any],
        endpoints: list[tuple[str, str]],
        *,
        question: str,
        interpretation: dict[str, Any],
        panel_rationale: str,
        manual_mode: bool = False,
    ) -> dict[str, Any]:
        locale = session["locale"]
        mode = session["personalization_mode"]
        profile = session.get("personalization_snapshot") or _initial_profile(mode)
        session["current_stage"] = "synthesis"
        chair["status"] = "thinking"
        session["updated_at"] = utc_now()
        self._checkpoint(session)

        public_experts = []
        for expert in session["experts"]:
            if expert["archetype"] == "chair":
                continue
            public_experts.append(
                {
                    "id": expert["id"],
                    "name": expert["name"],
                    "role": expert["role"],
                    "kind": expert["kind"],
                    "selection_reason": expert.get("selection_reason", ""),
                    "status": expert.get("status"),
                    "error": expert.get("error", ""),
                    "findings": expert.get("findings"),
                }
            )
        system_prompt, user_prompt = synthesis_prompt(
            question,
            interpretation,
            public_experts,
            session.get("cross_reviews", []),
            session.get("bias_audit") or {},
            session.get("supplemental_rounds", []),
            session.get("adaptive_decisions", []),
            locale,
            session["mode"],
        )
        result = await self._call_role(
            session,
            chair,
            endpoints,
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            schema_name="final_synthesis",
            max_tokens=min(max(self.settings.max_tokens * 2, 3600), 8000),
        )
        self._apply_result_metadata(chair, result)
        expert_ids = {expert["id"] for expert in session["experts"]}
        report = normalize_report(result.data, question, expert_ids, is_demo=False)
        report["generated_at"] = utc_now()
        if not report["evaluation_criteria"]:
            report["evaluation_criteria"] = interpretation.get(
                "evaluation_criteria", []
            )
        if not report["panel_rationale"]:
            report["panel_rationale"] = panel_rationale
        if manual_mode and not report["panel_rationale"]:
            report["panel_rationale"] = _pick(
                locale,
                "Manual responses are reviewed by four permanent reviewer roles and synthesised by the Chair without majority voting.",
                "用户手动回答由四位常驻评审角色审查，并由主席在不进行多数投票的情况下综合。",
            )

        post_context = _profile_context_items(profile, mode, post_ranking=True)
        baseline_options = normalize_baseline_options(
            self._fallback_personalisation_options(report)
        )
        frozen_candidates: dict[str, Any] | None = None
        allowed_authors = {
            expert["id"]
            for expert in session.get("experts", [])
            if expert.get("id") != "chair"
            and expert.get("archetype") != "chair"
            and expert.get("status") != "error"
            and not expert.get("error")
        }
        if mode != "zero_context" and baseline_options:
            frozen_candidates = freeze_candidate_set(baseline_options, mode)
            session["objective_candidate_set"] = frozen_candidates

        if frozen_candidates is not None and post_context:
            baseline_note = (
                _pick(
                    locale,
                    "Independent blind findings received no stored preferences. Candidate options come from the objective report; apply only the authorised context listed and retain every option.",
                    "独立盲评未读取已存偏好。候选项来自客观报告；只应用列出的授权背景，并保留全部选项。",
                )
                if mode == "objective_first"
                else _pick(
                    locale,
                    "Authorised context was present in the main analysis. This re-ranking is a separate transparent comparison, not a clean causal before/after trial; retain every option.",
                    "主分析中已经使用授权背景。此次重排是单独、透明的对照，不是严格的因果前后实验；必须保留全部选项。",
                )
            )
            p_system, p_user = personalisation_prompt(
                question,
                {
                    key: report.get(key)
                    for key in (
                        "executive_summary",
                        "evaluation_criteria",
                        "disagreements",
                        "minority_opinions",
                        "overlooked_alternatives",
                        "recommended_actions",
                        "unresolved_questions",
                    )
                },
                post_context,
                baseline_note,
                locale,
                frozen_candidates=frozen_candidates.get("baseline_options", []),
            )
            try:
                p_result = await self._call_role(
                    session,
                    chair,
                    endpoints,
                    system_prompt=p_system,
                    user_prompt=p_user,
                    schema_name="personalisation_ranking",
                    max_tokens=min(self.settings.max_tokens, 2600),
                )
                self._apply_result_metadata(chair, p_result)
                report["personalisation"] = normalize_personalisation(
                    p_result.data,
                    mode,
                    allowed_authors,
                    frozen_candidates,
                    context_note=" | ".join(post_context),
                )
                session.setdefault("stage_states", {})[
                    "personalisation_ranking"
                ] = "complete"
            except BudgetExceeded:
                report["personalisation"] = fallback_personalisation(
                    mode,
                    frozen_candidates,
                    _pick(
                        locale,
                        "Budget was exhausted before personalised re-ranking. The frozen objective candidate set, its original order and every option are preserved; no ranking reason was invented.",
                        "个性化重排前预算已耗尽。系统保留冻结的客观候选集、原始顺序及全部选项，没有虚构排序理由。",
                    ),
                )
                session["degraded"] = True
                session["degraded_reason"] = (
                    "Provider budget exhausted during personalised re-ranking; baseline order preserved."
                )
                session.setdefault("stage_states", {})[
                    "personalisation_ranking"
                ] = "degraded"
                self._set_stop_record(
                    session,
                    "budget_exhausted",
                    round_number=int(session.get("rounds_completed", 0)),
                )
            except Exception as exc:
                safe = self._safe_exception(exc)
                report["personalisation"] = fallback_personalisation(
                    mode,
                    frozen_candidates,
                    _pick(
                        locale,
                        f"Personalised re-ranking was unavailable because the provider call failed ({safe}). The baseline order is preserved unchanged and every candidate option remains visible; no ranking reason was invented.",
                        f"由于模型调用失败（{safe}），个性化重排未能生成。系统保持原始顺序，保留所有候选选项，且没有虚构排序理由。",
                    ),
                )
                _event(
                    session,
                    "error",
                    f"个性化排序失败，已保留客观顺序：{safe}",
                    f"Personalised ranking failed; objective order preserved: {safe}",
                    actor_id=chair["id"],
                )
                session["degraded"] = True
                session["degraded_reason"] = (
                    "Personalised ranking failed; frozen baseline order preserved without fabrication."
                )
                session.setdefault("stage_states", {})[
                    "personalisation_ranking"
                ] = "degraded"
        elif frozen_candidates is not None:
            if mode == "objective_first":
                disclosure = _pick(
                    locale,
                    "Objective First completed its independent synthesis with no stored personal context for this run. The candidate set was frozen before any ranking stage, and the objective order was preserved without a personalisation call.",
                    "Objective First 在没有已存个人背景的情况下独立完成综合。候选集在任何排序阶段前冻结，系统未进行个性化调用并保留客观顺序。",
                )
                after_label = _pick(
                    locale,
                    "After personalisation — objective order retained (no authorised context)",
                    "个性化之后 — 保持客观排序（无授权背景）",
                )
            else:
                disclosure = _pick(
                    locale,
                    "No stored personal context was authorised for this run. Every frozen objective option and rank is preserved; the selected mode still affects expert challenge framing where applicable.",
                    "本次运行未授权使用已存个人背景。系统保留所有冻结的客观选项与排序；所选模式仍会在适用时影响专家质疑框架。",
                )
                after_label = _pick(
                    locale,
                    "After personalisation — baseline preserved (no authorised context)",
                    "个性化之后 — 保留基准顺序（无授权背景）",
                )
            report["personalisation"] = fallback_personalisation(
                mode,
                frozen_candidates,
                disclosure,
                before_label=_pick(locale, "Objective order", "客观排序"),
                after_label=after_label,
            )
            session.setdefault("stage_states", {})[
                "personalisation_ranking"
            ] = "baseline_preserved"

        decision_lines = [
            _pick(
                locale,
                f"Blind independent round used {len([e for e in session['experts'] if e['kind'] != 'manual' and e['archetype'] != 'chair'])} simultaneously prompted AI roles with isolated contexts.",
                "盲评回合使用隔离上下文并行调用 AI 角色，彼此不可见。",
            ),
            _pick(
                locale,
                f"Completed {len(session.get('cross_reviews', []))} anonymous cross-review record(s) with shuffled labels and no model brands.",
                f"完成 {len(session.get('cross_reviews', []))} 条匿名交叉评审，随机排序回答标签且隐藏模型品牌。",
            ),
            _pick(
                locale,
                f"Completed an eight-bias qualitative audit and {len(session.get('supplemental_rounds', []))} supplemental round(s) within the user's limit of {session['max_rounds']}.",
                f"在用户设置的 {session['max_rounds']} 轮上限内完成 8 类偏见定性审查与 {len(session.get('supplemental_rounds', []))} 轮补充评估。",
            ),
            _pick(
                locale,
                (
                    f"Objective synthesis withheld the stored preference. A separate ranking stage used {len(post_context)} authorised context item(s) and retained every option."
                    if mode == "objective_first" and post_context
                    else (
                        "Objective synthesis was kept separate and no stored preference was used for ranking."
                        if not post_context
                        else "Authorised context was applied only through explicitly declared stages; all options were retained."
                    )
                ),
                (
                    f"客观综合隐藏了已存偏好。独立排序阶段使用 {len(post_context)} 条授权背景并保留全部选项。"
                    if mode == "objective_first" and post_context
                    else (
                        "客观综合保持独立，排序未使用已存偏好。"
                        if not post_context
                        else "授权背景仅通过明确披露的阶段应用；所有选项均被保留。"
                    )
                ),
            ),
        ]
        failed_experts = [
            expert for expert in session["experts"] if expert.get("status") == "error"
        ]
        if failed_experts:
            decision_lines.append(
                _pick(
                    locale,
                    "Provider failures were recorded for: "
                    + ", ".join(expert["name"] for expert in failed_experts)
                    + ". Their missing views were not fabricated.",
                    "以下角色发生模型调用失败，系统未伪造其回答："
                    + "、".join(expert["name"] for expert in failed_experts)
                    + "。",
                )
            )
        report["decision_record"] = list(report.get("decision_record", [])) + decision_lines
        sanitize_session_evidence(session)
        apply_report_epistemics(report, session)
        enforce_minority_rule(report, session, allowed_authors)
        session["report"] = report
        chair["findings"] = _chair_findings_from_report(report, locale)
        chair["status"] = "complete"
        chair["context_received"] = [
            _pick(
                locale,
                "Structured findings, reviews, audit and supplemental records",
                "结构化发现、评审、审查与补充记录",
            ),
            *(
                [_pick(locale, "Authorised context for separate ranking stage", "独立排序阶段的授权背景")]
                if post_context
                else []
            ),
        ]
        self._checkpoint(session)
        return report

    def _finalize_real_session(
        self, session: dict[str, Any], *, manual_mode: bool = False
    ) -> dict[str, Any]:
        locale = session["locale"]
        chair = next((item for item in session["experts"] if item["id"] == "chair"), None)
        if chair:
            chair["status"] = "complete"
        for expert in session["experts"]:
            if expert["status"] in {"invited", "thinking", "reviewing"}:
                expert["status"] = "complete"
            if expert["archetype"] != "chair" and expert.get("status") != "error":
                relation_id = f"rel-synthesis-{expert['id']}"
                if not any(item["id"] == relation_id for item in session["relations"]):
                    session["relations"].append(
                        {
                            "id": relation_id,
                            "from": "chair",
                            "to": expert["id"],
                            "type": "synthesis",
                            "label": _relation_label("synthesis", locale),
                            "rationale": _pick(
                                locale,
                                "The Chair integrated this role or submitted response into the final report.",
                                "主席将该角色或提交回答纳入最终报告。",
                            ),
                            "round": 2 if session.get("supplemental_rounds") else 1,
                        }
                    )
        failed_experts = [
            expert
            for expert in session["experts"]
            if expert.get("status") == "error" or expert.get("error")
        ]
        failed_probes = [
            item
            for item in session.get("model_comparison", [])
            if item.get("status") == "failed"
        ]
        fallback_experts = [
            expert
            for expert in session["experts"]
            if expert.get("fallback_from")
        ]
        degraded = bool(
            session.get("degraded")
            or failed_experts
            or failed_probes
            or fallback_experts
            or (session.get("stop_record") or {}).get("reason")
            == "budget_exhausted"
        )
        session["partial"] = degraded
        session["degraded"] = degraded
        if failed_experts and not session.get("degraded_reason"):
            session["degraded_reason"] = (
                "One or more expert roles failed; their views were not fabricated."
            )
        elif fallback_experts and not session.get("degraded_reason"):
            session["degraded_reason"] = (
                "A requested model failed and a recorded fallback provider/model completed the call."
            )
        elif failed_probes and not session.get("degraded_reason"):
            session["degraded_reason"] = (
                "One or more model comparison probes failed and are retained as failed records."
            )
        if fallback_experts:
            session["fallback_from"] = fallback_experts[0].get("fallback_from")
        session["status"] = "partial" if degraded else "complete"
        session["current_stage"] = "complete"
        if not session.get("stop_record"):
            reason = (
                "round_cap"
                if session.get("rounds_completed", 0) >= session.get("max_rounds", 0)
                and session.get("supplemental_rounds")
                else "evaluation_complete"
            )
            self._set_stop_record(
                session,
                reason,
                round_number=int(session.get("rounds_completed", 0)),
            )
        else:
            self._ensure_terminal_finish(
                session,
                reason=session["stop_record"].get("reason", "evaluation_complete"),
                round_number=int(
                    session["stop_record"].get(
                        "round", session.get("rounds_completed", 0)
                    )
                ),
            )
        reveal_mapping = reveal_identity_map(session)
        reveal = {
            "revealed_at": utc_now(),
            "reason": (
                "Final report identity appendix: running blind rounds hid identities and model brands; "
                "this terminal report makes model provenance auditable."
            ),
            "mapping": reveal_mapping,
        }
        session["identity_reveal"] = reveal
        if isinstance(session.get("report"), dict):
            session["report"]["identity_reveal"] = copy.deepcopy(reveal)
        session["updated_at"] = utc_now()
        session["elapsed_ms"] = _elapsed_ms(session)
        _event(
            session,
            "synthesis",
            "主席完成综合报告，保留分歧、少数派观点与未解决问题。",
            "The Chair completed the synthesis, preserving disagreements, minority views and unresolved questions.",
        )
        self._checkpoint(session)
        return session

    async def _run_real(
        self, session: dict[str, Any], runtime: dict[str, Any]
    ) -> None:
        session_id = session["id"]
        endpoints: list[tuple[str, str]] = runtime["endpoints"]
        lock = self._locks[session_id]
        async with lock:
            session = self._runs.get(session_id) or session
            locale = session["locale"]
            mode = session["personalization_mode"]
            question = session["question"]
            profile = session.get("personalization_snapshot") or _initial_profile(mode)

            session["status"] = "running"
            session["current_stage"] = "interpretation"
            session["updated_at"] = utc_now()
            _event(
                session,
                "session",
                f"开始真实多模型评估：{session['provider_summary']}。",
                f"Started real evaluation: {session['provider_summary']}.",
            )
            self._checkpoint(session)

            # Prepare permanent roles and the Chair before task interpretation.
            permanent_and_chair = self._assemble_real_experts([], endpoints, locale)
            chair = permanent_and_chair[-1]
            session["experts"] = [chair]
            chair["status"] = "thinking"
            self._checkpoint(session)
            context_for_interpretation = _profile_context_items(
                profile, mode, post_ranking=True
            )
            if mode in {"personalised", "challenge_me"} and context_for_interpretation:
                context_en = (
                    "The current run explicitly authorises these profile items: "
                    + " | ".join(context_for_interpretation)
                )
                context_zh = (
                    "本次运行明确授权使用以下个人背景："
                    + " | ".join(context_for_interpretation)
                )
                if mode == "challenge_me":
                    context_en += (
                        " Actively challenge the user's stated position, surface strongest "
                        "counter-evidence, alternative explanations and conditions under which it would be wrong."
                    )
                    context_zh += " 请主动挑战用户当前立场，寻找最强反证、替代解释及该立场可能错误的条件。"
                context_note = _pick(locale, context_en, context_zh)
            elif mode == "challenge_me":
                context_note = _pick(
                    locale,
                    "Challenge Me: no stored profile is authorised. Challenge the task framing and actively surface strongest counter-evidence, alternative explanations and unstated assumptions.",
                    "Challenge Me：未授权使用已存档案。请挑战问题框架，主动寻找最强反证、替代解释与未言明假设。",
                )
            elif mode == "objective_first":
                if context_for_interpretation:
                    context_note = _pick(
                        locale,
                        "This run explicitly authorised the supplied profile items for post-hoc ranking. Withhold them during interpretation and independent blind review; apply them only after the objective synthesis and preserve every option.",
                        "本次运行明确授权所列档案字段只用于后置排序。解释与独立盲评阶段不得读取这些字段；仅在客观综合之后应用，并保留全部选项。",
                    )
                else:
                    context_note = _pick(
                        locale,
                        "No stored personal or historical context is authorised for this run. Withhold all profile information during interpretation and independent blind review; no personalisation will be applied after synthesis.",
                        "本次运行未授权使用任何已存个人或历史背景。解释与独立盲评阶段不得读取档案信息；综合后也不会应用个性化。",
                    )
            elif mode == "zero_context":
                context_note = _pick(
                    locale,
                    "Zero Context: use the current task text only. Do not use any stored history or profile.",
                    "Zero Context：只使用当前任务文字，不使用任何已存历史或档案。",
                )
            else:
                context_note = _pick(
                    locale,
                    "The user selected a personalised mode but consent_to_use is false; withhold all stored context.",
                    "用户选择了个性化模式，但 consent_to_use 为 false；不得使用任何已存背景。",
                )
            system_prompt, user_prompt = task_interpretation_prompt(
                question, locale, mode, context_note
            )
            try:
                interpretation_result = await self._call_role(
                    session,
                    chair,
                    endpoints,
                    system_prompt=system_prompt,
                    user_prompt=user_prompt,
                    schema_name="task_interpretation",
                    max_tokens=min(self.settings.max_tokens, 1800),
                )
                self._apply_result_metadata(chair, interpretation_result)
                interpretation = normalize_interpretation(interpretation_result.data)
            except BudgetExceeded:
                raise
            except Exception as exc:
                raise ProviderError(
                    f"Task interpretation failed on all permitted providers: {self._safe_exception(exc)}"
                ) from exc
            session["interpretation"] = interpretation
            _event(
                session,
                "interpretation",
                "已区分目标、显式要求、隐藏假设与缺失信息。",
                "Interpreted goals, explicit requirements, hidden assumptions and missing information.",
            )
            session["updated_at"] = utc_now()
            self._checkpoint(session)

            # Expert assembly
            session["current_stage"] = "experts"
            assembly_system, assembly_user = expert_assembly_prompt(
                question, interpretation, locale
            )
            try:
                assembly_result = await self._call_role(
                    session,
                    chair,
                    endpoints,
                    system_prompt=assembly_system,
                    user_prompt=assembly_user,
                    schema_name="expert_assembly",
                    max_tokens=min(self.settings.max_tokens, 1600),
                )
                self._apply_result_metadata(chair, assembly_result)
                domain_experts, panel_rationale = self._normalize_domain_specs(
                    assembly_result.data, locale, endpoints
                )
            except BudgetExceeded:
                raise
            except Exception as exc:
                raise ProviderError(
                    f"Expert assembly failed: {self._safe_exception(exc)}"
                ) from exc
            session["experts"] = domain_experts + permanent_and_chair
            session["context_manifest"] = self._real_context_manifests(
                session, session["experts"], endpoints
            )
            _event(
                session,
                "assembly",
                "主席动态组建 3 位领域专家，并加入 5 个常驻评审角色。",
                "The Chair assembled three domain specialists and five permanent review roles.",
                actor_id="chair",
                meta={"panel_rationale": panel_rationale},
            )
            session["updated_at"] = utc_now()
            self._checkpoint(session)

            # Independent blind review in isolated concurrent calls.
            session["current_stage"] = "independent"
            non_chair = [
                expert for expert in session["experts"] if expert["archetype"] != "chair"
            ]
            for expert in non_chair:
                expert["status"] = "thinking"
                expert["context_received"] = (
                    _pick(locale, "Current task only", "仅当前任务")
                    if expert["archetype"] == "outsider"
                    else (
                        _pick(locale, "Authorised profile fields + current task", "授权档案字段 + 当前任务")
                        if _profile_context_items(profile, mode, post_ranking=False)
                        else _pick(locale, "Current task only", "仅当前任务")
                    )
                )
            session["updated_at"] = utc_now()
            self._checkpoint(session)

            async def run_independent(expert: dict[str, Any]) -> tuple[dict[str, Any], Any]:
                personal_context = (
                    []
                    if expert["archetype"] == "outsider"
                    else _profile_context_items(
                        profile, mode, post_ranking=False, outsider=False
                    )
                )
                system_prompt, user_prompt = independent_prompt(
                    question,
                    interpretation,
                    expert,
                    locale,
                    personal_context,
                    mode,
                )
                try:
                    result = await self._call_role(
                        session,
                        expert,
                        endpoints,
                        system_prompt=system_prompt,
                        user_prompt=user_prompt,
                        schema_name="independent_finding",
                        max_tokens=self.settings.max_tokens,
                    )
                    return expert, result
                except BudgetExceeded as exc:
                    return expert, exc
                except Exception as exc:
                    return expert, exc

            probe_system = probe_user = ""
            if session["mode"] == "multi_model":
                probe_system, probe_user = model_probe_prompt(
                    question, interpretation["evaluation_criteria"], locale
                )

            async def run_probe(
                endpoint: tuple[str, str],
            ) -> tuple[tuple[str, str], Any]:
                started = time.perf_counter()
                try:
                    provider, model = self.registry.resolve_model(
                        endpoint[0], endpoint[1]
                    )
                    probe = await self._call_json(
                        provider,
                        model,
                        system_prompt=probe_system,
                        user_prompt=probe_user,
                        schema_name="model_probe",
                        max_tokens=min(self.settings.max_tokens, 1800),
                        on_attempt=lambda: self._reserve_provider_call(session),
                    )
                    self._settle_provider_call(
                        session,
                        attempts=1,
                        usage=probe.usage,
                        estimated_cost=probe.estimated_cost,
                    )
                    self._record_model_call(
                        session,
                        None,
                        {
                            "stage": "model_probe",
                            "requested_provider": endpoint[0],
                            "requested_model": endpoint[1],
                            "actual_provider": probe.provider,
                            "actual_model": probe.model,
                            "status": "ok",
                            "fallback_from": None,
                            "attempts": probe.attempts,
                            "latency_ms": probe.latency_ms,
                            "usage": probe.usage,
                            "estimated_cost": probe.estimated_cost,
                            "error": None,
                        },
                    )
                    return endpoint, probe
                except Exception as exc:
                    safe = self._safe_exception(exc)
                    attempts = int(getattr(exc, "attempts", 1) or 1)
                    usage = getattr(exc, "usage", {}) or {}
                    cost = getattr(exc, "estimated_cost", None)
                    if not isinstance(exc, BudgetExceeded):
                        self._settle_provider_call(
                            session,
                            attempts=1,
                            usage=usage,
                            estimated_cost=cost,
                        )
                    self._record_model_call(
                        session,
                        None,
                        {
                            "stage": "model_probe",
                            "requested_provider": endpoint[0],
                            "requested_model": endpoint[1],
                            "actual_provider": endpoint[0],
                            "actual_model": endpoint[1],
                            "status": "error",
                            "fallback_from": None,
                            "attempts": attempts,
                            "latency_ms": max(
                                1, int((time.perf_counter() - started) * 1000)
                            ),
                            "usage": usage,
                            "estimated_cost": cost,
                            "error": safe,
                        },
                    )
                    return endpoint, exc

            independent_tasks = [
                asyncio.create_task(run_independent(expert))
                for expert in non_chair
            ]
            probe_task_list = (
                [
                    (endpoint, asyncio.create_task(run_probe(endpoint)))
                    for endpoint in endpoints
                ]
                if session["mode"] == "multi_model"
                else []
            )
            independent_results = await asyncio.gather(*independent_tasks)
            probe_results: list[tuple[tuple[str, str], Any]] = [
                await task for _endpoint, task in probe_task_list
            ]
            budget_error: BudgetExceeded | None = None
            successful_independent: list[dict[str, Any]] = []
            for expert, outcome in independent_results:
                if isinstance(outcome, BudgetExceeded):
                    if budget_error is None:
                        budget_error = outcome
                    safe = self._safe_exception(outcome)
                    expert["status"] = "error"
                    expert["error"] = safe
                    continue
                if isinstance(outcome, Exception):
                    safe = self._safe_exception(outcome)
                    expert["status"] = "error"
                    expert["error"] = safe
                    _event(
                        session,
                        "error",
                        f"{expert['name']} 独立评估失败，未伪造回答：{safe}",
                        f"{expert['name']}'s independent assessment failed; no answer was fabricated: {safe}",
                        actor_id=expert["id"],
                    )
                    continue
                try:
                    finding = normalize_finding(
                        outcome.data,
                        f"{expert['id']}-round1",
                        trusted_sources=self._trusted_sources(),
                    )
                except Exception as exc:
                    safe = self._safe_exception(exc)
                    expert["status"] = "error"
                    expert["error"] = safe
                    _event(
                        session,
                        "error",
                        f"{expert['name']} 返回了无效结构化回答：{safe}",
                        f"{expert['name']} returned invalid structured output: {safe}",
                        actor_id=expert["id"],
                    )
                    continue
                self._apply_result_metadata(expert, outcome)
                expert["findings"] = finding
                expert["status"] = "complete"
                expert["error"] = ""
                successful_independent.append(expert)
                _event(
                    session,
                    "independent",
                    f"{expert['name']} 完成独立盲评（{outcome.model}，{outcome.latency_ms} ms）。",
                    f"{expert['name']} completed blind review ({outcome.model}, {outcome.latency_ms} ms).",
                    actor_id=expert["id"],
                )

            probe_comparisons: list[dict[str, Any]] = []
            for endpoint, outcome in probe_results:
                if isinstance(outcome, BudgetExceeded):
                    if budget_error is None:
                        budget_error = outcome
                    safe = self._safe_exception(outcome)
                    probe_comparisons.append(
                        {
                            "id": f"probe-{len(probe_comparisons)+1}",
                            "label": f"{endpoint[0]} / {endpoint[1]}",
                            "provider": endpoint[0],
                            "model": endpoint[1],
                            "requested_provider": endpoint[0],
                            "requested_model": endpoint[1],
                            "actual_provider": endpoint[0],
                            "actual_model": endpoint[1],
                            "role_basis": _pick(
                                locale,
                                "Neutral baseline probe: identical role, prompt and criteria were sent to every compared model.",
                                "中性基线探针：发送给每个比较模型的任务、角色、提示与标准完全相同。",
                            ),
                            "response_time_ms": 0,
                            "raw_summary": "",
                            "coverage": [],
                            "main_claims": [],
                            "evidence_note": "",
                            "omissions": [],
                            "errors": [safe],
                            "error": safe,
                            "status": "failed",
                            "fallback_from": None,
                            "is_demo": False,
                        }
                    )
                    _event(
                        session,
                        "error",
                        f"模型公平探针 {endpoint[0]}/{endpoint[1]} 因预算耗尽未执行：{safe}",
                        f"Fair model probe {endpoint[0]}/{endpoint[1]} was not executed after budget exhaustion: {safe}",
                    )
                    continue
                if isinstance(outcome, Exception):
                    safe = self._safe_exception(outcome)
                    probe_comparisons.append(
                        {
                            "id": f"probe-{len(probe_comparisons)+1}",
                            "label": f"{endpoint[0]} / {endpoint[1]}",
                            "provider": endpoint[0],
                            "model": endpoint[1],
                            "requested_provider": endpoint[0],
                            "requested_model": endpoint[1],
                            "actual_provider": endpoint[0],
                            "actual_model": endpoint[1],
                            "role_basis": _pick(
                                locale,
                                "Neutral baseline probe: identical role, prompt and criteria were sent to every compared model.",
                                "中性基线探针：发送给每个比较模型的任务、角色、提示与标准完全相同。",
                            ),
                            "response_time_ms": 0,
                            "raw_summary": "",
                            "coverage": [],
                            "main_claims": [],
                            "evidence_note": "",
                            "omissions": [],
                            "error": safe,
                            "status": "failed",
                            "fallback_from": None,
                            "is_demo": False,
                        }
                    )
                    _event(
                        session,
                        "error",
                        f"模型公平探针 {endpoint[0]}/{endpoint[1]} 失败：{safe}",
                        f"Fair model probe {endpoint[0]}/{endpoint[1]} failed: {safe}",
                    )
                    continue
                try:
                    probe = outcome
                    normalized_probe = normalize_model_probe(
                        probe.data, f"probe-{endpoint[0]}-{endpoint[1]}"
                    )
                    evidence_types = [
                        item["verification_status"]
                        for item in normalized_probe.get("evidence", [])
                    ]
                    evidence_note = _pick(
                        locale,
                        f"{len(normalized_probe.get('evidence', []))} structured evidence item(s); statuses: {', '.join(evidence_types) or 'none'}; no web retrieval was available.",
                        f"{len(normalized_probe.get('evidence', []))} 条结构化证据；状态：{', '.join(evidence_types) or '无'}；本次无网页检索能力。",
                    )
                    probe_comparisons.append(
                        {
                            "id": f"probe-{len(probe_comparisons)+1}",
                            "label": f"{probe.provider} / {probe.model}",
                            "provider": probe.provider,
                            "model": probe.model,
                            "requested_provider": endpoint[0],
                            "requested_model": endpoint[1],
                            "actual_provider": probe.provider,
                            "actual_model": probe.model,
                            "role_basis": _pick(
                                locale,
                                "Neutral baseline probe: identical role, prompt and criteria were sent to every compared model.",
                                "中性基线探针：发送给每个比较模型的任务、角色、提示与标准完全相同。",
                            ),
                            "response_time_ms": probe.latency_ms,
                            "raw_summary": normalized_probe["raw_summary"],
                            "coverage": normalized_probe["coverage"],
                            "main_claims": normalized_probe["main_claims"],
                            "evidence_note": evidence_note,
                            "omissions": normalized_probe["omissions"],
                            "error": None,
                            "status": "complete",
                            "fallback_from": None,
                            "is_demo": False,
                        }
                    )
                except Exception as exc:
                    safe = self._safe_exception(exc)
                    probe_comparisons.append(
                        {
                            "id": f"probe-{len(probe_comparisons)+1}",
                            "label": f"{endpoint[0]} / {endpoint[1]}",
                            "provider": endpoint[0],
                            "model": endpoint[1],
                            "requested_provider": endpoint[0],
                            "requested_model": endpoint[1],
                            "actual_provider": endpoint[0],
                            "actual_model": endpoint[1],
                            "role_basis": _pick(
                                locale,
                                "Neutral baseline probe: identical role, prompt and criteria were sent to every compared model.",
                                "中性基线探针：发送给每个比较模型的任务、角色、提示与标准完全相同。",
                            ),
                            "response_time_ms": 0,
                            "raw_summary": "",
                            "coverage": [],
                            "main_claims": [],
                            "evidence_note": "",
                            "omissions": [],
                            "error": safe,
                            "status": "failed",
                            "fallback_from": None,
                            "is_demo": False,
                        }
                    )
                    _event(
                        session,
                        "error",
                        f"模型公平探针 {endpoint[0]}/{endpoint[1]} 失败：{safe}",
                        f"Fair model probe {endpoint[0]}/{endpoint[1]} failed: {safe}",
                    )
            session["model_comparison"] = probe_comparisons
            session["updated_at"] = utc_now()
            self._checkpoint(session)
            if budget_error is not None:
                session["degraded"] = True
                session["degraded_reason"] = (
                    "Provider budget exhausted during independent review or model probes."
                )
                self._set_stop_record(
                    session,
                    "budget_exhausted",
                    round_number=0,
                )
                self._checkpoint(session)
                raise budget_error
            if not successful_independent:
                raise ProviderError(
                    "All independent expert calls failed. No simulated answer was substituted."
                )

            # Anonymous cross-review
            session["current_stage"] = "cross_review"
            reviewers = [
                expert
                for expert in session["experts"]
                if expert["archetype"] in {"explorer", "critic", "auditor", "outsider"}
                and expert.get("status") != "error"
                and not expert.get("error")
            ]
            await self._perform_cross_reviews(
                session,
                reviewers,
                successful_independent,
                endpoints,
                question=question,
                criteria=interpretation["evaluation_criteria"],
                round_number=1,
            )
            _event(
                session,
                "cross_review",
                f"交叉评审阶段生成 {len(session['cross_reviews'])} 条匿名记录。",
                f"The cross-review stage produced {len(session['cross_reviews'])} anonymous record(s).",
            )
            self._link_model_comparison_identity(session)
            self._checkpoint(session)

            # Bias and blind-spot audit
            auditor = next(
                (expert for expert in session["experts"] if expert["id"] == "auditor"),
                None,
            )
            await self._perform_bias_audit(
                session,
                auditor,
                successful_independent,
                endpoints,
                question=question,
            )

            # Adaptive re-evaluation, bounded by max_rounds.
            session["current_stage"] = "reevaluation"
            chair = next(
                expert for expert in session["experts"] if expert["id"] == "chair"
            )
            max_rounds = int(session["max_rounds"])
            round_number = 1
            seen_request_fingerprints: set[str] = set()
            duplicate_requests = 0
            terminal_reason: str | None = None
            session.setdefault("_last_evidence_gain", 0)
            if max_rounds == 0:
                session["adaptive_decisions"].append(
                    {
                        "id": "adaptive-policy-0",
                        "round": 0,
                        "decision": "finish",
                        "rationale": _pick(
                            locale,
                            "The user set the supplemental round limit to zero, so the Chair proceeded directly to synthesis.",
                            "用户将补充评估上限设为 0，因此主席直接进入综合阶段。",
                        ),
                        "requests": [],
                        "questions_for_user": [],
                        "is_demo": False,
                        "terminal": True,
                        "stop_reason": "round_limit_zero",
                    }
                )
                self._set_stop_record(
                    session,
                    "round_limit_zero",
                    round_number=0,
                    duplicate_requests=0,
                    evidence_gain=0,
                )
                _event(
                    session,
                    "decision",
                    "补充评估上限为 0，直接进入综合。",
                    "Supplemental-round limit is zero; proceeding directly to synthesis.",
                )
            while round_number <= max_rounds:
                public_findings = [
                    {
                        "id": expert["id"],
                        "name": expert["name"],
                        "role": expert["role"],
                        "status": expert.get("status"),
                        "error": expert.get("error", ""),
                        "findings": expert.get("findings"),
                    }
                    for expert in successful_independent
                ]
                adaptive_system, adaptive_user = adaptive_decision_prompt(
                    question,
                    {
                        "evaluation_criteria": interpretation["evaluation_criteria"],
                        "missing_information": interpretation["missing_information"],
                    },
                    public_findings,
                    session["cross_reviews"],
                    session.get("bias_audit") or {},
                    round_number,
                    max_rounds,
                    locale,
                )
                try:
                    adaptive_result = await self._call_role(
                        session,
                        chair,
                        endpoints,
                        system_prompt=adaptive_system,
                        user_prompt=adaptive_user,
                        schema_name="adaptive_decision",
                        max_tokens=min(self.settings.max_tokens, 1800),
                    )
                    self._apply_result_metadata(chair, adaptive_result)
                    decision = normalize_adaptive(
                        adaptive_result.data,
                        {expert["id"] for expert in session["experts"]},
                    )
                except BudgetExceeded as exc:
                    session["degraded"] = True
                    session["degraded_reason"] = (
                        "Provider budget exhausted during adaptive re-evaluation."
                    )
                    self._set_stop_record(
                        session,
                        "budget_exhausted",
                        round_number=round_number,
                        duplicate_requests=duplicate_requests,
                    )
                    self._checkpoint(session)
                    raise exc
                except Exception as exc:
                    safe = self._safe_exception(exc)
                    session["degraded"] = True
                    session["degraded_reason"] = (
                        "Adaptive Chair decision failed; workflow stopped without inventing a supplemental round."
                    )
                    decision = {
                        "decision": "finish",
                        "rationale": _pick(
                            locale,
                            f"The adaptive Chair call failed ({safe}). The workflow stopped safely and recorded the failure instead of inventing a supplemental round.",
                            f"主席自适应调用失败（{safe}）。流程安全结束并记录失败，没有虚构补充回合。",
                        ),
                        "requests": [],
                        "questions_for_user": [],
                        "is_demo": False,
                        "terminal": True,
                        "stop_reason": "adaptive_call_failed",
                    }
                decision["id"] = f"adaptive-{round_number}"
                decision["round"] = round_number
                session["adaptive_decisions"].append(decision)
                _event(
                    session,
                    "decision",
                    f"主席第 {round_number} 次决策：{decision['decision']}。",
                    f"The Chair's decision for adaptive round {round_number}: {decision['decision']}.",
                    actor_id="chair",
                )
                self._checkpoint(session)
                if decision["decision"] == "finish":
                    decision["terminal"] = True
                    decision.setdefault("stop_reason", "chair_finish")
                    terminal_reason = decision.get("stop_reason", "chair_finish")
                    self._set_stop_record(
                        session,
                        terminal_reason,
                        round_number=max(0, round_number - 1),
                        duplicate_requests=duplicate_requests,
                    )
                    break
                if decision["decision"] == "ask_user":
                    decision.setdefault("terminal", False)
                    terminal_reason = "chair_asked_user"
                    self._set_stop_record(
                        session,
                        terminal_reason,
                        round_number=max(0, round_number - 1),
                        duplicate_requests=duplicate_requests,
                    )
                    break

                # Optional newly invited expert proposed by the Chair.
                if decision["decision"] == "add_expert":
                    new_raw = decision.get("new_expert")
                    if isinstance(new_raw, dict) and new_raw.get("name") and new_raw.get("role"):
                        new_index = len(
                            [
                                item
                                for item in session["experts"]
                                if item["id"].startswith("chair-added-")
                            ]
                        ) + 1
                        new_id = f"chair-added-{new_index}"
                        endpoint = (chair["assigned_provider"], chair["assigned_model"])
                        name = str(new_raw["name"])[:100]
                        initials = (
                            "".join(
                                part[0]
                                for part in re.findall(
                                    r"[A-Za-z0-9\u3400-\u9fff]+", name
                                )[:2]
                            ).upper()
                            or "NA"
                        )
                        new_expert = {
                            "id": new_id,
                            "name": name,
                            "role": str(new_raw["role"])[:140],
                            "kind": "domain",
                            "archetype": f"chair_added_{new_index}",
                            "initials": initials[:2],
                            "accent": "clay",
                            "expertise": new_raw.get("expertise", []),
                            "objectives": new_raw.get("objectives", []),
                            "assigned_provider": endpoint[0],
                            "assigned_model": endpoint[1],
                            "requested_provider": endpoint[0],
                            "requested_model": endpoint[1],
                            "fallback_from": None,
                            "model_calls": [],
                            "status": "invited",
                            "selection_reason": new_raw.get("selection_reason", ""),
                            "context_received": [],
                            "is_demo": False,
                        }
                        session["experts"].append(new_expert)
                        new_expert_request = {
                            "target_expert_id": new_id,
                            "prompt": decision["rationale"]
                            or _pick(
                                locale,
                                "Provide the missing specialist lens identified by the Chair.",
                                "补充主席识别出的缺失专业视角。",
                            ),
                            "reason": _pick(
                                locale,
                                "Provide the missing specialist lens identified by the Chair.",
                                "补充主席识别出的缺失专业视角。",
                            ),
                        }
                        existing_requests = [
                            item
                            for item in decision.get("requests", [])
                            if item.get("target_expert_id") != new_id
                        ]
                        decision["requests"] = [
                            new_expert_request,
                            *existing_requests,
                        ][:2]
                        _event(
                            session,
                            "assembly",
                            f"主席在补充阶段邀请新专家 {name}（{new_expert['role']}）。",
                            f"The Chair added {name} ({new_expert['role']}) during re-evaluation.",
                            actor_id="chair",
                        )

                requests = [
                    item
                    for item in decision.get("requests", [])
                    if item.get("prompt")
                ][:2]
                candidates = [
                    expert
                    for expert in session["experts"]
                    if expert["id"] != "chair" and expert["kind"] != "manual"
                ]
                if not requests or not candidates:
                    session["degraded"] = True
                    session["degraded_reason"] = (
                        "Adaptive decision requested follow-up without an executable role or prompt."
                    )
                    terminal_reason = "no_executable_request"
                    _event(
                        session,
                        "error",
                        "主席请求补充评估，但没有可执行的角色或具体任务；流程安全停止。",
                        "The Chair requested follow-up without an executable role or prompt; the workflow stopped safely.",
                    )
                    self._set_stop_record(
                        session,
                        terminal_reason,
                        round_number=max(0, round_number - 1),
                        duplicate_requests=duplicate_requests,
                    )
                    break
                selected_requests: list[tuple[dict[str, Any], dict[str, Any]]] = []
                for index, request_item in enumerate(requests):
                    target_id = request_item.get("target_expert_id")
                    target = next(
                        (expert for expert in candidates if expert["id"] == target_id),
                        None,
                    )
                    if target is None:
                        target = candidates[index % len(candidates)]
                        request_item["target_expert_id"] = target["id"]
                    if all(existing[0]["id"] != target["id"] for existing in selected_requests):
                        selected_requests.append((target, request_item))
                if not selected_requests:
                    terminal_reason = "no_executable_request"
                    self._set_stop_record(
                        session,
                        terminal_reason,
                        round_number=max(0, round_number - 1),
                        duplicate_requests=duplicate_requests,
                    )
                    break

                fresh_requests: list[tuple[dict[str, Any], dict[str, Any]]] = []
                for target, request_item in selected_requests:
                    request_fingerprint = _fingerprint(
                        {
                            "target": target["id"],
                            "prompt": " ".join(
                                text(request_item.get("prompt")).split()
                            ).casefold(),
                            "reason": " ".join(
                                text(request_item.get("reason")).split()
                            ).casefold(),
                        }
                    )
                    if request_fingerprint in seen_request_fingerprints:
                        duplicate_requests += 1
                        continue
                    seen_request_fingerprints.add(request_fingerprint)
                    fresh_requests.append((target, request_item))
                if not fresh_requests:
                    terminal_reason = "duplicate_requests"
                    session["degraded"] = True
                    session["degraded_reason"] = (
                        "Adaptive Chair repeated an already-executed request; the loop stopped instead of duplicating work."
                    )
                    session["adaptive_decisions"].append(
                        {
                            "id": f"adaptive-terminal-{round_number}",
                            "round": max(0, round_number - 1),
                            "decision": "finish",
                            "rationale": _pick(
                                locale,
                                "The proposed supplemental request duplicates an earlier round and would not add new evidence. The Chair stopped the loop.",
                                "主席拟议的补充请求与此前回合重复，不会增加新证据；流程因此停止。",
                            ),
                            "requests": [],
                            "questions_for_user": [],
                            "is_demo": False,
                            "terminal": True,
                            "stop_reason": terminal_reason,
                        }
                    )
                    self._set_stop_record(
                        session,
                        terminal_reason,
                        round_number=max(0, round_number - 1),
                        duplicate_requests=duplicate_requests,
                    )
                    break
                selected_requests = fresh_requests
                for target, _request_item in selected_requests:
                    target["status"] = "thinking"
                session["updated_at"] = utc_now()
                self._checkpoint(session)

                async def run_supplement(
                    target: dict[str, Any], request_item: dict[str, Any]
                ) -> tuple[dict[str, Any], dict[str, Any], Any]:
                    relevant_reviews = [
                        review
                        for review in session["cross_reviews"]
                        if review["target_expert_id"] == target["id"]
                    ]
                    context_payload = {
                        "evaluation_criteria": interpretation["evaluation_criteria"],
                        "prior_supplemental_rounds": session.get(
                            "supplemental_rounds", []
                        ),
                        "other_finding_summaries": [
                            {
                                "expert_id": item["id"],
                                "role": item["role"],
                                "summary": (item.get("findings") or {}).get("summary", ""),
                            }
                            for item in successful_independent
                            if item["id"] != target["id"]
                        ],
                        "cross_review_about_you": relevant_reviews,
                        "bias_audit_summary": (session.get("bias_audit") or {}).get(
                            "summary", ""
                        ),
                        "chair_questions": decision.get("questions_for_user", []),
                    }
                    system_prompt, user_prompt = supplemental_prompt(
                        question,
                        target,
                        request_item.get("prompt", ""),
                        request_item.get("reason", ""),
                        target.get("findings") or {},
                        json.dumps(context_payload, ensure_ascii=False),
                        locale,
                    )
                    try:
                        result = await self._call_role(
                            session,
                            target,
                            endpoints,
                            system_prompt=system_prompt,
                            user_prompt=user_prompt,
                            schema_name="supplemental_response",
                            max_tokens=min(self.settings.max_tokens, 2200),
                        )
                        normalized = normalize_supplement_response(
                            result.data,
                            f"{target['id']}-supp-{round_number}",
                            trusted_sources=self._trusted_sources(),
                        )
                        return target, request_item, (result, normalized)
                    except Exception as exc:
                        return target, request_item, exc

                outcomes = await asyncio.gather(
                    *(
                        run_supplement(target, request_item)
                        for target, request_item in selected_requests
                    )
                )
                responses: list[dict[str, Any]] = []
                round_errors: list[dict[str, Any]] = []
                supplement_budget_error: BudgetExceeded | None = None
                for target, request_item, outcome in outcomes:
                    if isinstance(outcome, BudgetExceeded):
                        supplement_budget_error = outcome
                        safe = self._safe_exception(outcome)
                        round_errors.append(
                            {
                                "expert_id": target["id"],
                                "expert_name": target["name"],
                                "error": safe,
                            }
                        )
                        _event(
                            session,
                            "error",
                            f"{target['name']} 的补充评估因预算耗尽未完成：{safe}",
                            f"{target['name']}'s supplemental assessment stopped at the budget limit: {safe}",
                            actor_id=target["id"],
                        )
                        continue
                    if isinstance(outcome, Exception):
                        safe = self._safe_exception(outcome)
                        target["status"] = "error"
                        target["error"] = safe
                        round_errors.append(
                            {
                                "expert_id": target["id"],
                                "expert_name": target["name"],
                                "error": safe,
                            }
                        )
                        _event(
                            session,
                            "error",
                            f"{target['name']} 的补充评估失败：{safe}",
                            f"{target['name']}'s supplemental assessment failed: {safe}",
                            actor_id=target["id"],
                        )
                        continue
                    result, normalized = outcome
                    if isinstance(normalized, Exception):
                        safe = self._safe_exception(normalized)
                        target["status"] = "error"
                        target["error"] = safe
                        round_errors.append(
                            {
                                "expert_id": target["id"],
                                "expert_name": target["name"],
                                "error": safe,
                            }
                        )
                        _event(session, "error", f"{target['name']} 补充输出格式无效：{safe}", f"{target['name']} returned invalid supplemental output: {safe}", actor_id=target["id"])
                        continue
                    self._apply_result_metadata(target, result)
                    target["status"] = "challenged"
                    target["error"] = ""
                    responses.append(
                        {
                            "expert_id": target["id"],
                            "expert_name": target["name"],
                            **normalized,
                        }
                    )
                    session["relations"].append(
                        {
                            "id": f"rel-adaptive-{round_number}-{target['id']}",
                            "from": "chair",
                            "to": target["id"],
                            "type": "evidence_request",
                            "label": _relation_label("evidence_request", locale),
                            "rationale": request_item.get("reason", ""),
                            "round": round_number + 1,
                        }
                    )
                    _event(
                        session,
                        "independent",
                        f"{target['name']} 完成主席要求的补充评估。",
                        f"{target['name']} completed the Chair's supplemental request.",
                        actor_id=target["id"],
                    )
                before_signatures = _evidence_signatures(
                    {
                        "experts": successful_independent,
                        "supplemental_rounds": session.get(
                            "supplemental_rounds", []
                        ),
                    }
                )
                candidate_round = {
                    "id": f"supp-{round_number}",
                    "round": round_number,
                    "trigger": decision["rationale"],
                    "responses": responses,
                    "errors": round_errors,
                    "status": (
                        "complete"
                        if responses and not round_errors
                        else "partial"
                        if responses
                        else "failed"
                    ),
                    "is_demo": False,
                }
                after_signatures = _evidence_signatures(
                    {
                        "experts": successful_independent,
                        "supplemental_rounds": [
                            *session.get("supplemental_rounds", []),
                            candidate_round,
                        ],
                    }
                )
                evidence_gain = len(after_signatures - before_signatures)
                candidate_round["evidence_gain"] = evidence_gain
                session["supplemental_rounds"].append(candidate_round)
                session["_last_evidence_gain"] = evidence_gain
                session["rounds_completed"] = sum(
                    1
                    for item in session["supplemental_rounds"]
                    if item.get("status") in {"complete", "partial"}
                )
                if round_errors:
                    session["degraded"] = True
                    session["degraded_reason"] = (
                        "One or more supplemental expert calls failed; failures are retained without fabricated responses."
                    )
                self._checkpoint(session)
                if supplement_budget_error is not None:
                    session["degraded"] = True
                    session["degraded_reason"] = (
                        "Provider budget exhausted during supplemental re-evaluation."
                    )
                    self._set_stop_record(
                        session,
                        "budget_exhausted",
                        round_number=round_number,
                        duplicate_requests=duplicate_requests,
                        evidence_gain=evidence_gain,
                    )
                    self._checkpoint(session)
                    raise supplement_budget_error
                if not responses:
                    terminal_reason = "supplemental_round_failed"
                    self._event(
                        session,
                        "decision",
                        "补充请求均失败，主席停止继续迭代并保留失败记录。",
                        "All supplemental requests failed; the workflow stopped and retained the failure record.",
                    )
                    self._set_stop_record(
                        session,
                        terminal_reason,
                        round_number=round_number,
                        duplicate_requests=duplicate_requests,
                        evidence_gain=0,
                    )
                    break
                if evidence_gain == 0:
                    terminal_reason = "no_progress"
                    session["degraded"] = True
                    session["degraded_reason"] = (
                        "Supplemental round added no new evidence or revisions; the loop stopped to prevent repetition."
                    )
                    session["adaptive_decisions"].append(
                        {
                            "id": f"adaptive-no-progress-{round_number}",
                            "round": round_number,
                            "decision": "finish",
                            "rationale": _pick(
                                locale,
                                "The supplemental answer repeated existing claims without new evidence or revisions, so another round would not be useful.",
                                "补充回答重复了既有主张，未增加新证据或修正，因此继续追加回合不会产生价值。",
                            ),
                            "requests": [],
                            "questions_for_user": [],
                            "is_demo": False,
                            "terminal": True,
                            "stop_reason": terminal_reason,
                        }
                    )
                    self._set_stop_record(
                        session,
                        terminal_reason,
                        round_number=round_number,
                        duplicate_requests=duplicate_requests,
                        evidence_gain=0,
                    )
                    break
                round_number += 1

            if session.get("stop_record") is None:
                terminal_reason = terminal_reason or (
                    "round_cap"
                    if session.get("rounds_completed", 0)
                    >= int(session.get("max_rounds", 0))
                    else "evaluation_complete"
                )
                self._set_stop_record(
                    session,
                    terminal_reason,
                    round_number=int(session.get("rounds_completed", 0)),
                    duplicate_requests=duplicate_requests,
                )
                self._checkpoint(session)

            await self._synthesize_real(
                session,
                chair,
                endpoints,
                question=question,
                interpretation=interpretation,
                panel_rationale=panel_rationale,
                manual_mode=False,
            )
            self._finalize_real_session(session, manual_mode=False)

    async def _run_manual_real(
        self, session: dict[str, Any], runtime: dict[str, Any]
    ) -> None:
        session_id = session["id"]
        endpoints = [runtime["real_provider"]]
        lock = self._locks[session_id]
        async with lock:
            session = self._runs.get(session_id) or session
            locale = session["locale"]
            mode = session["personalization_mode"]
            question = session["question"]
            profile = session.get("personalization_snapshot") or _initial_profile(mode)
            responses = runtime["manual_responses"]
            criteria = [
                _pick(locale, "Coverage of the question", "对问题的覆盖范围"),
                _pick(locale, "Evidence and source clarity", "证据与来源清晰度"),
                _pick(locale, "Reasoning and trade-offs", "推理与权衡"),
                _pick(locale, "Uncertainty and limits", "不确定性与边界"),
                _pick(locale, "Actionability and human agency", "可行动性与用户自主"),
            ]
            manual_experts = [
                build_manual_expert(response, idx, locale)
                for idx, response in enumerate(responses, start=1)
            ]
            for expert in manual_experts:
                expert.setdefault("requested_provider", expert["assigned_provider"])
                expert.setdefault("requested_model", expert["assigned_model"])
                expert.setdefault("fallback_from", None)
                expert.setdefault("model_calls", [])
            permanent_and_chair = self._assemble_real_experts([], endpoints, locale)
            chair = permanent_and_chair[-1]
            session["experts"] = manual_experts + permanent_and_chair
            session["model_comparison"] = build_manual_comparisons(
                responses, criteria, locale
            )
            session["context_manifest"] = self._real_context_manifests(
                session, session["experts"], endpoints
            )
            session["status"] = "running"
            session["current_stage"] = "interpretation"
            session["updated_at"] = utc_now()
            _event(
                session,
                "session",
                f"开始手动比较自动审查：{len(responses)} 份用户提交回答，由 {endpoints[0][0]}/{endpoints[0][1]} 交叉评审。",
                f"Started automatic review of {len(responses)} user-submitted responses using {endpoints[0][0]}/{endpoints[0][1]}.",
            )
            self._checkpoint(session)

            context_items = _profile_context_items(profile, mode, post_ranking=True)
            if mode in {"personalised", "challenge_me"} and context_items:
                context_note = (
                    "Authorised current-run context: "
                    + " | ".join(context_items)
                    + (
                        " Challenge the task framing and actively surface strongest counter-evidence and alternatives."
                        if mode == "challenge_me"
                        else ""
                    )
                )
            elif mode == "challenge_me":
                context_note = (
                    "Challenge Me: no stored profile is authorised. Challenge the task framing "
                    "and surface strongest counter-evidence and alternatives."
                )
            else:
                context_note = (
                    "Use the current task only; no stored personal context was authorised for this run."
                )
            system_prompt, user_prompt = task_interpretation_prompt(
                question, locale, mode, context_note
            )
            try:
                interpretation_result = await self._call_role(
                    session,
                    chair,
                    endpoints,
                    system_prompt=system_prompt,
                    user_prompt=user_prompt,
                    schema_name="task_interpretation",
                    max_tokens=min(self.settings.max_tokens, 1800),
                )
                self._apply_result_metadata(chair, interpretation_result)
                interpretation = normalize_interpretation(interpretation_result.data)
                interpretation["evaluation_criteria"] = criteria
                interpretation["task_type"] = "Manual response comparison"
                interpretation["summary"] = _pick(
                    locale,
                    f"Compare {len(responses)} user-submitted responses without treating them as AI-generated by this system. Automatic cross-review is performed by the selected real provider.",
                    f"比较 {len(responses)} 份用户提交的回答，不把它们当作本系统生成；由所选真实供应商执行自动交叉评审。",
                )
            except BudgetExceeded:
                raise
            except Exception as exc:
                raise ProviderError(
                    f"Task interpretation failed for manual auto-review: {self._safe_exception(exc)}"
                ) from exc
            session["interpretation"] = interpretation
            _event(
                session,
                "interpretation",
                "已确认手动回答来源、评审标准与证据核验边界。",
                "Confirmed manual origins, review criteria and evidence-verification boundaries.",
            )
            session["current_stage"] = "experts"
            _event(
                session,
                "assembly",
                "已将手动回答作为固定证据对象，并加入四位常驻评审与主席。",
                "Treated manual responses as fixed evidence objects and added four permanent reviewers plus the Chair.",
            )
            self._checkpoint(session)

            reviewers = [
                expert
                for expert in permanent_and_chair
                if expert["archetype"] in {"explorer", "critic", "auditor", "outsider"}
            ]
            session["current_stage"] = "cross_review"
            await self._perform_cross_reviews(
                session,
                reviewers,
                manual_experts,
                endpoints,
                question=question,
                criteria=criteria,
                round_number=1,
            )
            self._link_model_comparison_identity(session)
            auditor = next(
                (expert for expert in permanent_and_chair if expert["id"] == "auditor"),
                None,
            )
            await self._perform_bias_audit(
                session,
                auditor,
                manual_experts,
                endpoints,
                question=question,
            )
            session["current_stage"] = "reevaluation"
            session["adaptive_decisions"] = [
                {
                    "id": "adaptive-manual-0",
                    "round": 0,
                    "decision": "finish",
                    "rationale": _pick(
                        locale,
                        "Manual responses are fixed evidence inputs and cannot be regenerated by the system. After real cross-review and bias audit, the Chair proceeds to synthesis without extra rounds.",
                        "手动回答是固定证据输入，系统不能改写或重新生成。真实交叉评审与偏见审查后，主席直接综合，不追加补充回合。",
                    ),
                    "requests": [],
                    "questions_for_user": [
                        _pick(locale, "Which factual claims should be verified against primary sources first?", "哪些事实主张应最先用一手来源核实？")
                    ],
                    "is_demo": False,
                    "terminal": True,
                    "stop_reason": "manual_fixed_inputs",
                }
            ]
            self._set_stop_record(
                session,
                "manual_fixed_inputs",
                round_number=0,
                duplicate_requests=0,
                evidence_gain=0,
            )
            _event(
                session,
                "decision",
                "手动回答固定不可改写，真实评审后直接进入综合。",
                "Manual responses are fixed; after real review the workflow proceeds directly to synthesis.",
            )
            await self._synthesize_real(
                session,
                chair,
                endpoints,
                question=question,
                interpretation=interpretation,
                panel_rationale=_pick(
                    locale,
                    "Permanent reviewers inspect anonymised manual responses; the Chair integrates findings without voting and never presents pasted text as machine-generated.",
                    "常驻评审检查匿名手动回答；主席不投票地综合发现，且绝不把粘贴文本写成模型生成。",
                ),
                manual_mode=True,
            )
            self._finalize_real_session(session, manual_mode=True)

    # ---------- history, editing, actions ----------

    async def delete_session(self, session_id: str) -> None:
        task = self._tasks.get(session_id)
        if task and not task.done():
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
        lock = self._locks[session_id]
        async with lock:
            existed = (
                session_id in self._runs
                or session_id in self._saved_ids
                or self.store.get_session(session_id) is not None
            )
            self._runs.pop(session_id, None)
            self._saved_ids.discard(session_id)
            self.store.delete_session(session_id)
        self._locks.pop(session_id, None)
        if not existed:
            raise CouncilNotFound(_pick("en", "Session not found.", "未找到该评估记录。"))

    def _validate_expert_assignment(
        self,
        provider: str,
        requested_model: str | None,
        current_model: str | None = None,
    ) -> tuple[str, str]:
        provider = provider.strip().lower()
        if provider == "demo":
            return "demo", (requested_model or "council-demo-v1").strip()
        if provider == "manual":
            return "manual", (requested_model or current_model or "Manual").strip()
        if provider not in {"openai", "deepseek"}:
            raise CouncilInputError(
                "assigned_provider must be one of demo, openai, deepseek or manual."
            )
        catalog = self.registry.configured_provider(provider).config.models
        model = requested_model
        if model is None:
            model = current_model if current_model in catalog else catalog[0]
        if model not in catalog:
            raise CouncilInputError(
                f"Model '{model}' is not configured in the backend catalog for {provider}. "
                "Update the provider's *_MODELS environment variable first."
            )
        return provider, model

    async def patch_session(
        self, session_id: str, req: PatchSessionRequest
    ) -> dict[str, Any]:
        lock = self._locks[session_id]
        async with lock:
            session = self._internal_session(session_id)
            if session is None:
                raise CouncilNotFound(_pick("en", "Session not found.", "未找到该评估记录。"))
            if (req.experts or req.delete_expert_ids) and session["status"] in {
                "queued",
                "running",
            }:
                raise CouncilConflict(
                    "Experts cannot be edited while an evaluation is running."
                )
            deleted_ids = set(req.delete_expert_ids)
            expert_ids = {expert["id"] for expert in session.get("experts", [])}
            if "chair" in deleted_ids:
                raise CouncilInputError("The Chair is a permanent role and cannot be deleted.")
            unknown_deletes = deleted_ids - expert_ids
            if unknown_deletes:
                raise CouncilInputError(
                    "Unknown expert id(s) for deletion: " + ", ".join(sorted(unknown_deletes))
                )
            if (deleted_ids or req.experts) and len(expert_ids - deleted_ids) < 3:
                raise CouncilInputError(
                    "At least three experts must remain, including the Chair."
                )

            expert_by_id = {
                expert["id"]: expert for expert in session.get("experts", [])
            }
            changed_ids: list[str] = []
            for patch in req.experts or []:
                if patch.id in deleted_ids:
                    raise CouncilInputError(
                        f"Expert '{patch.id}' cannot be edited and deleted in the same request."
                    )
                expert = expert_by_id.get(patch.id)
                if expert is None:
                    raise CouncilInputError(f"Unknown expert id: {patch.id}")
                if patch.name is not None:
                    expert["name"] = patch.name
                    initials = "".join(
                        part[0]
                        for part in re.findall(
                            r"[A-Za-z0-9\u3400-\u9fff]+", patch.name
                        )[:2]
                    ).upper()
                    if initials:
                        expert["initials"] = initials
                if patch.role is not None:
                    expert["role"] = patch.role
                if patch.expertise is not None:
                    expert["expertise"] = patch.expertise
                if patch.objectives is not None:
                    expert["objectives"] = patch.objectives
                if patch.assigned_provider is not None or patch.assigned_model is not None:
                    provider = patch.assigned_provider or expert["assigned_provider"]
                    model = patch.assigned_model
                    resolved_provider, resolved_model = self._validate_expert_assignment(
                        provider, model, expert.get("assigned_model")
                    )
                    expert["assigned_provider"] = resolved_provider
                    expert["assigned_model"] = resolved_model
                    expert["requested_provider"] = resolved_provider
                    expert["requested_model"] = resolved_model
                    expert["fallback_from"] = None
                    expert["is_demo"] = resolved_provider == "demo"
                changed_ids.append(patch.id)

            if deleted_ids:
                session["experts"] = [
                    expert
                    for expert in session.get("experts", [])
                    if expert["id"] not in deleted_ids
                ]
                session["relations"] = [
                    relation
                    for relation in session.get("relations", [])
                    if relation.get("from") not in deleted_ids
                    and relation.get("to") not in deleted_ids
                ]
                session["cross_reviews"] = [
                    review
                    for review in session.get("cross_reviews", [])
                    if review.get("reviewer_id") not in deleted_ids
                    and review.get("target_expert_id") not in deleted_ids
                ]
                session["context_manifest"] = [
                    item
                    for item in session.get("context_manifest", [])
                    if item.get("recipient") not in deleted_ids
                ]
                for round_item in session.get("supplemental_rounds", []):
                    round_item["responses"] = [
                        response
                        for response in round_item.get("responses", [])
                        if response.get("expert_id") not in deleted_ids
                    ]
                for round_item in session.get("special_rounds", []):
                    round_item["responses"] = [
                        response
                        for response in round_item.get("responses", [])
                        if response.get("expert_id") not in deleted_ids
                    ]
                for decision in session.get("adaptive_decisions", []):
                    for request_item in decision.get("requests", []):
                        if request_item.get("target_expert_id") in deleted_ids:
                            request_item["target_expert_id"] = None
                report = session.get("report")
                if report:
                    for bucket in ("agreement",):
                        for item in report.get(bucket, []):
                            item["expert_ids"] = [
                                value
                                for value in item.get("expert_ids", [])
                                if value not in deleted_ids
                            ]
                    for item in report.get("disagreements", []):
                        for position in item.get("positions", []):
                            position["expert_ids"] = [
                                value
                                for value in position.get("expert_ids", [])
                                if value not in deleted_ids
                            ]
                    for item in report.get("minority_opinions", []):
                        item["expert_ids"] = [
                            value
                            for value in item.get("expert_ids", [])
                            if value not in deleted_ids
                        ]
                    for item in report.get("overlooked_alternatives", []):
                        item["proposed_by"] = [
                            value
                            for value in item.get("proposed_by", [])
                            if value not in deleted_ids
                        ]
                    personalisation = report.get("personalisation")
                    if personalisation:
                        for option in personalisation.get("options", []):
                            option["expert_support"] = [
                                value
                                for value in option.get("expert_support", [])
                                if value not in deleted_ids
                            ]
                private_map = session.get("_private_identity_map")
                if isinstance(private_map, dict):
                    for alias, row in list(private_map.items()):
                        if isinstance(row, dict) and row.get("expert_id") in deleted_ids:
                            private_map.pop(alias, None)
                    session["public_review_artifact"] = [
                        row
                        for row in session.get("public_review_artifact", [])
                        if row.get("anonymous_id") in private_map
                    ]

            if req.title is not None:
                session["title"] = req.title
            private_map = session.get("_private_identity_map")
            if isinstance(private_map, dict):
                for patch in req.experts or []:
                    expert = expert_by_id.get(patch.id)
                    if expert is None:
                        continue
                    for row in private_map.values():
                        if isinstance(row, dict) and row.get("expert_id") == patch.id:
                            row["expert_name"] = expert.get("name")
                            row["role"] = expert.get("role")
                            row["provider"] = expert.get("assigned_provider")
                            row["model"] = expert.get("assigned_model")
                            row["fallback_from"] = expert.get("fallback_from")
            if changed_ids or deleted_ids or req.title is not None:
                _event(
                    session,
                    "action",
                    "已更新评估设置"
                    + (
                        f"：编辑 {len(changed_ids)} 位、删除 {len(deleted_ids)} 位专家；既有回答未被改写。"
                        if changed_ids or deleted_ids
                        else "：重命名评估记录。"
                    ),
                    "Updated evaluation settings"
                    + (
                        f": edited {len(changed_ids)} and removed {len(deleted_ids)} role(s); existing findings were not regenerated."
                        if changed_ids or deleted_ids
                        else ": renamed evaluation."
                    ),
                )
                session["updated_at"] = utc_now()
                session["elapsed_ms"] = _elapsed_ms(session)
                self._checkpoint(session)
            return public_session_view(session)

    def _demo_responder_groups(
        self, session: dict[str, Any], action: str, target_id: str | None
    ) -> list[dict[str, Any]]:
        experts = session.get("experts", [])
        by_id = {expert["id"]: expert for expert in experts}
        if target_id and target_id in by_id:
            return [by_id[target_id]]
        domains = [
            expert
            for expert in experts
            if expert.get("kind") == "domain" and expert.get("archetype") != "chair"
        ]
        if action == "what_missing":
            wanted = ["explorer"]
            if domains:
                wanted.append(domains[0]["id"])
        elif action == "challenge_consensus":
            wanted = ["critic", "outsider"]
        elif action == "reopen":
            wanted = [domains[0]["id"]] if domains else []
            wanted.append("critic")
        else:
            wanted = ["chair"]
            if domains:
                wanted.append(domains[0]["id"])
        return [by_id[item] for item in wanted if item in by_id]

    def _demo_special_response(
        self,
        session: dict[str, Any],
        expert: dict[str, Any],
        action: str,
        prompt: str,
        locale: str,
    ) -> dict[str, Any]:
        report = session.get("report") or {}
        alternatives = report.get("overlooked_alternatives", [])
        disagreements = report.get("disagreements", [])
        minority = report.get("minority_opinions", [])
        actions = report.get("recommended_actions", [])
        change = report.get("what_could_change_conclusion", [])
        unresolved = report.get("unresolved_questions", [])
        limitations = (report.get("evidence_and_limitations") or {}).get(
            "limitations", []
        )
        if action == "what_missing":
            summary = (
                _pick(
                    locale,
                    "A new Demo blind-spot pass searched beyond the existing option set. "
                    + (
                        alternatives[0]["description"]
                        if alternatives
                        else "The strongest additional lens is to test a reversible alternative before commitment."
                    ),
                    "新一轮 Demo 盲点审查专门寻找现有选项之外的方向。"
                    + (
                        alternatives[0]["description"]
                        if alternatives
                        else "最强的补充视角是先测试一个可逆替代方案，再作承诺。"
                    ),
                )
            )
            points = [
                f"{item.get('title', '')} — {item.get('description', '')}"
                for item in alternatives[:4]
            ]
            if disagreements:
                points.append(
                    _pick(
                        locale,
                        "Unresolved question to keep open: " + disagreements[0].get("title", ""),
                        "仍应保持开放的问题：" + disagreements[0].get("title", ""),
                    )
                )
            if not points:
                points = [
                    _pick(locale, "Test a hybrid option and explicit non-action.", "加入混合式选项与明确的不行动路径。"),
                    _pick(locale, "Ask whose constraints are absent from the framing.", "追问哪些人的约束未进入框架。"),
                ]
            uncertainties = unresolved[:3] or [
                _pick(locale, "Additional context could change which omission matters most.", "更多语境会改变哪项遗漏最关键。")
            ]
        elif action == "challenge_consensus":
            lead = disagreements[0] if disagreements else None
            summary = (
                _pick(
                    locale,
                    "This Demo counter-case deliberately attacks the emerging consensus. "
                    + (
                        lead["why_it_matters"]
                        if lead
                        else "The strongest challenge is that a fluent, balanced recommendation may still hide an untested assumption."
                    ),
                    "本轮 Demo 反方审查刻意挑战正在形成的共识。"
                    + (
                        lead["why_it_matters"]
                        if lead
                        else "最强挑战是：流畅而平衡的建议仍可能隐藏未经检验的假设。"
                    ),
                )
            )
            points = []
            if lead:
                for position in lead.get("positions", [])[:3]:
                    points.append(
                        f"{position.get('label', '')}: {position.get('claim', '')}"
                    )
            points.extend(
                f"{item.get('title', '')} — {item.get('position', '')}"
                for item in minority[:2]
            )
            if not points:
                points = [
                    _pick(locale, "The majority case may rely on an unstated value priority.", "主流结论可能依赖未说明的价值优先级。"),
                    _pick(locale, "A low-cost counter-test could falsify the leading recommendation.", "低成本反例测试可能证伪领先建议。"),
                ]
            uncertainties = unresolved[:2] + [
                _pick(locale, "A real-world test is required before treating the counter-case as established.", "在把反例当作既定事实前，需要现实验证。")
            ]
        elif action == "reopen":
            summary = _pick(
                locale,
                "The user supplied new information and reopened the discussion. In this clearly labelled Demo, that update is treated as user-supplied and unverified until checked.",
                "用户补充了新信息并重新开启讨论。在这个明确标注的 Demo 中，该更新被视为用户提供且未核实，需进一步验证。",
            )
            if len(prompt) > 20:
                summary += " " + prompt[:240] + ("…" if len(prompt) > 240 else "")
            points = change[:3] or [
                _pick(locale, "Compare the new information with the stated conclusion-change conditions.", "把新信息与预设的结论改变条件逐项比较。")
            ]
            points.extend(
                f"{item.get('title', '')}: {item.get('description', '')}"
                for item in actions[:2]
            )
            uncertainties = [
                _pick(locale, "The new information has not been independently verified.", "新信息尚未经过独立核实。")
            ] + unresolved[:2]
        else:  # follow_up
            summary = _pick(
                locale,
                "This Demo response addresses the follow-up using the recorded report only; it is not a new real-model call.",
                "此 Demo 回答只根据已记录报告回应追问；它不是新的真实模型调用。",
            )
            if prompt:
                summary += " " + _pick(locale, "Follow-up: ", "追问：") + prompt[:180]
            points = [
                f"{item.get('title', '')}: {item.get('description', '')}"
                for item in actions[:3]
            ]
            if lead_agreements := report.get("agreement", []):
                points.insert(
                    0,
                    f"{lead_agreements[0].get('title', '')} — {lead_agreements[0].get('description', '')}",
                )
            points = points[:4] or [
                _pick(locale, "Use the report's explicit disagreement and evidence boundaries to answer more narrowly.", "依据报告中的明确分歧与证据边界给出更窄回答。")
            ]
            uncertainties = unresolved[:2] or limitations[:2] or [
                _pick(locale, "A real-model follow-up would be needed for deeper domain-specific detail.", "需要真实模型追问才能获得更深领域细节。")
            ]
        return {
            "expert_id": expert["id"],
            "expert_name": expert["name"],
            "role": expert["role"],
            "summary": summary,
            "points": points,
            "uncertainties": uncertainties,
            "is_demo": True,
        }

    def _session_endpoints(self, session: dict[str, Any]) -> list[tuple[str, str]]:
        chair = next(
            (item for item in session.get("experts", []) if item.get("id") == "chair"),
            None,
        )
        endpoints: list[tuple[str, str]] = []
        candidates: list[dict[str, Any]] = []
        if chair:
            candidates.append(chair)
        candidates.extend(session.get("experts", []))
        for expert in candidates:
            provider = expert.get("assigned_provider")
            model = expert.get("assigned_model")
            if provider not in {"openai", "deepseek"}:
                continue
            pair = (provider, model)
            if pair in endpoints:
                continue
            try:
                provider_obj, resolved = self.registry.resolve_model(provider, model)
            except Exception:
                continue
            pair = (provider_obj.provider_id, resolved)
            if pair not in endpoints:
                endpoints.append(pair)
        if not endpoints:
            raise ProviderUnavailable(
                "This action requires a configured real provider, but the session has no real model endpoint. Use a Demo session or configure a provider."
            )
        for provider_id, model in endpoints:
            self.registry.require_connected(provider_id, model)
        return endpoints

    async def _run_special_action(
        self,
        session: dict[str, Any],
        action: str,
        prompt: str,
        target_id: str | None,
        locale: str,
    ) -> dict[str, Any]:
        responders = self._demo_responder_groups(session, action, target_id)
        if not responders:
            raise CouncilInputError("No suitable expert is available for this action.")
        is_demo_action = bool(session.get("is_demo")) or all(
            expert.get("assigned_provider") == "demo" for expert in responders
        )
        round_errors: list[dict[str, Any]] = []
        if is_demo_action:
            responses = [
                self._demo_special_response(session, expert, action, prompt, locale)
                for expert in responders
            ]
        else:
            endpoints = self._session_endpoints(session)
            report = session.get("report") or {}
            report_context = {
                "executive_summary": report.get("executive_summary", []),
                "agreements": report.get("agreement", []),
                "disagreements": report.get("disagreements", []),
                "minority_opinions": report.get("minority_opinions", []),
                "recommended_actions": report.get("recommended_actions", []),
                "evidence_limitations": report.get("evidence_and_limitations", {}),
                "unresolved_questions": report.get("unresolved_questions", []),
            }
            action_prompts = {
                "what_missing": _pick(
                    locale,
                    "Start a fresh blind-spot pass. Identify the most important overlooked alternatives, stakeholders, counter-cases or assumptions, and propose how to test them.",
                    "开启新一轮盲点审查。找出最重要的被忽略替代方案、利益相关者、反例或假设，并提出验证方式。",
                ),
                "challenge_consensus": _pick(
                    locale,
                    "Construct the strongest reasoned challenge to the current mainstream conclusion. State its basis, what would confirm or defeat it, and avoid contrarianism without evidence.",
                    "对当前主流结论提出最强且有依据的挑战。说明依据、什么会确认或推翻它，避免无证据的反调。",
                ),
            }

            async def call_responder(expert: dict[str, Any]) -> dict[str, Any]:
                if action == "reopen":
                    system_prompt, user_prompt = reopen_prompt(
                        session["question"], expert, prompt, report_context, locale
                    )
                elif action == "follow_up":
                    system_prompt, user_prompt = followup_prompt(
                        session["question"], expert, prompt, report_context, locale
                    )
                else:
                    system_prompt, user_prompt = followup_prompt(
                        session["question"],
                        expert,
                        action_prompts[action],
                        report_context,
                        locale,
                    )
                result = await self._call_role(
                    session,
                    expert,
                    endpoints,
                    system_prompt=system_prompt,
                    user_prompt=user_prompt,
                    schema_name=f"special_{action}",
                    max_tokens=min(self.settings.max_tokens, 2200),
                )
                self._apply_result_metadata(expert, result)
                data = result.data
                if not isinstance(data, dict):
                    raise JSONParseError("Special action output was not a JSON object")
                summary = text(data.get("summary"))
                points = string_list(data.get("points"), limit=8)
                uncertainties = string_list(data.get("uncertainties"), limit=8)
                if not summary or not (points or uncertainties):
                    raise JSONParseError(
                        "Special action output omitted a substantive summary and supporting points."
                    )
                return {
                    "expert_id": expert["id"],
                    "expert_name": expert["name"],
                    "role": expert["role"],
                    "summary": summary,
                    "points": points,
                    "uncertainties": uncertainties,
                    "is_demo": False,
                }

            outcomes = await asyncio.gather(
                *(call_responder(expert) for expert in responders),
                return_exceptions=True,
            )
            responses = []
            errors: list[str] = []
            budget_error: BudgetExceeded | None = None
            for expert, outcome in zip(responders, outcomes, strict=True):
                if isinstance(outcome, Exception):
                    safe = self._safe_exception(outcome)
                    expert["error"] = safe
                    errors.append(f"{expert['name']}: {safe}")
                    round_errors.append(
                        {
                            "expert_id": expert["id"],
                            "expert_name": expert["name"],
                            "error": safe,
                        }
                    )
                    if isinstance(outcome, BudgetExceeded):
                        budget_error = outcome
                    _event(
                        session,
                        "error",
                        f"{expert['name']} 的特别行动调用失败：{safe}",
                        f"{expert['name']}'s special-action call failed: {safe}",
                        actor_id=expert["id"],
                    )
                    continue
                expert["error"] = ""
                responses.append(outcome)
            if not responses:
                session["degraded"] = True
                session["degraded_reason"] = (
                    "All special-action calls failed; no response was fabricated."
                )
                if session.get("status") == "complete":
                    session["status"] = "partial"
                    session["partial"] = True
                self._checkpoint(session)
                if budget_error is not None:
                    raise ProviderUnavailable(
                        "The provider budget was exhausted before the special action completed."
                    )
                raise ProviderUnavailable(
                    "All special-action calls failed; no response was fabricated. "
                    + " | ".join(errors)
                )
            if round_errors:
                session["degraded"] = True
                session["degraded_reason"] = (
                    "A special-action expert call failed; the failed response is recorded and was not fabricated."
                )
                if session.get("status") == "complete":
                    session["status"] = "partial"
                    session["partial"] = True

        round_item = {
            "id": f"special-{uuid.uuid4().hex[:8]}",
            "action": action,
            "title": {
                "what_missing": _pick(locale, "What am I missing?", "我遗漏了什么？"),
                "challenge_consensus": _pick(
                    locale, "Challenge the consensus", "挑战主流共识"
                ),
                "follow_up": _pick(locale, "Follow-up inquiry", "继续追问"),
                "reopen": _pick(locale, "Discussion reopened", "重新开启讨论"),
            }[action],
            "prompt": prompt,
            "created_at": utc_now(),
            "responses": responses,
            "errors": round_errors,
        }
        session["special_rounds"].append(round_item)
        for response in responses:
            expert = next(
                (item for item in session["experts"] if item["id"] == response["expert_id"]),
                None,
            )
            if action == "reopen" and expert:
                expert["status"] = "challenged"
            elif action == "challenge_consensus" and expert:
                expert["status"] = "challenged"
            relation_type = (
                "challenge"
                if action in {"what_missing", "challenge_consensus", "reopen"}
                else "support"
            )
            if action == "follow_up" and any(
                word in prompt.lower()
                for word in ("challenge", "disagree", "opposite", "反驳", "质疑", "挑战")
            ):
                relation_type = "challenge"
            session["relations"].append(
                {
                    "id": f"rel-special-{round_item['id']}-{response['expert_id']}",
                    "from": response["expert_id"],
                    "to": "chair",
                    "type": relation_type,
                    "label": _relation_label(relation_type, locale),
                    "rationale": response["summary"][:400],
                    "round": max(2, session.get("rounds_completed", 0) + 1),
                }
            )
        if action == "reopen" and session.get("report"):
            report = session["report"]
            report.setdefault("decision_record", []).append(
                _pick(
                    locale,
                    "Discussion reopened with user-supplied new information: "
                    + prompt[:300]
                    + ". The update is treated as unverified until checked and is recorded in a special round.",
                    "用户提供新信息后重新开启讨论："
                    + prompt[:300]
                    + "。该更新在核实前视为未验证，并记录在特别回合中。",
                )
            )
            report.setdefault("reopened_updates", []).append(
                {
                    "supplied_at": round_item["created_at"],
                    "user_information": prompt,
                    "responses": responses,
                    "is_demo": bool(session.get("is_demo")),
                }
            )
        _event(
            session,
            "action",
            f"已执行特别行动：{round_item['title']}，新增 {len(responses)} 条回答。",
            f"Completed special action: {round_item['title']} with {len(responses)} new response(s).",
            meta={"action": action, "is_demo": is_demo_action},
        )
        session["updated_at"] = utc_now()
        session["elapsed_ms"] = _elapsed_ms(session)
        self._checkpoint(session)
        return session

    def _demo_invited_expert_finding(
        self,
        expert: dict[str, Any],
        session: dict[str, Any],
        locale: str,
    ) -> dict[str, Any]:
        role = expert["role"]
        expertise = ", ".join(expert.get("expertise", [])) or _pick(
            locale, "the invited specialty", "受邀专业领域"
        )
        question_excerpt = session["question"][:180]
        if locale == "zh":
            return finding(
                (
                    f"作为用户邀请的{role}，我从“{expertise}”出发审视问题。以下为明确标注的 Demo 模拟回答，不冒充真实模型输出。",
                    f"作为用户邀请的{role}，我从“{expertise}”出发审视问题。以下为明确标注的 Demo 模拟回答，不冒充真实模型输出。",
                ),
                [
                    (f"先围绕原题“{question_excerpt}”明确本角色的关键判断标准。", f"先围绕原题“{question_excerpt}”明确本角色的关键判断标准。"),
                    ("检查现有结论中被该专业视角正常化的假设与盲点。", "检查现有结论中被该专业视角正常化的假设与盲点。"),
                    ("提出可在真实模式下验证的证据与问题。", "提出可在真实模式下验证的证据与问题。"),
                ],
                [
                    evidence(
                        f"{expert['id']}-e1",
                        "verified_fact",
                        ("该角色由用户明确邀请加入。", "该角色由用户明确邀请加入。"),
                        ("来自操作请求。", "来自操作请求。"),
                        status="verified",
                        source_label="User action",
                    ),
                    evidence(
                        f"{expert['id']}-e2",
                        "inference",
                        (f"{role}的独特价值在于从“{expertise}”重新框定问题。", f"{role}的独特价值在于从“{expertise}”重新框定问题。"),
                        ("概念性推理，需真实领域模型或专家验证。", "概念性推理，需真实领域模型或专家验证。"),
                    ),
                    evidence(
                        f"{expert['id']}-e3",
                        "unverified_claim",
                        ("该专业视角可能改变哪些结论及其幅度，仅凭当前输入无法确定。", "该专业视角可能改变哪些结论及其幅度，仅凭当前输入无法确定。"),
                        ("缺少领域资料与具体语境。", "缺少领域资料与具体语境。"),
                    ),
                ],
                [("Demo 无法提供该专业领域的真实检索或经验数据。", "Demo 无法提供该专业领域的真实检索或经验数据。")],
                [("用可核实指标检验该角色提出的假设。", "用可核实指标检验该角色提出的假设。")],
                [("该视角旨在补充而非替代其他专家。", "该视角旨在补充而非替代其他专家。")],
            )
        return finding(
            (
                f"As the user-invited {role}, I examine the task through {expertise}. This is an explicitly labelled Demo simulation and does not pretend to be a real model response.",
                f"As the user-invited {role}, I examine the task through {expertise}. This is an explicitly labelled Demo simulation and does not pretend to be a real model response.",
            ),
            [
                (f"Define this role's decision criteria around the original task: '{question_excerpt}'.", f"Define this role's decision criteria around the original task: '{question_excerpt}'."),
                ("Identify assumptions and blind spots this specialty would notice.", "Identify assumptions and blind spots this specialty would notice."),
                ("Propose evidence and questions to verify in a real-provider run.", "Propose evidence and questions to verify in a real-provider run."),
            ],
            [
                evidence(
                    f"{expert['id']}-e1",
                    "verified_fact",
                    ("The user explicitly invited this role.", "The user explicitly invited this role."),
                    ("Directly present in the action request.", "Directly present in the action request."),
                    status="verified",
                    source_label="User action",
                ),
                evidence(
                    f"{expert['id']}-e2",
                    "inference",
                    (f"The distinctive value of {role} is to reframe the task through {expertise}.", f"The distinctive value of {role} is to reframe the task through {expertise}."),
                    ("Conceptual inference requiring real domain verification.", "Conceptual inference requiring real domain verification."),
                ),
                evidence(
                    f"{expert['id']}-e3",
                    "unverified_claim",
                    ("The magnitude and direction of this role's impact cannot be determined from the current input.", "The magnitude and direction of this role's impact cannot be determined from the current input."),
                    ("Domain evidence and specific context are missing.", "Domain evidence and specific context are missing."),
                ),
            ],
            [("Demo cannot provide real domain retrieval or empirical data for this role.", "Demo cannot provide real domain retrieval or empirical data for this role.")],
            [("Use observable criteria to test the assumptions introduced by this role.", "Use observable criteria to test the assumptions introduced by this role.")],
            [("This lens supplements rather than replaces the other experts.", "This lens supplements rather than replaces the other experts.")],
        )

    async def handle_action(
        self, session_id: str, req: ActionRequest
    ) -> dict[str, Any]:
        actionable_statuses = {"complete", "partial"}
        if req.action == "remove_bias":
            original = self._internal_session(session_id)
            if original is None:
                raise CouncilNotFound(_pick("en", "Session not found.", "未找到该评估记录。"))
            if original.get("status") not in actionable_statuses:
                raise CouncilConflict(
                    "Special actions are available only after the evaluation reaches a terminal complete or partial state."
                )
            async with self._locks[session_id]:
                original = self._internal_session(session_id)
                if original is None:
                    raise CouncilNotFound(_pick("en", "Session not found.", "未找到该评估记录。"))
                if original.get("status") not in actionable_statuses:
                    raise CouncilConflict(
                        "Special actions are available only after the evaluation reaches a terminal complete or partial state."
                    )
                _event(
                    original,
                    "action",
                    "已请求 Remove My Bias：在新的零上下文评估中隔离个人背景。",
                    "Requested Remove My Bias: isolating personal context in a new Zero Context evaluation.",
                )
                original["updated_at"] = utc_now()
                original["elapsed_ms"] = _elapsed_ms(original)
                self._checkpoint(original)
                if original["mode"] == "manual":
                    manual_experts = [
                        expert
                        for expert in original.get("experts", [])
                        if expert.get("kind") == "manual"
                    ]
                    manual_responses = [
                        {
                            "label": expert.get("name") or expert["id"],
                            "platform": (
                                expert.get("assigned_model")
                                if expert.get("assigned_provider") == "manual"
                                else "Manual"
                            ),
                            "content": expert.get("raw_response")
                            or (expert.get("findings") or {}).get("summary", ""),
                        }
                        for expert in manual_experts
                    ]
                else:
                    manual_responses = None
                chair = next(
                    (
                        item
                        for item in original.get("experts", [])
                        if item.get("id") == "chair"
                    ),
                    None,
                )
                provider = None
                model = None
                if original["mode"] == "manual" and not original.get("is_demo"):
                    if chair and chair.get("assigned_provider") in {"openai", "deepseek"}:
                        provider = chair["assigned_provider"]
                        model = chair["assigned_model"]
                elif original["mode"] == "single_model" and chair:
                    provider = chair.get("assigned_provider")
                    model = chair.get("assigned_model")
                new_req = CreateSessionRequest(
                    question=original["question"],
                    mode=original["mode"],
                    personalization_mode="zero_context",
                    use_saved_context=False,
                    max_rounds=original.get("max_rounds", 0),
                    locale=original.get("locale", "zh"),
                    demo_case_id=original.get("demo_case_id"),
                    provider=provider,
                    model=model,
                    manual_responses=manual_responses,
                    title=(original["title"][:104] + " · Zero Context")
                    if len(original["title"]) > 104
                    else original["title"] + " · Zero Context",
                    base_session_id=session_id,
                )
            created = await self.start_session(new_req)
            return {
                "session": public_session_view(original),
                "created_session_id": created["id"],
            }

        provisional = self.get_session(session_id)
        if provisional.get("status") not in actionable_statuses:
            raise CouncilConflict(
                "Special actions are available only after the evaluation reaches a terminal complete or partial state."
            )

        locale_override = req.locale
        lock = self._locks[session_id]
        async with lock:
            session = self._internal_session(session_id)
            if session is None:
                raise CouncilNotFound(_pick("en", "Session not found.", "未找到该评估记录。"))
            locale = locale_override or session.get("locale", "zh")
            if session.get("status") not in actionable_statuses:
                raise CouncilConflict(
                    "Special actions are available only after the evaluation reaches a terminal complete or partial state."
                )
            if req.action == "manual_rating":
                if not req.model_id or not req.rating:
                    raise CouncilInputError(
                        "manual_rating requires both model_id and rating."
                    )
                item = next(
                    (
                        comparison
                        for comparison in session.get("model_comparison", [])
                        if comparison.get("id") == req.model_id
                    ),
                    None,
                )
                if item is None:
                    raise CouncilInputError(
                        f"No model comparison item found for id '{req.model_id}'."
                    )
                rating = req.rating.model_dump()
                item["human_rating"] = rating
                session.setdefault("manual_ratings", {})[req.model_id] = rating
                _event(
                    session,
                    "action",
                    f"已保存对“{item.get('label')}”的人工评分。",
                    f"Saved human rating for '{item.get('label')}'.",
                    meta={"model_id": req.model_id},
                )
                session["updated_at"] = utc_now()
                session["elapsed_ms"] = _elapsed_ms(session)
                self._checkpoint(session)
                return {"session": public_session_view(session)}

            if req.action == "ask_expert":
                if req.expert is None:
                    raise CouncilInputError(
                        "ask_expert requires expert {name, role, expertise, objectives}."
                    )
                incoming = req.expert
                provider_requested = (
                    incoming.assigned_provider
                    or (
                        "demo"
                        if session.get("is_demo")
                        else (
                            "manual"
                            if session.get("mode") == "manual"
                            and not any(
                                expert.get("assigned_provider") in {"openai", "deepseek"}
                                for expert in session.get("experts", [])
                            )
                            else None
                        )
                    )
                )
                chair = next(
                    (
                        expert
                        for expert in session.get("experts", [])
                        if expert.get("id") == "chair"
                    ),
                    None,
                )
                if provider_requested is None:
                    if chair and chair.get("assigned_provider") in {"openai", "deepseek"}:
                        provider_requested = chair["assigned_provider"]
                    else:
                        provider_requested = "demo"
                if provider_requested == "manual":
                    raise CouncilInputError(
                        "A newly invited role needs a generating provider; manual is only for pasted responses."
                    )
                current_model = chair.get("assigned_model") if chair else None
                provider, model = self._validate_expert_assignment(
                    provider_requested,
                    incoming.assigned_model,
                    current_model,
                )
                if provider in {"openai", "deepseek"}:
                    self.registry.require_connected(provider, model)
                if provider == "demo" and not session.get("is_demo"):
                    # A user may explicitly assign demo to an invited role in a real session;
                    # it will remain visibly labelled Demo.
                    pass
                expert_id = f"invited-{uuid.uuid4().hex[:8]}"
                name = incoming.name.strip()[:100]
                initials = (
                    "".join(
                        part[0]
                        for part in re.findall(
                            r"[A-Za-z0-9\u3400-\u9fff]+", name
                        )[:2]
                    ).upper()
                    or "AI"
                )
                new_expert = {
                    "id": expert_id,
                    "name": name,
                    "role": incoming.role.strip()[:140],
                    "kind": "domain",
                    "archetype": "user_invited_expert",
                    "initials": initials[:2],
                    "accent": "clay",
                    "expertise": incoming.expertise[:8]
                    or [_pick(locale, "User-invited expertise", "用户邀请的专业能力")],
                    "objectives": incoming.objectives[:8]
                    or [
                        _pick(
                            locale,
                            "Examine overlooked implications from this professional perspective.",
                            "从该专业视角审查被忽略的影响。",
                        )
                    ],
                    "assigned_provider": provider,
                    "assigned_model": model,
                    "requested_provider": provider,
                    "requested_model": model,
                    "fallback_from": None,
                    "model_calls": [],
                    "status": "thinking",
                    "selection_reason": _pick(
                        locale,
                        "Invited explicitly by the user during the session.",
                        "由用户在评估过程中明确邀请加入。",
                    ),
                    "context_received": [],
                    "is_demo": provider == "demo",
                }
                session["experts"].append(new_expert)
                self._add_private_identity_mapping(session, new_expert)
                if provider == "demo":
                    personal_context = []
                    new_expert["findings"] = self._demo_invited_expert_finding(
                        new_expert, session, locale
                    )
                    new_expert["status"] = "complete"
                    new_expert["response_time_ms"] = 1
                    new_expert["context_received"] = [
                        _pick(
                            locale,
                            "Current task and explicitly disclosed Demo simulation",
                            "当前任务与明确披露的 Demo 模拟",
                        )
                    ]
                    _event(
                        session,
                        "independent",
                        f"新专家 {name} 已加入，并以 Demo 模拟方式完成分析。",
                        f"Invited expert {name} joined and completed a clearly labelled Demo analysis.",
                        actor_id=expert_id,
                        meta={"is_demo": True},
                    )
                else:
                    personal_context = _profile_context_items(
                        session.get("personalization_snapshot") or {},
                        session.get("personalization_mode", "zero_context"),
                        post_ranking=False,
                    )
                    system_prompt, user_prompt = independent_prompt(
                        session["question"],
                        session.get("interpretation") or {},
                        new_expert,
                        locale,
                        personal_context,
                        session.get("personalization_mode", "zero_context"),
                    )
                    endpoints = self._session_endpoints(session)
                    # Ensure an explicitly chosen provider/model is first and available.
                    if (provider, model) not in endpoints:
                        endpoints.insert(0, (provider, model))
                    new_expert["context_received"] = (
                        [_pick(locale, "Current task only", "仅当前任务")]
                        if not personal_context
                        else [_pick(locale, "Authorised profile fields + current task", "授权档案字段 + 当前任务")]
                    )
                    try:
                        result = await self._call_role(
                            session,
                            new_expert,
                            endpoints,
                            system_prompt=system_prompt,
                            user_prompt=user_prompt,
                            schema_name="invited_expert_finding",
                            max_tokens=self.settings.max_tokens,
                        )
                        new_expert["findings"] = normalize_finding(
                            result.data,
                            f"{expert_id}-invited",
                            trusted_sources=self._trusted_sources(),
                        )
                        self._apply_result_metadata(new_expert, result)
                        new_expert["status"] = "complete"
                        new_expert["error"] = ""
                        _event(
                            session,
                            "independent",
                            f"新专家 {name} 已加入并完成独立分析。",
                            f"Invited expert {name} joined and completed an independent analysis.",
                            actor_id=expert_id,
                        )
                    except BudgetExceeded as exc:
                        safe = self._safe_exception(exc)
                        new_expert["status"] = "error"
                        new_expert["error"] = safe
                        session["degraded"] = True
                        session["degraded_reason"] = (
                            "Provider budget exhausted during invited-expert analysis."
                        )
                        if session.get("status") == "complete":
                            session["status"] = "partial"
                            session["partial"] = True
                        self._checkpoint(session)
                        raise ProviderUnavailable(
                            "Provider budget exhausted before the invited expert could complete."
                        ) from exc
                    except Exception as exc:
                        safe = self._safe_exception(exc)
                        new_expert["status"] = "error"
                        new_expert["error"] = safe
                        _event(
                            session,
                            "error",
                            f"新专家 {name} 调用失败，未伪造回答：{safe}",
                            f"Invited expert {name} failed; no response was fabricated: {safe}",
                            actor_id=expert_id,
                        )
                session["context_manifest"].append(
                    _manifest(
                        f"invited:{expert_id}",
                        expert_id,
                        [
                            _pick(locale, "Current task and role objectives", "当前任务与角色目标"),
                            *(
                                [_pick(locale, "Authorised profile fields", "授权档案字段")]
                                if personal_context
                                else []
                            ),
                        ],
                        [
                            _pick(locale, "Peer answers and prior reports", "同伴回答与既有报告"),
                            _pick(locale, "Unapproved personal history", "未授权个人历史"),
                        ],
                        _pick(locale, "Invited role receives an independent new-analysis context.", "受邀角色获得独立的新分析上下文。"),
                    )
                )
                session["relations"].append(
                    {
                        "id": f"rel-invited-{expert_id}",
                        "from": expert_id,
                        "to": "chair",
                        "type": "support",
                        "label": _pick(locale, "Invited expert", "受邀专家"),
                        "rationale": _pick(
                            locale,
                            f"{name} was invited by the user to add {new_expert['role']} perspective.",
                            f"用户邀请 {name} 补充“{new_expert['role']}”视角。",
                        ),
                        "round": max(2, session.get("rounds_completed", 0) + 1),
                    }
                )
                session["updated_at"] = utc_now()
                session["elapsed_ms"] = _elapsed_ms(session)
                if new_expert.get("status") == "error":
                    session["degraded"] = True
                    session["degraded_reason"] = (
                        "The invited expert failed; its missing analysis was not fabricated."
                    )
                    if session.get("status") == "complete":
                        session["status"] = "partial"
                        session["partial"] = True
                self._checkpoint(session)
                return {"session": public_session_view(session)}

            if req.action in {"what_missing", "challenge_consensus"}:
                prompt = req.prompt or ""
                session = await self._run_special_action(
                    session,
                    req.action,
                    prompt,
                    req.target_expert_id,
                    locale,
                )
                return {"session": public_session_view(session)}

            if req.action in {"follow_up", "reopen"}:
                if not req.prompt:
                    raise CouncilInputError(
                        f"{req.action} requires a non-empty prompt or new information."
                    )
                if req.target_expert_id and not any(
                    expert["id"] == req.target_expert_id
                    for expert in session.get("experts", [])
                ):
                    raise CouncilInputError(
                        f"Unknown target_expert_id: {req.target_expert_id}"
                    )
                session = await self._run_special_action(
                    session,
                    req.action,
                    req.prompt,
                    req.target_expert_id,
                    locale,
                )
                return {"session": public_session_view(session)}

            raise CouncilInputError(f"Unsupported action: {req.action}")

    def compare_manual(self, req: ManualCompareRequest) -> dict[str, Any]:
        return compare_manual_responses(
            [item.model_dump() for item in req.responses],
            req.criteria,
            req.locale,
        )

    def export_markdown(self, session_id: str) -> str:
        from .export import render_markdown

        session = self.get_session(session_id)
        return render_markdown(session)

    async def _finish_demo_stages(
        self,
        session: dict[str, Any],
        content: dict[str, Any],
        locale: str,
        delay: float,
    ) -> None:
        session_id = session["id"]
        try:
            # Stage 1: task interpretation
            session["current_stage"] = "interpretation"
            session["interpretation"] = content["interpretation"]
            session["experts"] = []
            for expert in content["experts"]:
                seeded = copy.deepcopy(expert)
                seeded["status"] = "invited"
                seeded["context_received"] = []
                _ensure_expert_provenance(seeded)
                session["experts"].append(seeded)
            self._ensure_public_review_artifact(
                session,
                [
                    expert
                    for expert in session["experts"]
                    if expert.get("archetype") != "chair"
                ],
            )
            session["context_manifest"] = self._demo_context_manifests(
                session, session["experts"]
            )
            _event(
                session,
                "interpretation",
                "已区分目标、显式要求、隐藏假设与缺失信息。",
                "Interpreted goals, explicit requirements, hidden assumptions and missing information.",
            )
            session["updated_at"] = utc_now()
            self._checkpoint(session)
            await asyncio.sleep(delay)

            # Stage 2: expert assembly
            session["current_stage"] = "experts"
            _event(
                session,
                "assembly",
                (
                    f"已加入 {sum(1 for item in session['experts'] if item['kind'] == 'manual')} 份手动回答、"
                    "4 位常驻评审角色与主席。"
                    if session["mode"] == "manual"
                    else f"已组建 {len(session['experts'])} 人专家团队，包含 3 位领域专家与 5 个常驻评审角色。"
                ),
                (
                    f"Added {sum(1 for item in session['experts'] if item['kind'] == 'manual')} manual response(s), "
                    "four permanent reviewers and the Chair."
                    if session["mode"] == "manual"
                    else f"Assembled {len(session['experts'])} AI roles: three domain specialists and five permanent review roles."
                ),
            )
            session["updated_at"] = utc_now()
            self._checkpoint(session)
            await asyncio.sleep(delay * 0.7)

            # Stage 3: independent blind review
            session["current_stage"] = "independent"
            for expert in session["experts"]:
                if expert["archetype"] != "chair":
                    expert["status"] = "thinking"
            session["updated_at"] = utc_now()
            self._checkpoint(session)
            await asyncio.sleep(delay * 0.55)
            for expert in session["experts"]:
                if expert["archetype"] == "chair":
                    continue
                expert["status"] = "complete"
                if not expert.get("context_received"):
                    expert["context_received"] = [
                        _pick(locale, "Current task only; no peer answers", "仅当前任务；未读取同伴回答")
                    ]
                _event(
                    session,
                    "independent",
                    f"{expert['name']} 已完成独立评估。",
                    f"{expert['name']} completed an independent assessment.",
                    actor_id=expert["id"],
                )
            session["updated_at"] = utc_now()
            self._checkpoint(session)
            await asyncio.sleep(delay)

            # Stage 4: anonymous cross-review
            session["current_stage"] = "cross_review"
            for expert in session["experts"]:
                if expert["archetype"] in {"explorer", "critic", "auditor", "outsider"}:
                    expert["status"] = "reviewing"
            session["cross_reviews"] = content["cross_reviews"]
            annotate_cross_review_anchors(session)
            session["relations"] = _relations_from_reviews(
                session["cross_reviews"], [], locale
            )
            challenged_ids = {
                review["target_expert_id"]
                for review in session["cross_reviews"]
                if review["stance"] == "challenge"
                or any(
                    flag.get("severity") == "material"
                    and flag.get("anchor_valid") is not False
                    for flag in review.get("flags", [])
                )
            }
            for expert in session["experts"]:
                if expert["id"] in challenged_ids:
                    expert["status"] = "challenged"
                elif expert["archetype"] in {"explorer", "critic", "auditor", "outsider"}:
                    expert["status"] = "complete"
            _event(
                session,
                "cross_review",
                f"完成 {len(session['cross_reviews'])} 条匿名交叉评审；身份与模型品牌已隐藏。",
                f"Completed {len(session['cross_reviews'])} anonymous cross-reviews with identities and model brands hidden.",
            )
            session["updated_at"] = utc_now()
            self._checkpoint(session)
            await asyncio.sleep(delay)

            # Stage 5: bias and blind-spot audit
            session["current_stage"] = "bias_audit"
            auditor = next(
                (item for item in session["experts"] if item["id"] == "auditor"), None
            )
            if auditor:
                auditor["status"] = "reviewing"
            session["bias_audit"] = content["bias_audit"]
            _event(
                session,
                "bias",
                "证据审计员完成 8 类偏见的定性审查；未生成无依据的偏见百分比。",
                "The Auditor completed a qualitative review of eight biases without inventing bias percentages.",
                actor_id="auditor",
            )
            session["updated_at"] = utc_now()
            self._checkpoint(session)
            await asyncio.sleep(delay * 0.85)
            if auditor:
                auditor["status"] = "complete"

            # Stage 6: adaptive re-evaluation
            session["current_stage"] = "reevaluation"
            decisions = copy.deepcopy(content["adaptive_decisions"])
            if session["max_rounds"] == 0:
                finish_decision = next(
                    (item for item in reversed(decisions) if item["decision"] == "finish"),
                    {
                        "id": f"decision-{session_id}-0",
                        "round": 0,
                        "decision": "finish",
                        "rationale": _pick(
                            locale,
                            "The user set the supplemental round limit to zero; the Chair proceeded directly to synthesis.",
                            "用户将补充评估上限设为 0；主席直接进入综合阶段。",
                        ),
                        "requests": [],
                        "questions_for_user": [],
                        "is_demo": True,
                    },
                )
                finish_decision = copy.deepcopy(finish_decision)
                finish_decision["round"] = 0
                finish_decision["requests"] = []
                session["adaptive_decisions"] = [finish_decision]
                supplemental = []
            else:
                session["adaptive_decisions"] = [
                    decision
                    for decision in decisions
                    if int(decision.get("round", 1)) <= session["max_rounds"]
                ]
                supplemental = copy.deepcopy(content["supplemental_rounds"][:1])
            session["supplemental_rounds"] = supplemental
            session["rounds_completed"] = len(supplemental)
            terminal_reason = (
                "round_limit_zero"
                if session["max_rounds"] == 0
                else (
                    "round_cap"
                    if supplemental
                    and session["rounds_completed"] >= session["max_rounds"]
                    else "chair_finish"
                )
            )
            if not session["adaptive_decisions"] or session[
                "adaptive_decisions"
            ][-1].get("decision") != "finish":
                finish_decision = next(
                    (
                        item
                        for item in reversed(decisions)
                        if item.get("decision") == "finish"
                    ),
                    {
                        "id": f"decision-{session_id}-{session['max_rounds']}",
                        "round": max(1, session["rounds_completed"]),
                        "decision": "finish",
                        "rationale": _pick(
                            locale,
                            "The bounded Demo evaluation reached a safe stopping point and proceeded to synthesis.",
                            "有边界的 Demo 评估到达安全停止点，进入综合阶段。",
                        ),
                        "requests": [],
                        "questions_for_user": [],
                        "is_demo": True,
                    },
                )
                finish_decision = copy.deepcopy(finish_decision)
                finish_decision["round"] = max(
                    1, session["rounds_completed"]
                ) if session["max_rounds"] else 0
                finish_decision["terminal"] = True
                finish_decision["stop_reason"] = terminal_reason
                session["adaptive_decisions"].append(finish_decision)
            else:
                session["adaptive_decisions"][-1]["terminal"] = True
                session["adaptive_decisions"][-1]["stop_reason"] = terminal_reason
            before_demo_signatures = _evidence_signatures(
                {
                    "experts": session["experts"],
                    "supplemental_rounds": [],
                }
            )
            after_demo_signatures = _evidence_signatures(
                {
                    "experts": session["experts"],
                    "supplemental_rounds": supplemental,
                }
            )
            demo_evidence_gain = len(after_demo_signatures - before_demo_signatures)
            self._set_stop_record(
                session,
                terminal_reason,
                round_number=session["rounds_completed"],
                duplicate_requests=0,
                evidence_gain=demo_evidence_gain,
            )

            chair = next(
                (item for item in session["experts"] if item["id"] == "chair"), None
            )
            if chair:
                chair["status"] = "thinking"
            if supplemental:
                request_targets = []
                for decision in session["adaptive_decisions"]:
                    for request in decision.get("requests", []):
                        target = request.get("target_expert_id")
                        if target:
                            request_targets.append(target)
                for expert in session["experts"]:
                    if expert["archetype"] in {"explorer", "critic", "auditor", "outsider"}:
                        expert["status"] = "complete"
                for index, target_id in enumerate(dict.fromkeys(request_targets)):
                    target = next(
                        (item for item in session["experts"] if item["id"] == target_id),
                        None,
                    )
                    if not target:
                        continue
                    target["status"] = "challenged"
                    session["relations"].append(
                        {
                            "id": f"rel-supplement-request-{index + 1}",
                            "from": "chair",
                            "to": target_id,
                            "type": "evidence_request",
                            "label": _relation_label("evidence_request", locale),
                            "rationale": _pick(
                                locale,
                                "Chair requested one bounded supplemental analysis to close a material gap.",
                                "主席请求一次有边界的补充分析，以补上重要缺口。",
                            ),
                            "round": 1,
                        }
                    )
                _event(
                    session,
                    "decision",
                    f"主席发现重要缺口，启动 {len(supplemental)} 轮补充评估并限定最多 2 位专家。",
                    f"The Chair identified a material gap and launched {len(supplemental)} bounded supplemental round with at most two experts.",
                )
            else:
                for expert in session["experts"]:
                    if expert["archetype"] in {"explorer", "critic", "auditor", "outsider"}:
                        expert["status"] = "complete"
                _event(
                    session,
                    "decision",
                    "主席判断继续模型回合不会增加关键证据，决定结束补充评估。",
                    "The Chair judged that another model round would not add material evidence and ended re-evaluation.",
                )
            session["updated_at"] = utc_now()
            self._checkpoint(session)
            await asyncio.sleep(delay * 0.85)

            # Stage 7: final synthesis
            session["current_stage"] = "synthesis"
            if chair:
                chair["status"] = "thinking"
            session["updated_at"] = utc_now()
            self._checkpoint(session)
            await asyncio.sleep(delay * 0.55)
            report = copy.deepcopy(content["report"])
            report["generated_at"] = utc_now()
            report["is_demo"] = True
            if session["personalization_mode"] == "zero_context":
                report.pop("personalisation", None)
            elif report.get("personalisation"):
                baseline = normalize_baseline_options(
                    report["personalisation"].get("options", [])
                )
                session["objective_candidate_set"] = freeze_candidate_set(
                    baseline, session["personalization_mode"]
                )
                report["personalisation"] = self._adapt_demo_personalisation(
                    report["personalisation"],
                    session.get("personalization_snapshot") or {},
                    session["personalization_mode"],
                    locale,
                )
            sanitize_session_evidence(session)
            apply_report_epistemics(report, session)
            allowed_authors = {
                expert["id"]
                for expert in session["experts"]
                if expert.get("archetype") != "chair"
                and expert.get("status") != "error"
            }
            enforce_minority_rule(report, session, allowed_authors)
            session["report"] = report
            session["model_comparison"] = content.get("model_comparison", [])
            self._link_model_comparison_identity(session)
            if chair:
                chair["findings"] = _chair_findings_from_report(report, locale)
                chair["status"] = "complete"
                chair["context_received"] = [
                    _pick(
                        locale,
                        "Structured findings, cross-reviews, audit and supplemental records",
                        "结构化发现、交叉评审、审查与补充记录",
                    )
                ]
            for expert in session["experts"]:
                if expert["status"] in {"thinking", "reviewing", "invited"}:
                    expert["status"] = "complete"
                if expert["archetype"] != "chair":
                    relation_id = f"rel-synthesis-{expert['id']}"
                    if not any(item["id"] == relation_id for item in session["relations"]):
                        session["relations"].append(
                            {
                                "id": relation_id,
                                "from": "chair",
                                "to": expert["id"],
                                "type": "synthesis",
                                "label": _relation_label("synthesis", locale),
                                "rationale": _pick(
                                    locale,
                                    "The Chair integrated this role's finding into the final report.",
                                    "主席将该角色的发现纳入最终报告。",
                                ),
                                "round": 2 if supplemental else 1,
                            }
                        )
            session["rounds_completed"] = len(session["supplemental_rounds"])
            session["partial"] = False
            session["degraded"] = False
            session["fallback_from"] = None
            session["status"] = "complete"
            session["current_stage"] = "complete"
            session["updated_at"] = utc_now()
            session["elapsed_ms"] = _elapsed_ms(session)
            demo_reveal = {
                "revealed_at": utc_now(),
                "reason": (
                    "Final Demo report identity appendix: all identities are simulated role labels, "
                    "and model brands were hidden during blind review."
                ),
                "mapping": reveal_identity_map(session),
            }
            session["identity_reveal"] = demo_reveal
            report["identity_reveal"] = copy.deepcopy(demo_reveal)
            _event(
                session,
                "synthesis",
                "主席完成综合报告，保留分歧、少数派意见与未解决问题。",
                "The Chair completed the synthesis, preserving disagreements, minority views and unresolved questions.",
            )
            self._checkpoint(session)
        except asyncio.CancelledError:
            raise

