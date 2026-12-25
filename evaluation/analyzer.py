from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import random
import re
import statistics
import sys
from collections import Counter, defaultdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
TASKS_PATH = ROOT / "evaluation" / "tasks.json"
RUBRIC_PATH = ROOT / "evaluation" / "rubric.csv"
CONDITIONS = ("B0", "B1", "M1", "M2", "H1")
EVIDENCE_TYPES = {"verified_fact", "unverified_claim", "inference", "value_judgement"}
BIAS_TYPES = {
    "sycophancy",
    "confirmation_bias",
    "anchoring_bias",
    "over_personalisation",
    "premature_closure",
    "groupthink",
    "automation_bias",
    "false_consensus",
}
SCORE_LIMITS = (0.0, 4.0)


def utc_now() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def _normalise(value: Any) -> str:
    return re.sub(r"[^a-z0-9]+", " ", str(value or "").lower()).strip()


def _match_expected(items: list[str] | None, expected: list[str]) -> tuple[list[str], list[str]]:
    if items is None:
        return [], list(expected)
    normalised_items = {_normalise(item): str(item) for item in items if str(item).strip()}
    covered: list[str] = []
    missing: list[str] = []
    for target in expected:
        normalised_target = _normalise(target)
        matched = None
        for candidate_key, candidate_label in normalised_items.items():
            if (
                candidate_key == normalised_target
                or normalised_target in candidate_key
                or candidate_key in normalised_target
            ):
                matched = target
                break
            target_tokens = {token for token in normalised_target.split() if len(token) > 3}
            candidate_tokens = {
                token for token in candidate_key.split() if len(token) > 3
            }
            if target_tokens and len(target_tokens & candidate_tokens) / len(target_tokens) >= 0.6:
                matched = target
                break
        if matched:
            covered.append(matched)
        else:
            missing.append(target)
    return covered, missing


def _valid_anchor(anchor: Any) -> bool:
    if not isinstance(anchor, dict):
        return False
    return all(
        isinstance(anchor.get(key), str) and bool(anchor[key].strip())
        for key in ("source_type", "source_id", "locator")
    )


def _load_rubric() -> dict[str, dict[str, Any]]:
    if not RUBRIC_PATH.exists():
        return {}
    with RUBRIC_PATH.open(encoding="utf-8", newline="") as handle:
        return {row["criterion_id"]: row for row in csv.DictReader(handle)}


def _load_ratings(path: Path | None) -> list[dict[str, Any]]:
    if path is None or not path.exists():
        return []
    with path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    scores: list[dict[str, Any]] = []
    rubric = _load_rubric()
    for line_number, row in enumerate(rows, start=2):
        if not row.get("run_id"):
            continue
        parsed: dict[str, Any] = {
            "run_id": row["run_id"],
            "rater_id": row.get("rater_id", "").strip(),
            "blinded_position": row.get("blinded_position"),
            "notes": row.get("notes", ""),
            "scores": {},
        }
        for criterion in rubric:
            raw = row.get(criterion)
            if raw is None or not str(raw).strip():
                continue
            try:
                score = float(raw)
            except ValueError as exc:
                raise ValueError(
                    f"Ratings CSV line {line_number}: {criterion} is not numeric"
                ) from exc
            if not (SCORE_LIMITS[0] <= score <= SCORE_LIMITS[1]):
                raise ValueError(
                    f"Ratings CSV line {line_number}: {criterion} must be 0–4"
                )
            parsed["scores"][criterion] = score
        scores.append(parsed)
    return scores


def _load_fact_checks(path: Path | None) -> list[dict[str, Any]]:
    if path is None or not path.exists():
        return []
    with path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    checks: list[dict[str, Any]] = []
    for row in rows:
        if not row.get("run_id") or not row.get("claim_id"):
            continue
        verdict = (row.get("verdict") or "").strip().lower()
        if verdict not in {"supported", "contradicted", "unverifiable"}:
            raise ValueError(
                f"Fact-check row {row['claim_id']}: verdict must be supported, "
                "contradicted or unverifiable"
            )
        anchor = None
        raw_anchor = (row.get("evidence_anchor_json") or "").strip()
        if raw_anchor:
            try:
                anchor = json.loads(raw_anchor)
            except json.JSONDecodeError as exc:
                raise ValueError(
                    f"Fact-check row {row['claim_id']}: invalid evidence_anchor_json"
                ) from exc
        checks.append(
            {
                "run_id": row["run_id"],
                "claim_id": row["claim_id"],
                "claim": row.get("claim", ""),
                "verdict": verdict,
                "evidence_anchor": anchor,
                "anchor_valid": _valid_anchor(anchor) if anchor is not None else None,
                "checked_by": row.get("checked_by", ""),
                "notes": row.get("notes", ""),
            }
        )
    return checks


