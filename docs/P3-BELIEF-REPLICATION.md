# Does removing question generation move the belief count? — result

Generated from `docs/p3_belief_replication.json` by `python -m benchmarks.p3_belief_replication --render`. Do not edit by hand.

Protocol: `docs/P3-QUESTION-GENERATION-PREREGISTRATION.md`, Addendum A, section A.4 (frozen 2026-12-14). World: `lattice_L1`, design `L1_hub1_t3_disjoint`, 3000 cycles, 8 rotations, engine seed `20261023`.

**Label: `BELIEFS_RISE`**

**Primary** — distinct beliefs ever formed by cycle 3000. Paired `NO_QUESTIONS` − `FULL`, 8 rotations, 95% percentile bootstrap, 10000 replicates: mean **1.375**, interval **[1.125, 1.75]**; floor **1** item(s). Higher on 8 rotations, lower on 0, equal on 0.

## Per rotation

| Rotation | `FULL` beliefs | `NO_QUESTIONS` beliefs | Difference |
| --- | --- | --- | --- |
| 0 | 23 | 25 | +2 |
| 1 | 24 | 25 | +1 |
| 2 | 23 | 25 | +2 |
| 3 | 23 | 25 | +2 |
| 4 | 24 | 25 | +1 |
| 5 | 24 | 25 | +1 |
| 6 | 24 | 25 | +1 |
| 7 | 24 | 25 | +1 |

## The whole inventory, on the current build

Means over the 8 rotations. A category that M5 counts is marked.

| Category | `FULL` | `NO_QUESTIONS` | Change | Counted by M5 |
| --- | --- | --- | --- | --- |
| beliefs | 23.625 | 25.0 | +1.375 | yes |
| questions | 10.75 | 0.0 | -10.750 | yes |
| theories | 14.75 | 15.75 | +1.000 | no |
| dreams | 22.5 | 19.875 | -2.625 | yes |
| investigations | 18.375 | 14.5 | -3.875 | no |
| experiments | 18.375 | 14.5 | -3.875 | yes |

## Gates

| Gate | Result |
| --- | --- |
| G1_intervention | pass |
| G2_rotation_live | pass |
| G3_paired_completeness | pass |
| G4_reference_alive | pass |
| G5_floor_measurable | pass |
| G6_endpoint_is_the_claim | pass |

## What the label means

- `BOOKKEEPING` — the belief count does not move. The P3 reversal lives in the categories the question layer feeds, so it is a property of the composite measure.
- `BELIEFS_RISE` — removing the layer adds beliefs. The next step is a mechanism test on the experiment-result feedback channel, not a capability claim.
- `BELIEFS_FALL` — the layer protects the belief population. The same mechanism test follows, with the opposite sign.
- `INCONCLUSIVE` or `VOID` — no decision.

## Scope

One stimulus (`lattice_L1`), one family. The eight rotations are eight phase offsets of one stream, so the result is about phase sensitivity on this stimulus, not about a world family. The ablation is an in-process subclass, not a shipped build (rule 31). The belief count says how many beliefs the organism formed, not whether they are right; no held-out score is computed here.
