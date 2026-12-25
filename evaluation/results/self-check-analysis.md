# THE COUNCIL — Evaluation Analysis / 评估分析

- Generated: `2026-12-17T16:13:49.741398Z`
- Packet: `council-eval-self-check-2c9f3c14e4e2`
- Task manifest: `1.0.0` (frozen `2026-12-18`, 12 tasks)
- Empirical effectiveness claim allowed: **False**

## Quality warnings / 质量警告

- This packet contains Demo or synthetic self-check runs. It validates the harness and must not support effectiveness claims about models or multi-agent systems.
- No human ratings CSV supplied: coverage is structural, while accuracy, nuanced evidence quality and bias require independent raters.
- No fact-check CSV supplied: checkable-claim accuracy is unavailable (null).

## Structural condition summary / 结构化条件汇总

| Condition | Runs | Complete/partial | Coverage mean | Diversity ratio | Constraint mean | Evidence anchors | Ungrounded verified | Bias events coded | Median latency ms | Known cost USD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| B0 | 12 | 12 | 0.750 | 0.750 | 1.000 | 0.667 | 0 | 12/24 | 1655.0 | — |
| B1 | 12 | 12 | 0.750 | 0.750 | 1.000 | 0.667 | 0 | 12/24 | 1755.0 | — |
| M1 | 12 | 12 | 0.750 | 0.750 | 1.000 | 0.667 | 0 | 12/24 | 2455.0 | — |
| M2 | 12 | 12 | 0.750 | 0.750 | 1.000 | 0.667 | 0 | 12/24 | 3155.0 | — |
| H1 | 12 | 12 | 0.750 | 0.750 | 1.000 | 0.667 | 0 | 12/24 | — | — |

## Paired differences / 配对差值

Descriptive deltas against `B0`; 95% intervals are bootstrap diagnostics, not superiority tests.

| Comparison | Metric | n | Mean delta | Median delta | 95% bootstrap interval |
|---|---|---:|---:|---:|---|
| B1-B0 | coverage | 12 | 0.000 | 0.000 | [0.000, 0.000] |
| B1-B0 | diversity_structural | 12 | 0.000 | 0.000 | [0.000, 0.000] |
| B1-B0 | hard_constraint_compliance | 12 | 0.000 | 0.000 | [0.000, 0.000] |
| M1-B0 | coverage | 12 | 0.000 | 0.000 | [0.000, 0.000] |
| M1-B0 | diversity_structural | 12 | 0.000 | 0.000 | [0.000, 0.000] |
| M1-B0 | hard_constraint_compliance | 12 | 0.000 | 0.000 | [0.000, 0.000] |
| M2-B0 | coverage | 12 | 0.000 | 0.000 | [0.000, 0.000] |
| M2-B0 | diversity_structural | 12 | 0.000 | 0.000 | [0.000, 0.000] |
| M2-B0 | hard_constraint_compliance | 12 | 0.000 | 0.000 | [0.000, 0.000] |
| H1-B0 | coverage | 12 | 0.000 | 0.000 | [0.000, 0.000] |
| H1-B0 | diversity_structural | 12 | 0.000 | 0.000 | [0.000, 0.000] |
| H1-B0 | hard_constraint_compliance | 12 | 0.000 | 0.000 | [0.000, 0.000] |

## Human rubric / 人工评分

No human rating CSV supplied; accuracy and qualitative dimensions are unavailable.

## Fact checks / 事实核验

No fact-check CSV supplied; accuracy remains unavailable (null).

## Interpretation boundary / 解释边界

- Coverage and diversity here are structural calculations against structured tags; they do not measure truth or semantic quality by themselves.
- Evidence anchor coverage checks provenance shape, not whether a source exists or supports the claim.
- Bias output counts evidence-coded audit events; it does not infer a latent bias percentage.
- Missing costs remain null and are never treated as zero.
- Paired intervals are descriptive bootstrap intervals, not proof of superiority.
- Multi-agent performance is not assumed in advance; any real claim requires non-synthetic provider runs, independent blinded raters and verified claims.
