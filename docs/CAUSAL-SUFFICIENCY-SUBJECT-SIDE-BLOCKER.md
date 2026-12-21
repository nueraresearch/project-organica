# Causal-Sufficiency Subject-Side — Status

**Status:** RUN COMPLETED 2026-12-18. **Block label: `VOID`** (G4 failed).
**Pre-registration:** `docs/CAUSAL-SUFFICIENCY-SUBJECT-SIDE-PREREGISTRATION.md`.
**Grant:** `docs/AUTHORISATION-CAUSAL-SUFFICIENCY-SUBJECT-SIDE.md`.
**Harness:** `benchmarks/causal_sufficiency_subject_side.py`.
**Artifact:** `docs/causal_sufficiency_subject_side.json`.
**Per-cell parts:** `docs/causal_sufficiency_subject_side/parts/`.
**Results page:** `docs/CAUSAL-SUFFICIENCY-SUBJECT-SIDE.md`.

## 1. Run completed

The full block ran as granted and pre-registered:

- 5 primary seeds `20261100`–`20261104`, 3 arms each (Control, Intervention,
  Sham), 200 cycles per arm, removal at the cycle-110 boundary.
- Determinism rerun of seed `20261100` in a separate process, all 3 arms.
- All 18 arm cells wrote parts. All outputs are real run output.

## 2. Observed gate outcomes

| gate | outcome | key numbers |
|---|---|---|
| G1 intervention_fired | PASS | Intervention target edges 15→0 and Sham sham edges 15→0 on every seed; Control unchanged; Sham target unchanged, Intervention sham unchanged. |
| G2 single_variable | PASS | Observe/env rows equal across arms on every seed (1477, 1476, 1481, 1492, 1478). |
| G3 target_sham_distinct | PASS | Target and sham tags distinct and in opposite cells on every seed. |
| G4 seeds_live | **FAIL** | Causal deltas are identical `[0.0, 0.0, 0.0, 0.0, 0.0]` across seeds; live beliefs min 15 but live theories min 0 in every arm. |
| G5 floor_measurable | PASS | Separate-process replicate on seed `20261100` matches all arms (largest diff 0.0); floor `1e-06` (reporting resolution). |
| G6 endpoint_is_the_claim | PASS | Endpoint is transfer-split log loss; contrast uses log loss only. |
| G7 residual_state_named | PASS | Residual state named for every arm: temporal edges removed; co-occurrence, tag-frequency and event rows retained. |

## 3. Contrast C and time course

- Contrast C (causal minus sham delta) is `[0.0, 0.0, 0.0, 0.0, 0.0]` over the
  5 seeds; mean `0.0`; 95% bootstrap `[0.0, 0.0]` (10,000 replicates, seed
  `20261217`); floor `1e-06`; contrast class `NOT_SUFFICIENT`.
- Early (cycle-110) mean causal delta `0.001126`; late (cycle-200) mean causal
  delta `0.0`; time-course class `REGENERATED`.
- Because G4 failed, the frozen decision rule makes the block **`VOID`**: no
  inference is drawn from any arm (pre-registration §10/§13).

## 4. Interpretations recorded before reading the result

- G2 "same number of event rows on the same stimulus" is read as world
  observation rows (`event_type='observe'`, `source='env'`); total event rows
  include sleep-stored candidate payloads and are recorded descriptively.
- G5 "1 item" is read as one unit in the reported sixth decimal of log loss
  (`1e-6` nats); the floor is `max(1e-6, largest absolute replicate
  difference)`.
- Time-course early/late causal deltas are means over the 5 seeds; per-seed
  values are recorded in the artifact.

## 5. What this does not change

- No engine file, seed list, arm definition, gate threshold, contrast rule or
  time-course rule changed.
- The frozen pre-registration document was not edited after the run, so its
  recorded SHA-256 stays valid.
- The predictor-side protocol and harness are untouched. No capability claim
  follows from a `VOID` block.
