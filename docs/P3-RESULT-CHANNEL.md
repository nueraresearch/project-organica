# Does the belief rise pass through the experiment-result channel? — result

Generated from `docs/p3_result_channel.json` by `python -m benchmarks.p3_result_channel --render`. Do not edit by hand.

Protocol: `docs/P3-RESULT-CHANNEL-PREREGISTRATION.md` (frozen 2026-12-14). World: `lattice_L1`, design `L1_hub1_t3_disjoint`, 3000 cycles, 8 rotations, engine seed `20261023`.

**Label: `CHANNEL_ADDS_BELIEFS`**

## The channel is not reached on the shipped path

In the `NO_QUESTIONS` configuration — the one that produced `BELIEFS_RISE` — the cells executed **0** experiments and stored **0** `experiment_result` rows over the 8 rotations.

SleepService.run() selects experiments (sleep.py:347) and never calls execute_experiments(); the only caller is organica/environment.py:216, which the daemon does not use.

So no result row can be part of the +1.375 measured in S2. The live arms below ask what the channel would do if it were entered.

## The contrasts

Paired over the 8 rotations, 95% percentile bootstrap, 10000 replicates, floor **1** item(s). A `COSTS` class means closing the route raises the belief count, so the route lowers it; `ADDS` means closing the route lowers the count, so the route adds beliefs.

| Contrast | Base → treatment | Mean | Interval | Class | Higher / lower / equal |
| --- | --- | --- | --- | --- | --- |
| dose | `NO_QUESTIONS` → `NO_QUESTIONS_EXECUTES` | 7.625 | [7.25, 7.875] | `COSTS` | 8 / 0 / 0 |
| event route | `NO_QUESTIONS_EXECUTES` → `NO_QUESTIONS_EXECUTES_NO_EVENTS` | -7.625 | [-7.875, -7.25] | `ADDS` | 0 / 8 / 0 |
| handler route | `NO_QUESTIONS_EXECUTES` → `NO_QUESTIONS_EXECUTES_NO_PROMOTION` | 0.0 | [0.0, 0.0] | `NONE` | 0 / 0 / 8 |

## Beliefs per rotation

| Rotation | `NO_QUESTIONS` | live channel | no events | no handler writes |
| --- | --- | --- | --- | --- |
| 0 | 25 | 33 | 25 | 33 |
| 1 | 25 | 32 | 25 | 32 |
| 2 | 25 | 32 | 25 | 32 |
| 3 | 25 | 32 | 25 | 32 |
| 4 | 25 | 33 | 25 | 33 |
| 5 | 25 | 33 | 25 | 33 |
| 6 | 25 | 33 | 25 | 33 |
| 7 | 25 | 33 | 25 | 33 |

## Gates

| Gate | Result |
| --- | --- |
| G1_intervention_live | pass |
| G2_single_variable | pass |
| G3_rotation_live | pass |
| G4_reference_reproduced | pass |
| G5_floor_measurable | pass |
| G6_endpoint_is_the_claim | pass |

## The inventory, by arm

Means over the 8 rotations. A category that M5 counts is marked, but M5 is not scored here.

| Category | `NO_QUESTIONS` | live | no events | no handler writes | Counted by M5 |
| --- | --- | --- | --- | --- | --- |
| beliefs | 25.0 | 32.625 | 25.0 | 32.625 | yes |
| questions | 0.0 | 0.0 | 0.0 | 0.0 | yes |
| theories | 15.75 | 12.625 | 15.75 | 12.625 | no |
| dreams | 19.875 | 22.875 | 19.875 | 22.875 | yes |
| investigations | 14.5 | 18.0 | 14.5 | 18.0 | no |
| experiments | 14.5 | 18.0 | 14.5 | 18.0 | yes |

## S2 reproduction

`NO_QUESTIONS` belief counts in this block: 25, 25, 25, 25, 25, 25, 25, 25.

S2's own cells: 25, 25, 25, 25, 25, 25, 25, 25.

The two lists are equal, so this block runs the S2 reference, not a new arm.

## What the label means

- `CHANNEL_ADDS_BELIEFS` — the result feedback adds beliefs when it is live. The next step is a versioned engine hypothesis, tested on the shipped build, not a measure change.
- `CHANNEL_COSTS_BELIEFS` — the result feedback lowers the belief count when it is live. The next test is the sign of the result, not its presence.
- `CHANNEL_INERT` — making the channel live changes nothing and closing either route changes nothing. The next build is on the dream and investigation supply.
- `CHANNEL_SPLIT` — the two routes disagree in sign. The next arm closes both, and no engine claim is licensed.
- `INCONCLUSIVE` or `VOID` — no decision.

## Scope

One stimulus (`lattice_L1`), one family, one engine build. The eight rotations are phase offsets of one stream, so this is phase sensitivity on this stimulus, not a world family. The treatments are in-process subclasses and the live arms call one engine method once per cycle; this is not the shipped organism (rule 31). In a no-questions arm every experiment's expected outcomes are the strings `validated` and `refuted`, which the world never contains, so every live result is `refuted` and the validated path — including dream-to-hypothesis promotion — is not measured here. A belief count says how many beliefs were formed, not whether they are right; no held-out score is computed, and the two routes are closed one at a time.
