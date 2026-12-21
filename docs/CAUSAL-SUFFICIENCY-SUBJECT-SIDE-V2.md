# Subject-Side Causal-Sufficiency V2 — Results

**Status:** RUN. **Block label:** `SUBJECT_SIDE_SUFFICIENT`.

Pre-registration: `docs/CAUSAL-SUFFICIENCY-SUBJECT-SIDE-PREREGISTRATION-V2.md` (SHA-256 `1541017a5389d79b1df4caf0bbcee156f82c9b763af3af582ab48d0a9a39779d`).
Grant: `docs/AUTHORISATION-CAUSAL-SUFFICIENCY-SUBJECT-SIDE-V2.md`.
Engine: `0.16.1` (`61237950781c1206373b8cb256e4b99014c39e3f`, sha256 `429f7f7506d5a48ea1b6bf08b1078d145908fa15b1502010b448fad7dc67437c`).

## Design

- Primary seeds: `20350101`, `20350102`, `20350103`, `20350104`, `20350105`.
- Qualification seeds: `20350106`, `20350107`, `20350108`, `20350109`, `20350110`.
- Arms: control, intervention, sham; 200 cycles each; removal at the cycle-110 boundary.
- Primary evaluation split: cycles 150–199; primary endpoint: cycle-110 transfer_split_log_loss_cycle_110.
- Residual state: temporal edges removed for the removed tag; co-occurrence counts, tag-frequency counts, and event rows retained.

## Qualification (G0)

Stimulus: `L1_hub1_t3_disjoint`, 216 events; rotations 0–4 for seeds `20350106`, `20350107`, `20350108`, `20350109`, `20350110`.

| seed | rotation | beliefs c110 | theories c110 | beliefs c200 | theories c200 | pass |
|---|---|---|---|---|---|---|
| 20350106 | 0 | 22 | 4 | 22 | 4 | PASS |
| 20350107 | 1 | 22 | 4 | 22 | 4 | PASS |
| 20350108 | 2 | 22 | 4 | 22 | 4 | PASS |
| 20350109 | 3 | 22 | 4 | 22 | 4 | PASS |
| 20350110 | 4 | 22 | 4 | 22 | 4 | PASS |

- Qualification passed: **yes**.

## Gates

| gate | pass | evidence |
|---|---|---|
| G0 qualification_theory_layer_live | PASS | qualification passed=True; 5 seeds checked |
| G1 intervention_fired | PASS | seed 20350101: intervention target 15→0, sham target 15→15; seed 20350102: intervention target 15→0, sham target 15→15; seed 20350103: intervention target 15→0, sham target 15→15; seed 20350104: intervention target 15→0, sham target 15→15; seed 20350105: intervention target 15→0, sham target 15→15 |
| G2 single_variable | PASS | observe/env rows per seed (control/intervention/sham): seed 20350101: 1502/1502/1502; seed 20350102: 1496/1496/1496; seed 20350103: 1490/1490/1490; seed 20350104: 1496/1496/1496; seed 20350105: 1482/1482/1482 |
| G3 target_sham_distinct | PASS | seed 20350101: cedar (p1q0) vs amber (p0q1); seed 20350102: birch (p1q0) vs sable (p0q1); seed 20350103: indigo (p0q1) vs crimson (p1q0); seed 20350104: fern (p1q1) vs crimson (p0q0); seed 20350105: birch (p0q0) vs amber (p1q1) |
| G4a seeds_vary | PASS | causal deltas=[0.001647, 0.001146, 0.000603, 0.001814, 0.001366]; varies=True |
| G4b beliefs_live | PASS | all arms >=1 live belief at cycle 110 and 200=True; min=11 |
| G4c theory_layer_reachable | PASS | G0 passed=True; primary live theories min c110=0, c200=0 (descriptive) |
| G5 floor_measurable | PASS | seed 20350101 replicate: control diff 0.0; intervention diff 0.0; sham diff 0.0; largest diff 0.0; floor 1e-06 |
| G6 endpoint_is_the_claim | PASS | endpoint=transfer_split_log_loss_cycle_110 at cycle 110 |
| G7 residual_state_named | PASS | temporal edges removed for the removed tag; co-occurrence counts, tag-frequency counts, and event rows retained |

## Contrast C (causal vs sham at cycle 110, paired over 5 seeds)

| seed | cycle-110 control | intervention | sham | causal delta | sham delta | C | cycle-200 causal delta | live beliefs c110/c200 (C/I/S) | live theories c110/c200 (C/I/S) |
|---|---|---|---|---|---|---|---|---|---|
| 20350101 | 0.403945 | 0.405592 | 0.404712 | 0.001647 | 0.000767 | 0.00088 | 0.0 | 11,15/11,15/11,15 | 0,0/0,0/0,0 |
| 20350102 | 0.403608 | 0.404754 | 0.404202 | 0.001146 | 0.000594 | 0.000552 | 0.0 | 12,15/12,15/12,15 | 0,0/0,0/0,0 |
| 20350103 | 0.401743 | 0.402346 | 0.402384 | 0.000603 | 0.000641 | -3.8e-05 | 0.0 | 12,15/12,15/12,15 | 0,0/0,0/0,0 |
| 20350104 | 0.403529 | 0.405343 | 0.403952 | 0.001814 | 0.000423 | 0.001391 | 0.0 | 12,15/12,15/12,15 | 0,0/0,0/0,0 |
| 20350105 | 0.401017 | 0.402383 | 0.401549 | 0.001366 | 0.000532 | 0.000834 | 0.0 | 11,15/11,15/11,15 | 0,0/0,0/0,0 |

- C values: [0.00088, 0.000552, -3.8e-05, 0.001391, 0.000834]; mean 0.000724; 95% bootstrap [0.000311, 0.001112] (10000 replicates, seed 20261217).
- Floor f: 1e-06.
- Contrast class: `CAUSALLY_SUFFICIENT`.
- Block label: `SUBJECT_SIDE_SUFFICIENT`.

## Time course

- Early (cycle-110) mean causal delta: 0.001315.
- Late (cycle-200) mean causal delta: 0.0.
- Time-course class: `REGENERATED`.

## Interpretations recorded before reading the result

- G2: 'same number of world observation rows' is read as the world observation rows ingested (event_type='observe', source='env'); total event rows include sleep-stored candidate payloads and are recorded descriptively, not gated.
- G5: '1 item' is read as one unit in the reported sixth decimal of log loss (1e-6 nats); the floor is max(1e-6, largest absolute replicate difference across primary-arm cycle-110 log losses and derived primary causal/sham deltas and contrast C).  The second-process requirement is a run-procedure rule; part fields record the replicate flag, not the process id.
- Time course: the early and late causal deltas used for the class are the means over the 5 primary seeds; per-seed values are recorded.  The primary contrast and block label use the cycle-110 endpoint only.
- Qualification: the cycle-110 measurement is taken after the sleep report for the 110th cycle and the final measurement after the 200th cycle.  The qualification cell mirrors benchmarks/p3_belief_replication.py: the stream is pre-stored as event rows and eight events are ingested per cycle.

## Limits

A positive result is an in-process direction, not a claim about the shipped organism (pre-registration §14). The experiment measures one world family, one engine build and one qualification stimulus. Residual state (co-occurrence, tag-frequency and event rows) is retained.