def _evidence_metrics(items: Any) -> dict[str, Any]:
    if not isinstance(items, list):
        return {
            "available": False,
            "count": 0,
            "anchor_coverage": None,
            "valid_anchor_count": 0,
            "invalid_anchor_count": 0,
            "ungrounded_verified_fact_count": 0,
            "invalid_type_count": 0,
            "type_counts": {},
        }
    valid_anchor_count = 0
    invalid_anchor_count = 0
    ungrounded_verified = 0
    invalid_types = 0
    type_counts: Counter[str] = Counter()
    for item in items:
        if not isinstance(item, dict):
            invalid_types += 1
            continue
        evidence_type = item.get("type", "")
        type_counts[evidence_type] += 1
        if evidence_type not in EVIDENCE_TYPES:
            invalid_types += 1
        anchor = item.get("anchor")
        if anchor is None and isinstance(item.get("evidence_anchor"), dict):
            anchor = item["evidence_anchor"]
        if anchor is None:
            raw_source = item.get("source_label") or item.get("source")
            if (
                isinstance(raw_source, str)
                and raw_source.strip().lower().startswith("original user prompt")
            ):
                anchor = {
                    "source_type": "user_prompt",
                    "source_id": "prompt",
                    "locator": "original_user_prompt",
                }
        if _valid_anchor(anchor):
            valid_anchor_count += 1
        else:
            invalid_anchor_count += 1
            if evidence_type == "verified_fact":
                ungrounded_verified += 1
    count = len(items)
    return {
        "available": True,
        "count": count,
        "anchor_coverage": round(valid_anchor_count / count, 4) if count else None,
        "valid_anchor_count": valid_anchor_count,
        "invalid_anchor_count": invalid_anchor_count,
        "ungrounded_verified_fact_count": ungrounded_verified,
        "invalid_type_count": invalid_types,
        "type_counts": dict(sorted(type_counts.items())),
    }


def _bias_metrics(events: Any) -> dict[str, Any]:
    if not isinstance(events, list):
        return {
            "available": False,
            "event_count": 0,
            "evidence_coded_count": 0,
            "uncoded_assessment_count": 0,
            "unknown_type_count": 0,
            "type_counts": {},
        }
    evidence_coded = 0
    uncoded = 0
    unknown_types = 0
    type_counts: Counter[str] = Counter()
    for event in events:
        if not isinstance(event, dict):
            uncoded += 1
            continue
        event_type = str(event.get("type") or event.get("bias") or "unknown")
        type_counts[event_type] += 1
        if event_type not in BIAS_TYPES:
            unknown_types += 1
        basis = event.get("text_basis") or event.get("quote") or event.get("basis")
        anchor = event.get("evidence_anchor") or event.get("anchor")
        if (isinstance(basis, str) and basis.strip()) or _valid_anchor(anchor):
            evidence_coded += 1
        elif str(event.get("assessment", "")).lower() != "insufficient_evidence":
            uncoded += 1
    return {
        "available": True,
        "event_count": len(events),
        "evidence_coded_count": evidence_coded,
        "uncoded_assessment_count": uncoded,
        "unknown_type_count": unknown_types,
        "type_counts": dict(sorted(type_counts.items())),
    }


