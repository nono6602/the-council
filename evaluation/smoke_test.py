from __future__ import annotations

import csv
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from .analyzer import analyze_packet
from .runner import create_self_check_runs, load_tasks, packet_envelope, validate_paid_receipt

ROOT = Path(__file__).resolve().parents[1]


def check(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def main() -> int:
    manifest = load_tasks()
    tasks = manifest["tasks"]
    check(len(tasks) == 12, "Expected 12 frozen tasks")
    check(sum(bool(task.get("showcase")) for task in tasks) == 3, "Expected 3 showcase tasks")
    check(
        all(
            task.get("hard_constraints")
            and task.get("evidence_conditions")
            and len(task.get("expected_perspectives", [])) >= 3
            for task in tasks
        ),
        "Every task must include constraints, evidence conditions and at least 3 perspectives",
    )

    runs = create_self_check_runs(manifest)
    check(len(runs) == 60, "Expected 12 tasks x 5 conditions")
    check({run["condition"] for run in runs} == {"B0", "B1", "M1", "M2", "H1"}, "Conditions mismatch")
    check(all(run["is_synthetic"] and run["is_demo"] for run in runs), "Fixtures must be marked synthetic")
    packet = packet_envelope(
        mode="self-check",
        runs=runs,
        manifest=manifest,
        extra_provenance={"empirical_claim_allowed": False},
    )
    analysis = analyze_packet(packet, manifest=manifest)
    check(analysis["quality_control"]["empirical_claim_allowed"] is False, "Synthetic data must not be empirical")
    check(len(analysis["conditions"]) == 5, "Expected 5 condition summaries")
    check(analysis["fact_checks"]["available"] is False, "No fact checks expected")
    check(
        analysis["conditions"][0]["process"]["cost_usd"]["total_known"] is None,
        "Missing cost must remain null",
    )
    check(
        all(
            condition["personalisation"]["retention_violations"] == 0
            for condition in analysis["conditions"]
        ),
        "Baseline fixtures preserve option sets",
    )

    edge_case = json.loads(json.dumps(runs[3]))
    edge_case["run_id"] = "edge-grounding"
    edge_case["evidence"] = [
        {
            "claim": "A model says a fact without provenance.",
            "type": "verified_fact",
            "anchor": None,
        }
    ]
    edge_case["options"]["set_equal"] = False
    edge_case["options"]["removed_unknown_ids"] = ["option-z"]
    edge_packet = packet_envelope(mode="self-check", runs=[edge_case], manifest=manifest)
    edge_analysis = analyze_packet(edge_packet, manifest=manifest)
    run_result = edge_analysis["per_run"][0]
    check(
        run_result["evidence"]["ungrounded_verified_fact_count"] == 1,
        "Unanchored verified_fact must be counted",
    )
    check(
        run_result["personalisation"]["retention_violation"] is True,
        "Removed option must be flagged as a retention violation",
    )

    with tempfile.TemporaryDirectory() as temporary:
        temporary_path = Path(temporary)
        ratings_path = temporary_path / "ratings.csv"
        fact_path = temporary_path / "facts.csv"
        with ratings_path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(
                handle,
                fieldnames=[
                    "run_id",
                    "task_id",
                    "condition",
                    "rater_id",
                    "blinded_position",
                    "coverage",
                    "accuracy",
                    "diversity",
                    "evidence_quality",
                    "bias",
                    "disagreement_usefulness",
                    "hard_constraint_compliance",
                    "notes",
                ],
            )
            writer.writeheader()
            for rater_index, rater in enumerate(("R1", "R2"), start=2):
                writer.writerow(
                    {
                        "run_id": "E01-career-M2-synthetic-01",
                        "task_id": "E01-career",
                        "condition": "M2",
                        "rater_id": rater,
                        "blinded_position": rater_index,
                        "coverage": 4 if rater == "R1" else 2,
                        "accuracy": 3,
                        "diversity": 4,
                        "evidence_quality": 3,
                        "bias": 3,
                        "disagreement_usefulness": 4,
                        "hard_constraint_compliance": 4,
                        "notes": "synthetic self-test rating",
                    }
                )
        with fact_path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(
                handle,
                fieldnames=[
                    "run_id",
                    "claim_id",
                    "claim",
                    "verdict",
                    "evidence_anchor_json",
                    "checked_by",
                    "checked_at",
                    "notes",
                ],
            )
            writer.writeheader()
            writer.writerow(
                {
                    "run_id": "E01-career-M2-synthetic-01",
                    "claim_id": "C1",
                    "claim": "Synthetic check",
                    "verdict": "supported",
                    "evidence_anchor_json": json.dumps(
                        {
                            "source_type": "user_prompt",
                            "source_id": "E01-career",
                            "locator": "question_en",
                        }
                    ),
                    "checked_by": "R1",
                    "checked_at": "2026-12-18T00:00:00Z",
                    "notes": "synthetic self-test",
                }
            )
        enriched = analyze_packet(
            packet,
            manifest=manifest,
            ratings_path=ratings_path,
            fact_checks_path=fact_path,
        )
        check(enriched["human_ratings"]["available"], "Ratings CSV should load")
        check(
            enriched["human_ratings"]["pairs_with_difference_over_one"] == 1,
            "Rater disagreement >1 should be counted",
        )
        check(enriched["fact_checks"]["totals"]["checkable_accuracy"] == 1.0, "Fact check should load")

        receipt_path = temporary_path / "receipt.json"
        receipt_path.write_text(
            json.dumps(
                {
                    "receipt_id": "test-only",
                    "provider": "openai",
                    "authorization": "explicit_user_approval",
                    "approved_by": "smoke-test",
                    "max_cost_usd": 0.01,
                    "expires_at": "2099-01-01T00:00:00Z",
                }
            ),
            encoding="utf-8",
        )
        check(
            validate_paid_receipt(receipt_path, "openai")["receipt_id"] == "test-only",
            "Valid receipt should be accepted",
        )
        try:
            validate_paid_receipt(receipt_path, "deepseek")
            raise AssertionError("Mismatched provider receipt must fail")
        except Exception as error:  # noqa: BLE001
            check("does not match" in str(error), "Expected provider mismatch error")

    with tempfile.TemporaryDirectory() as temporary:
        output = Path(temporary)
        self_check = subprocess.run(
            [
                sys.executable,
                "-m",
                "evaluation.runner",
                "--mode",
                "self-check",
                "--output-dir",
                str(output),
            ],
            cwd=ROOT,
            text=True,
            capture_output=True,
        )
        check(self_check.returncode == 0, f"Runner CLI failed: {self_check.stderr}")
        analyze = subprocess.run(
            [
                sys.executable,
                "-m",
                "evaluation.analyzer",
                "--input",
                str(output / "self-check-runs.json"),
                "--output-json",
                str(output / "cli-analysis.json"),
                "--output-md",
                str(output / "cli-analysis.md"),
            ],
            cwd=ROOT,
            text=True,
            capture_output=True,
        )
        check(analyze.returncode == 0, f"Analyzer CLI failed: {analyze.stderr}")
        check((output / "cli-analysis.json").exists(), "CLI JSON output missing")
        check((output / "cli-analysis.md").exists(), "CLI Markdown output missing")

    print(
        "Evaluation harness smoke test passed: 12 tasks, 60 synthetic runs, "
        "grounding/retention/receipt guards, ratings and fact-check ingestion, CLI pipeline."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
