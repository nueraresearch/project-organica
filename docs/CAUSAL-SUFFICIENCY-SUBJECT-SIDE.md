# Subject-Side Causal-Sufficiency — Results

**Status:** RUN. **Block label:** `VOID`.

Pre-registration: `docs/CAUSAL-SUFFICIENCY-SUBJECT-SIDE-PREREGISTRATION.md` (SHA-256 `50cf7f61e5b20f6ac1f59b55abb06a9c15b0a590f455608b6d9854fa7d3aeb0a`).
Grant: `docs/AUTHORISATION-CAUSAL-SUFFICIENCY-SUBJECT-SIDE.md`.
Engine: `0.16.1` (`61237950781c1206373b8cb256e4b99014c39e3f`, sha256 `429f7f7506d5a48ea1b6bf08b1078d145908fa15b1502010b448fad7dc67437c`).

## Design

- Seeds: `20261100`, `20261101`, `20261102`, `20261103`, `20261104`.
- Arms: control, intervention, sham; 200 cycles each; removal at the cycle-110 boundary.
- Evaluation split: cycles 150–199; endpoint: transfer_split_log_loss.
- Residual state: temporal edges removed for the removed tag; co-occurrence counts, tag-frequency counts, and event rows retained.

## Gates

| gate | pass | evidence |
|---|---|---|
| G1 intervention_fired | PASS | seed 20261100: intervention target 15→0, sham target 15→15; seed 20261101: intervention target 15→0, sham target 15→15; seed 20261102: intervention target 15→0, sham target 15→15; seed 20261103: intervention target 15→0, sham target 15→15; seed 20261104: intervention target 15→0, sham target 15→15 |
| G2 single_variable | PASS | observe/env rows per seed (control/intervention/sham): seed 20261100: 1477/1477/1477; seed 20261101: 1476/1476/1476; seed 20261102: 1481/1481/1481; seed 20261103: 1492/1492/1492; seed 20261104: 1478/1478/1478 |
| G3 target_sham_distinct | PASS | seed 20261100: amber (p0q0) vs crimson (p1q1); seed 20261101: crimson (p0q0) vs amber (p1q1); seed 20261102: cedar (p1q1) vs fern (p0q0); seed 20261103: amber (p0q1) vs maple (p1q0); seed 20261104: birch (p0q0) vs fern (p1q1) |
| G4 seeds_live | FAIL | causal deltas vary=False [0.0, 0.0, 0.0, 0.0, 0.0]; live beliefs min=15, live theories min=0; all arms >=1=False |
| G5 floor_measurable | PASS | seed 20261100 replicate: control diff 0.0; intervention diff 0.0; sham diff 0.0; largest diff 0.0; floor 1e-06 |
| G6 endpoint_is_the_claim | PASS | endpoint=transfer_split_log_loss; contrast uses transfer log loss only |
| G7 residual_state_named | PASS | temporal edges removed for the removed tag; co-occurrence counts, tag-frequency counts, and event rows retained |

## Contrast C (causal vs sham, paired over 5 seeds)

| seed | control LL | intervention LL | sham LL | causal delta | sham delta | C | early causal delta | live beliefs | live theories |
|---|---|---|---|---|---|---|---|---|---|
| 20261100 | 0.402445 | 0.402445 | 0.402445 | 0.0 | 0.0 | 0.0 | 0.000655 | 15/15/15 | 0/0/0 |
| 20261101 | 0.402448 | 0.402448 | 0.402448 | 0.0 | 0.0 | 0.0 | 0.002005 | 15/15/15 | 0/0/0 |
| 20261102 | 0.402483 | 0.402483 | 0.402483 | 0.0 | 0.0 | 0.0 | 0.001033 | 15/15/15 | 0/0/0 |
| 20261103 | 0.401471 | 0.401471 | 0.401471 | 0.0 | 0.0 | 0.0 | 0.001333 | 15/15/15 | 0/0/0 |
| 20261104 | 0.40079 | 0.40079 | 0.40079 | 0.0 | 0.0 | 0.0 | 0.000602 | 15/15/15 | 0/0/0 |

- C values: [0.0, 0.0, 0.0, 0.0, 0.0]; mean 0.0; 95% bootstrap [0.0, 0.0] (10000 replicates, seed 20261217).
- Floor f: 1e-06.
- Contrast class: `NOT_SUFFICIENT`.
- Block label: `VOID`.

## Time course

- Early (cycle-110) mean causal delta: 0.001126.
- Late (cycle-200) mean causal delta: 0.0.
- Time-course class: `REGENERATED`.

## Interpretations recorded before reading the result

- G2: 'same number of event rows on the same stimulus' is read as the world observation rows ingested (event_type='observe', source='env'); total event rows include sleep-stored candidate payloads and are recorded descriptively, not gated.
- G5: '1 item' is read as one unit in the reported sixth decimal of log loss (1e-6 nats); the floor is max(1e-6, largest absolute replicate difference across arm log losses and derived deltas).
- Time course: the early/late causal deltas used for the class are the means over the 5 seeds; per-seed values are recorded.

## Limits

A positive result is an in-process direction, not a claim about the shipped organism (pre-registration §14). The experiment measures one world family, one stimulus and one engine build. Residual state (co-occurrence, tag-frequency and event rows) is retained.