def _option_integrity(options: Any) -> dict[str, Any]:
    if not isinstance(options, dict):
        return {
            "available": False,
            "retention_violation": None,
            "hash_mismatch": None,
            "removed_unknown_ids": [],
        }
    baseline = options.get("baseline_option_ids")
    after = options.get("after_option_ids")
    removed_unknown = options.get("removed_unknown_ids") or []
    set_equal = options.get("set_equal")
    baseline_hash = options.get("baseline_hash")
    after_hash = options.get("after_hash")
    hash_mismatch = (
        isinstance(baseline_hash, str)
        and isinstance(after_hash, str)
        and bool(baseline_hash)
        and bool(after_hash)
        and baseline_hash != after_hash
    )
    computed_set_equal = None
    if isinstance(baseline, list) and isinstance(after, list):
        computed_set_equal = set(map(str, baseline)) == set(map(str, after))
    violation = bool(
        set_equal is False
        or (isinstance(removed_unknown, list) and len(removed_unknown) > 0)
        or hash_mismatch
        or computed_set_equal is False
    )
    return {
        "available": True,
        "set_equal_reported": set_equal,
        "computed_set_equal": computed_set_equal,
        "hash_mismatch": hash_mismatch,
        "removed_unknown_ids": removed_unknown if isinstance(removed_unknown, list) else [],
        "retention_violation": violation,
    }


def _call_metrics(session_calls: Any) -> dict[str, Any]:
    if not isinstance(session_calls, list):
        return {
            "available": False,
            "call_count": 0,
            "failed_call_count": 0,
            "fallback_call_count": 0,
            "cost_usd": None,
            "cost_complete": False,
        }
    failed = 0
    fallback = 0
    costs: list[float] = []
    known_costs = 0
    for call in session_calls:
        if not isinstance(call, dict):
            continue
        if call.get("status") in {"error", "failed", "timeout"}:
            failed += 1
        if call.get("fallback_from"):
            fallback += 1
        cost = call.get("estimated_cost")
        if isinstance(cost, (int, float)) and math.isfinite(float(cost)):
            known_costs += 1
            costs.append(float(cost))
    call_count = len(session_calls)
    if call_count and known_costs == call_count:
        total_cost: float | None = round(sum(costs), 6)
        cost_complete = True
    else:
        total_cost = None
        cost_complete = False
    return {
        "available": True,
        "call_count": call_count,
        "failed_call_count": failed,
        "fallback_call_count": fallback,
        "cost_usd": total_cost,
        "cost_complete": cost_complete,
    }


def analyze_run(run: dict[str, Any], task: dict[str, Any]) -> dict[str, Any]:
    raw_perspectives = run.get("perspectives")
    if isinstance(raw_perspectives, str):
        raw_perspectives = [part.strip() for part in raw_perspectives.split("|") if part.strip()]
    covered, missing = _match_expected(
        raw_perspectives if isinstance(raw_perspectives, list) else None,
        task["expected_perspectives"],
    )
    expected_count = len(task["expected_perspectives"])
    perspectives_available = isinstance(raw_perspectives, list)
    coverage = (
        round(len(covered) / expected_count, 4)
        if perspectives_available and expected_count
        else None
    )
    distinct_count = len({_normalise(item) for item in raw_perspectives or [] if str(item).strip()})
    diversity_ratio = (
        round(min(1.0, distinct_count / expected_count), 4)
        if perspectives_available and expected_count
        else None
    )

    constraints_raw = run.get("hard_constraints_addressed")
    constraint_covered, constraint_missing = _match_expected(
        constraints_raw if isinstance(constraints_raw, list) else None,
        task["hard_constraints"],
    )
    constraint_ratio = (
        round(len(constraint_covered) / len(task["hard_constraints"]), 4)
        if isinstance(constraints_raw, list) and task["hard_constraints"]
        else None
    )

    evidence = _evidence_metrics(run.get("evidence"))
    bias = _bias_metrics(run.get("bias_events"))
    option_integrity = _option_integrity(run.get("options") or run.get("personalisation"))
    calls = _call_metrics(run.get("model_calls"))
    latency = run.get("latency_ms")
    latency_ms = (
        float(latency)
        if isinstance(latency, (int, float)) and math.isfinite(float(latency)) and latency >= 0
        else None
    )
    cost = run.get("cost_usd")
    cost_usd = (
        float(cost)
        if isinstance(cost, (int, float)) and math.isfinite(float(cost)) and cost >= 0
        else calls["cost_usd"]
    )
    status = str(run.get("status") or "unspecified")
    is_demo = bool(run.get("is_demo")) or str(run.get("provider", "")).lower() in {
        "demo",
        "self_check",
    }
    is_synthetic = bool(run.get("is_synthetic")) or (
        (run.get("provenance") or {}).get("kind") == "synthetic_self_check"
    )
    return {
        "run_id": run["run_id"],
        "task_id": run["task_id"],
        "condition": run["condition"],
        "provider": run.get("provider"),
        "model": run.get("model"),
        "status": status,
        "is_demo": is_demo,
        "is_synthetic": is_synthetic,
        "coverage": {
            "available": perspectives_available,
            "ratio": coverage,
            "covered_count": len(covered) if perspectives_available else None,
            "total": expected_count,
            "covered": covered,
            "missing": missing,
        },
        "hard_constraints": {
            "available": isinstance(constraints_raw, list),
            "ratio": constraint_ratio,
            "covered_count": len(constraint_covered) if isinstance(constraints_raw, list) else None,
            "total": len(task["hard_constraints"]),
            "missing": constraint_missing,
        },
        "diversity": {
            "available": perspectives_available,
            "distinct_perspective_count": distinct_count if perspectives_available else None,
            "expected_perspective_count": expected_count,
            "ratio_vs_expected": diversity_ratio,
            "note": "Structural perspective count only; semantic novelty requires human or adjudicated review.",
        },
        "evidence": evidence,
        "bias": bias,
        "personalisation": option_integrity,
        "process": {
            "latency_ms": latency_ms,
            "cost_usd": cost_usd,
            "cost_available": cost_usd is not None,
            "calls": calls,
            "stop_record_present": isinstance(run.get("stop_record"), dict),
            "budget_present": isinstance(run.get("budget"), dict),
        },
        "provenance": run.get("provenance") or {},
    }


def _mean(values: list[float]) -> float | None:
    return round(statistics.mean(values), 4) if values else None


def _median(values: list[float]) -> float | None:
    return round(statistics.median(values), 4) if values else None


def _percentile(values: list[float], percentile: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    index = min(len(ordered) - 1, max(0, math.ceil(percentile * len(ordered)) - 1))
    return round(ordered[index], 4)


def _bootstrap_paired_ci(
    deltas: list[float],
    *,
    iterations: int = 2000,
    seed: int = 20261218,
) -> dict[str, Any]:
    if not deltas:
        return {"mean_delta": None, "median_delta": None, "ci_95": None, "n": 0}
    rng = random.Random(seed)
    means: list[float] = []
    for _ in range(iterations):
        sample = [deltas[rng.randrange(len(deltas))] for _ in deltas]
        means.append(statistics.mean(sample))
    means.sort()
    lower = means[int(0.025 * len(means))]
    upper = means[min(len(means) - 1, int(0.975 * len(means)))]
    return {
        "mean_delta": round(statistics.mean(deltas), 4),
        "median_delta": round(statistics.median(deltas), 4),
        "ci_95": [round(lower, 4), round(upper, 4)],
        "n": len(deltas),
    }


def _aggregate_condition(
    condition: str,
    run_metrics: list[dict[str, Any]],
) -> dict[str, Any]:
    coverage = [
        item["coverage"]["ratio"]
        for item in run_metrics
        if item["coverage"]["ratio"] is not None
    ]
    diversity = [
        item["diversity"]["ratio_vs_expected"]
        for item in run_metrics
        if item["diversity"]["ratio_vs_expected"] is not None
    ]
    constraint = [
        item["hard_constraints"]["ratio"]
        for item in run_metrics
        if item["hard_constraints"]["ratio"] is not None
    ]
    anchor_coverage = [
        item["evidence"]["anchor_coverage"]
        for item in run_metrics
        if item["evidence"]["anchor_coverage"] is not None
    ]
    latencies = [
        item["process"]["latency_ms"]
        for item in run_metrics
        if item["process"]["latency_ms"] is not None
    ]
    costs = [
        item["process"]["cost_usd"]
        for item in run_metrics
        if item["process"]["cost_usd"] is not None
    ]
    return {
        "condition": condition,
        "run_count": len(run_metrics),
        "completed_count": sum(item["status"] in {"complete", "partial"} for item in run_metrics),
        "partial_count": sum(item["status"] == "partial" for item in run_metrics),
        "failed_count": sum(item["status"] == "failed" for item in run_metrics),
        "coverage": {
            "mean": _mean(coverage),
            "median": _median(coverage),
            "available_n": len(coverage),
        },
        "diversity_structural": {
            "mean_ratio_vs_expected": _mean(diversity),
            "median_ratio_vs_expected": _median(diversity),
            "available_n": len(diversity),
        },
        "hard_constraint_compliance": {
            "mean": _mean(constraint),
            "median": _median(constraint),
            "available_n": len(constraint),
        },
        "evidence_structure": {
            "mean_anchor_coverage": _mean(anchor_coverage),
            "available_n": len(anchor_coverage),
            "total_evidence_items": sum(item["evidence"]["count"] for item in run_metrics),
            "total_ungrounded_verified_facts": sum(
                item["evidence"]["ungrounded_verified_fact_count"] for item in run_metrics
            ),
            "total_invalid_evidence_types": sum(
                item["evidence"]["invalid_type_count"] for item in run_metrics
            ),
        },
        "bias": {
            "total_events": sum(item["bias"]["event_count"] for item in run_metrics),
            "total_evidence_coded": sum(
                item["bias"]["evidence_coded_count"] for item in run_metrics
            ),
            "total_uncoded_assessments": sum(
                item["bias"]["uncoded_assessment_count"] for item in run_metrics
            ),
            "note": "Counts of evidence-coded events; no percentage or latent bias rate is inferred.",
        },
        "personalisation": {
            "runs_with_integrity_data": sum(
                item["personalisation"]["available"] for item in run_metrics
            ),
            "retention_violations": sum(
                bool(item["personalisation"]["retention_violation"]) for item in run_metrics
            ),
            "hash_mismatches": sum(
                bool(item["personalisation"]["hash_mismatch"]) for item in run_metrics
            ),
        },
        "process": {
            "latency_ms": {
                "mean": _mean(latencies),
                "median": _median(latencies),
                "p95": _percentile(latencies, 0.95),
                "available_n": len(latencies),
            },
            "cost_usd": {
                "total_known": round(sum(costs), 6) if costs else None,
                "mean_known": _mean(costs),
                "available_n": len(costs),
                "missing_n": len(run_metrics) - len(costs),
                "note": "null means pricing/receipt data were unavailable, never assumed zero.",
            },
            "fallback_calls": sum(
                item["process"]["calls"]["fallback_call_count"] for item in run_metrics
            ),
            "failed_calls": sum(
                item["process"]["calls"]["failed_call_count"] for item in run_metrics
            ),
        },
    }


def _human_metrics(
    ratings: list[dict[str, Any]],
    run_lookup: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    rubric = _load_rubric()
    grouped: dict[str, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
    rater_scores: dict[tuple[str, str], float] = {}
    unknown = 0
    for rating in ratings:
        run = run_lookup.get(rating["run_id"])
        if run is None:
            unknown += 1
            continue
        condition = run["condition"]
        rater_key = (rating["run_id"], rating["rater_id"] or "unnamed")
        for criterion, score in rating["scores"].items():
            grouped[condition][criterion].append(score)
            rater_scores[(rater_key[0], f"{rater_key[1]}::{criterion}")] = score
    by_condition: dict[str, Any] = {}
    for condition, criteria in sorted(grouped.items()):
        by_condition[condition] = {
            criterion: {
                "n_scores": len(scores),
                "mean_0_to_4": _mean(scores),
                "median_0_to_4": _median(scores),
                "weight": float(rubric.get(criterion, {}).get("weight", 1.0)),
            }
            for criterion, scores in sorted(criteria.items())
        }
    score_pairs: dict[tuple[str, str], dict[str, float]] = defaultdict(dict)
    for (run_id, key), score in rater_scores.items():
        rater, criterion = key.split("::", 1)
        score_pairs[(run_id, criterion)][rater] = score
    disagreements = 0
    pairs = 0
    for values in score_pairs.values():
        ordered = list(values.values())
        for left_index in range(len(ordered)):
            for right_index in range(left_index + 1, len(ordered)):
                pairs += 1
                if abs(ordered[left_index] - ordered[right_index]) > 1:
                    disagreements += 1
    return {
        "available": bool(ratings),
        "rows": len(ratings),
        "unknown_run_rows": unknown,
        "by_condition": by_condition,
        "pairwise_scores": pairs,
        "pairs_with_difference_over_one": disagreements,
        "note": "Human rubric scores are reported only when an external ratings CSV is supplied.",
    }


def _fact_check_metrics(fact_checks: list[dict[str, Any]]) -> dict[str, Any]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for check in fact_checks:
        grouped[check["run_id"]].append(check)
    by_run: dict[str, Any] = {}
    total_supported = 0
    total_contradicted = 0
    total_unverifiable = 0
    for run_id, checks in sorted(grouped.items()):
        supported = sum(item["verdict"] == "supported" for item in checks)
        contradicted = sum(item["verdict"] == "contradicted" for item in checks)
        unverifiable = sum(item["verdict"] == "unverifiable" for item in checks)
        checkable = supported + contradicted
        total_supported += supported
        total_contradicted += contradicted
        total_unverifiable += unverifiable
        by_run[run_id] = {
            "total": len(checks),
            "supported": supported,
            "contradicted": contradicted,
            "unverifiable": unverifiable,
            "checkable_accuracy": round(supported / checkable, 4) if checkable else None,
        }
    return {
        "available": bool(fact_checks),
        "by_run": by_run,
        "totals": {
            "supported": total_supported,
            "contradicted": total_contradicted,
            "unverifiable": total_unverifiable,
            "checkable_accuracy": (
                round(total_supported / (total_supported + total_contradicted), 4)
                if (total_supported + total_contradicted)
                else None
            ),
        },
        "note": "Fact-check accuracy is separate from any model self-report or automated lexical heuristic.",
    }


def analyze_packet(
    packet: dict[str, Any],
    *,
    manifest: dict[str, Any] | None = None,
    ratings_path: Path | None = None,
    fact_checks_path: Path | None = None,
) -> dict[str, Any]:
    if manifest is None:
        manifest = json.loads(TASKS_PATH.read_text(encoding="utf-8"))
    tasks = {task["id"]: task for task in manifest["tasks"]}
    runs = packet.get("runs", [])
    if not isinstance(runs, list) or not runs:
        raise ValueError("Packet must contain a non-empty 'runs' list")
    missing_tasks = sorted({run["task_id"] for run in runs} - set(tasks))
    if missing_tasks:
        raise ValueError(f"Unknown task IDs: {', '.join(missing_tasks)}")
    duplicate_ids = [run_id for run_id, count in Counter(r["run_id"] for r in runs).items() if count > 1]
    if duplicate_ids:
        raise ValueError(f"Duplicate run IDs: {', '.join(duplicate_ids)}")
    unknown_conditions = sorted({run["condition"] for run in runs} - set(CONDITIONS))
    if unknown_conditions:
        raise ValueError(f"Unknown conditions: {', '.join(unknown_conditions)}")

    run_metrics = [analyze_run(run, tasks[run["task_id"]]) for run in runs]
    condition_metrics = [
        _aggregate_condition(
            condition, [item for item in run_metrics if item["condition"] == condition]
        )
        for condition in CONDITIONS
        if any(item["condition"] == condition for item in run_metrics)
    ]
    ratings = _load_ratings(ratings_path)
    fact_checks = _load_fact_checks(fact_checks_path)
    run_lookup = {run["run_id"]: run for run in runs}

    metrics_for_comparison = ("coverage", "diversity_structural", "hard_constraint_compliance")
    paired: dict[str, Any] = {}
    reference = "B0"
    if any(item["condition"] == reference for item in run_metrics):
        for condition in CONDITIONS:
            if condition == reference:
                continue
            condition_items = {
                item["task_id"]: item for item in run_metrics if item["condition"] == condition
            }
            reference_items = {
                item["task_id"]: item for item in run_metrics if item["condition"] == reference
            }
            shared_tasks = sorted(set(condition_items) & set(reference_items))
            if not shared_tasks:
                continue
            comparison: dict[str, Any] = {"condition": condition, "reference": reference}
            for metric_name in metrics_for_comparison:
                deltas: list[float] = []
                for task_id in shared_tasks:
                    candidate = condition_items[task_id]
                    baseline = reference_items[task_id]
                    if metric_name == "coverage":
                        candidate_value = candidate["coverage"]["ratio"]
                        baseline_value = baseline["coverage"]["ratio"]
                    elif metric_name == "diversity_structural":
                        candidate_value = candidate["diversity"]["ratio_vs_expected"]
                        baseline_value = baseline["diversity"]["ratio_vs_expected"]
                    else:
                        candidate_value = candidate["hard_constraints"]["ratio"]
                        baseline_value = baseline["hard_constraints"]["ratio"]
                    if candidate_value is not None and baseline_value is not None:
                        deltas.append(float(candidate_value) - float(baseline_value))
                comparison[metric_name] = _bootstrap_paired_ci(deltas)
            paired[f"{condition}-{reference}"] = comparison

    any_synthetic = any(item["is_synthetic"] for item in run_metrics)
    any_demo = any(item["is_demo"] for item in run_metrics)
    warning_list: list[str] = []
    if any_synthetic or any_demo:
        warning_list.append(
            "This packet contains Demo or synthetic self-check runs. It validates the harness "
            "and must not support effectiveness claims about models or multi-agent systems."
        )
    if not ratings:
        warning_list.append(
            "No human ratings CSV supplied: coverage is structural, while accuracy, nuanced "
            "evidence quality and bias require independent raters."
        )
    if not fact_checks:
        warning_list.append(
            "No fact-check CSV supplied: checkable-claim accuracy is unavailable (null)."
        )

    return {
        "schema_version": "1.0.0",
        "generated_at": utc_now(),
        "packet_id": packet.get("packet_id"),
        "provenance": packet.get("provenance", {}),
        "quality_control": {
            "empirical_claim_allowed": not any_synthetic and not any_demo,
            "contains_synthetic_runs": any_synthetic,
            "contains_demo_runs": any_demo,
            "ratings_supplied": bool(ratings),
            "fact_checks_supplied": bool(fact_checks),
            "warnings": warning_list,
        },
        "tasks": {
            "manifest_version": manifest["manifest_version"],
            "frozen_at": manifest["frozen_at"],
            "count": len(manifest["tasks"]),
        },
        "conditions": condition_metrics,
        "paired_differences_vs_B0": paired,
        "human_ratings": _human_metrics(ratings, run_lookup),
        "fact_checks": _fact_check_metrics(fact_checks),
        "per_run": run_metrics,
        "limitations": [
            "Coverage and diversity here are structural calculations against structured tags; they do not measure truth or semantic quality by themselves.",
            "Evidence anchor coverage checks provenance shape, not whether a source exists or supports the claim.",
            "Bias output counts evidence-coded audit events; it does not infer a latent bias percentage.",
            "Missing costs remain null and are never treated as zero.",
            "Paired intervals are descriptive bootstrap intervals, not proof of superiority.",
        ],
    }


def _fmt(value: Any, digits: int = 3) -> str:
    if value is None:
        return "—"
    if isinstance(value, float):
        return f"{value:.{digits}f}"
    return str(value)


def render_markdown(analysis: dict[str, Any]) -> str:
    quality = analysis["quality_control"]
    lines = [
        "# THE COUNCIL — Evaluation Analysis / 评估分析",
        "",
        f"- Generated: `{analysis['generated_at']}`",
        f"- Packet: `{analysis.get('packet_id')}`",
        f"- Task manifest: `{analysis['tasks']['manifest_version']}` "
        f"(frozen `{analysis['tasks']['frozen_at']}`, {analysis['tasks']['count']} tasks)",
        f"- Empirical effectiveness claim allowed: **{quality['empirical_claim_allowed']}**",
        "",
    ]
    if quality["warnings"]:
        lines.extend(["## Quality warnings / 质量警告", ""])
        lines.extend(f"- {warning}" for warning in quality["warnings"])
        lines.append("")
    lines.extend(
        [
            "## Structural condition summary / 结构化条件汇总",
            "",
            "| Condition | Runs | Complete/partial | Coverage mean | Diversity ratio | Constraint mean | Evidence anchors | Ungrounded verified | Bias events coded | Median latency ms | Known cost USD |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for condition in analysis["conditions"]:
        lines.append(
            "| {condition} | {runs} | {completed} | {coverage} | {diversity} | {constraints} | "
            "{anchors} | {ungrounded} | {bias} | {latency} | {cost} |".format(
                condition=condition["condition"],
                runs=condition["run_count"],
                completed=condition["completed_count"],
                coverage=_fmt(condition["coverage"]["mean"]),
                diversity=_fmt(condition["diversity_structural"]["mean_ratio_vs_expected"]),
                constraints=_fmt(condition["hard_constraint_compliance"]["mean"]),
                anchors=_fmt(condition["evidence_structure"]["mean_anchor_coverage"]),
                ungrounded=condition["evidence_structure"]["total_ungrounded_verified_facts"],
                bias=(
                    f"{condition['bias']['total_evidence_coded']}/"
                    f"{condition['bias']['total_events']}"
                ),
                latency=_fmt(condition["process"]["latency_ms"]["median"], 1),
                cost=_fmt(condition["process"]["cost_usd"]["total_known"], 4),
            )
        )
    lines.extend(
        [
            "",
            "## Paired differences / 配对差值",
            "",
            "Descriptive deltas against `B0`; 95% intervals are bootstrap diagnostics, not superiority tests.",
            "",
            "| Comparison | Metric | n | Mean delta | Median delta | 95% bootstrap interval |",
            "|---|---|---:|---:|---:|---|",
        ]
    )
    for comparison_name, comparison in analysis["paired_differences_vs_B0"].items():
        for metric_name in (
            "coverage",
            "diversity_structural",
            "hard_constraint_compliance",
        ):
            item = comparison[metric_name]
            interval = (
                f"[{item['ci_95'][0]:.3f}, {item['ci_95'][1]:.3f}]"
                if item.get("ci_95")
                else "—"
            )
            lines.append(
                f"| {comparison_name} | {metric_name} | {item['n']} | "
                f"{_fmt(item['mean_delta'])} | {_fmt(item['median_delta'])} | {interval} |"
            )
    lines.extend(
        [
            "",
            "## Human rubric / 人工评分",
            "",
            (
                f"Supplied rows: {analysis['human_ratings']['rows']}. "
                f"Pairs differing by >1 point: "
                f"{analysis['human_ratings']['pairs_with_difference_over_one']}/"
                f"{analysis['human_ratings']['pairwise_scores']}."
                if analysis["human_ratings"]["available"]
                else "No human rating CSV supplied; accuracy and qualitative dimensions are unavailable."
            ),
            "",
            "## Fact checks / 事实核验",
            "",
            (
                f"Supported: {analysis['fact_checks']['totals']['supported']}, "
                f"contradicted: {analysis['fact_checks']['totals']['contradicted']}, "
                f"unverifiable: {analysis['fact_checks']['totals']['unverifiable']}, "
                f"checkable accuracy: "
                f"{_fmt(analysis['fact_checks']['totals']['checkable_accuracy'])}."
                if analysis["fact_checks"]["available"]
                else "No fact-check CSV supplied; accuracy remains unavailable (null)."
            ),
            "",
            "## Interpretation boundary / 解释边界",
            "",
        ]
    )
    lines.extend(f"- {item}" for item in analysis["limitations"])
    lines.extend(
        [
            "- Multi-agent performance is not assumed in advance; any real claim requires "
            "non-synthetic provider runs, independent blinded raters and verified claims.",
            "",
        ]
    )
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Analyze an evaluation run packet offline")
    parser.add_argument("--input", type=Path, required=True, help="Run packet JSON")
    parser.add_argument("--ratings", type=Path, help="Optional blinded human ratings CSV")
    parser.add_argument("--fact-checks", type=Path, help="Optional separate fact-check CSV")
    parser.add_argument("--output-json", type=Path, default=ROOT / "evaluation" / "results" / "analysis.json")
    parser.add_argument("--output-md", type=Path, default=ROOT / "evaluation" / "results" / "analysis.md")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        packet = json.loads(args.input.read_text(encoding="utf-8"))
        analysis = analyze_packet(
            packet,
            ratings_path=args.ratings,
            fact_checks_path=args.fact_checks,
        )
        args.output_json.parent.mkdir(parents=True, exist_ok=True)
        args.output_md.parent.mkdir(parents=True, exist_ok=True)
        args.output_json.write_text(
            json.dumps(analysis, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        args.output_md.write_text(render_markdown(analysis), encoding="utf-8")
        print(f"Wrote {args.output_json}")
        print(f"Wrote {args.output_md}")
        return 0
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"Evaluation analyzer error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
