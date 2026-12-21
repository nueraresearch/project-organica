# Subject-Side Causal-Sufficiency Experiment — Pre-Registration

**Status:** protocol. Not a build result, not an outcome. No cell has run.
**Engine:** frozen at `v0.9.0` / `audit-trace-v1`; nothing here changes it.
**Companion:** `docs/CAUSAL-SUFFICIENCY-PROTOCOL.md` records the predictor-side
ablation (removal from the readout). This document records the subject-side
experiment (removal from the organism's stored state, with continuation), which
is a separate question and needs its own pre-registration (rule 22).

## 1. What the predictor-side ablation does and does not show

The predictor-side ablation in `benchmarks/causal_sufficiency_ablation.py`
removes a tag's outgoing temporal edges from the **readout** and measures the
change in held-out prediction. That tests the instrument: it asks whether the
auditor's reconstruction treats the structure as load-bearing. It does not
test the organism, because the organism's stored state is untouched and no
consolidation or regeneration can occur.

This experiment removes the structure from the **organism's stored state** and
continues training, so that consolidation, decay and regeneration can act on
the gap. It tests the mechanism (rule 22): does the organism's output depend
on the structure, and does the organism regenerate it?

## 2. Question

When a structure (a tag's outgoing temporal edges) is removed from the
organism's stored state at the end of formation and training continues, does
held-out prediction degrade more than when an unrelated structure is removed,
and does the organism regenerate the removed structure?

## 3. The two different experiments (rule 22)

This pre-registration commits to the subject-side arm only. The predictor-side
arm (already run as a harness, not yet as a judged block) is the
instrument-side counterpart and is not re-run here. The two are reported
separately; a positive in one does not license a claim in the other.

## 4. What "removing a structure" leaves behind

Removing a tag's outgoing temporal edges deletes the rows in the organism's
temporal graph where that tag is the source. It does **not** remove:

- the co-occurrence counts for that tag,
- the tag-frequency counts for that tag,
- the event rows that contain that tag,
- any candidate or hypothesis that references that tag.

So the condition is **temporal-edge removal with derived counts retained**
(rule 23b). It is named for what it actually does, not for the simpler
operation it is not. Every arm states the same residual state, or the
comparison becomes about unequal access rather than about the mechanism.

## 5. Arms — frozen

| arm | procedure |
|---|---|
| **Control** | Train the frozen engine for 200 cycles on the compositional world. Build the predictor from the organism's temporal memory. Evaluate held-out prediction on the transfer split. |
| **Intervention** | Train 110 cycles (formation). Remove the **target** tag's outgoing temporal edges from the organism's stored state. Continue training cycles 110–200 with normal ingestion and consolidation. Build the predictor. Evaluate held-out prediction on the transfer split. |
| **Sham** | Same as Intervention, but remove the **sham** tag's outgoing temporal edges. |

All three arms use the same seed, the same world, the same ingestion order,
and the same evaluation. They differ only by which tag's outgoing edges are
removed (or none). Removal happens once, at the cycle-110 boundary, in all
three arms including Control (Control removes nothing).

## 6. Target and sham selection — fixed before any run

Selection is by **world metadata**, not by measured edge counts, so it cannot
be chosen to make the test pass.

- **Target tag:** the first tag (sorted alphabetically) among the held cell's
  four tags. The held cell is the cell whose flip-P transitions are withheld
  from the training stream, so its tags are present but its flip-P evidence
  is missing; this is the structure the organism must generalise, and therefore
  the most informative structure to remove.
- **Sham tag:** the first tag (sorted alphabetically) among the tags of the
  cell that is diagonally opposite to the held cell (flip both P and Q). This
  is the most distant cell, maximising unrelatedness to the target.

**G3 (target–sham distinct):** target ≠ sham, and the two tags belong to
different cells. Verified before any measurement.

## 7. World, formation and evaluation — fixed

- **World:** compositional world (`benchmarks/acquisition_compositional.py`),
  same generator as the functional-utility experiment.
- **Formation exposure:** cycles 0–109 only for learning the law (the engine
  sees no transfer event during formation). Removal happens at the cycle-110
  boundary.
- **Continuation:** cycles 110–199, normal ingestion, retention and transfer
  phases. The organism may regenerate the removed edges.
- **Evaluation split:** transfer split, cycles 150–199 (consecutive event pairs,
  the unmodified continuation of the same law), exactly as in the
  functional-utility experiment.
- **Organica readout:** temporal edges with the calibrated back-off
  `alpha = 256.0` (`docs/FUNCTIONAL-STRUCTURE-PREREGISTRATION.md`).
- **Baseline:** the tuned bigram on the declared `BIGRAM_GRID`, selected on
  the last 15 formation cycles and refit on all formation rows, exactly as in
  `benchmarks/functional_utility_transfer_experiment.py`.
- **Score:** mean pairwise log-loss in nats, using
  `benchmarks.acquisition_baselines.score` with word-level tags and
  `exclude_self=True`. Lower is better.

## 8. Seeds — fixed

- **Primary seeds:** `20261100`, `20261101`, `20261102`, `20261103`,
  `20261104` (5 seeds), the same set as the functional-utility replication,
  so the two experiments share a world axis.
- **Determinism rerun:** seed `20261100` run twice in separate processes.
- **Rationale for 5 seeds:** matches the functional-utility replication, which
  showed transfer margins `+0.004116` to `+0.026755` with SD `0.009047`. Five
  seeds is enough to detect a subject-side effect that is clearly larger than
  the sham; more seeds are not justified unless the first five disagree.

## 9. Metric

Let `LL_control`, `LL_intervention`, `LL_sham` be the transfer-split log
losses of the three arms.

- **Causal delta (subject):** `Δ_c = LL_intervention − LL_control`.
- **Sham delta (subject):** `Δ_s = LL_sham − LL_control`.
- **Time course:** causal delta measured immediately after removal
  (cycle 110, on the retained predictor) and at the final evaluation
  (cycle 200). Denote `Δ_c^early` and `Δ_c^late`.

A positive delta means the removal made prediction worse.

## 10. Gates — frozen, all must pass

| gate | what it checks |
|---|---|
| **G1 `intervention_fired`** | Read back from the organism's state, not assumed: after removal, the target (sham) tag's outgoing temporal edge count is 0 in the Intervention (Sham) arm, and unchanged in Control. Verified by reading `temporal_edges`. |
| **G2 `single_variable`** | Every arm stores the same number of event rows on the same stimulus; the arms differ only by the removal. Verified by row counts. |
| **G3 `target_sham_distinct`** | Target ≠ sham and they belong to different cells (§6). |
| **G4 `seeds_live`** | The causal delta varies across the 5 seeds (not all identical), and every seed ends with at least one live belief and one live theory in every arm. |
| **G5 `floor_measurable`** | A second-process replicate of seed `20261100` exists in every arm; the floor is the larger of 1 item and the largest absolute replicate difference. |
| **G6 `endpoint_is_the_claim`** | The scored quantity is transfer-split log loss; no structural metric (edge count, structure count) is used as the endpoint. |
| **G7 `residual_state_named`** | The report states the residual state from §4 (temporal edges removed; co-occurrence, tag-frequency and event rows retained) for every arm. |

A gate that fails makes the block **`VOID`**. `VOID` is not evidence in either
direction (rule 31b): the block measured nothing it can use, and the remedy is
a new pre-registration.

## 11. Contrasts and decision rule — frozen

Paired over the 5 seeds. The interval is a percentile bootstrap of the mean
over seeds: 95%, 10,000 replicates, seed `20261217`.

| contrast | computation | reads as |
|---|---|---|
| **C — causal vs sham** | `Δ_c − Δ_s` over seeds | positive when the target removal hurts more than the sham removal |

With `f` the floor from G5:

| condition | class |
|---|---|
| `lo > f` (lower bound of C's interval exceeds f) | `CAUSALLY_SUFFICIENT` — the structure is load-bearing on the subject side |
| `hi < −f` | `SHAM_LARGER` — the sham removal hurts more; the target is not shown to be load-bearing |
| `lo ≥ −f` and `hi ≤ f` | `NOT_SUFFICIENT` — neither removal moves the count beyond the floor |
| anything else | `UNRESOLVED` |

**Block label** (from C's class):

| class | label |
|---|---|
| any gate fails | `VOID` |
| `CAUSALLY_SUFFICIENT` | `SUBJECT_SIDE_SUFFICIENT` |
| `SHAM_LARGER` | `SUBJECT_SIDE_NOT_SUFFICIENT` |
| `NOT_SUFFICIENT` | `SUBJECT_SIDE_INERT` |
| `UNRESOLVED` | `INCONCLUSIVE` |

## 12. Time-course classification — frozen

Using the early (cycle-110) and late (cycle-200) causal deltas:

| condition | class |
|---|---|
| `|Δ_c^late| < 0.5 × |Δ_c^early|` and `Δ_c^early > 0` | `REGENERATED` — the organism recovered the structure; the removal blocked future production only briefly |
| `|Δ_c^late| ≥ 0.5 × |Δ_c^early|` and `Δ_c^early > 0` | `PERSISTENT_EFFECT` — the removal's effect persists; the structure is needed for continued production (a crossover is possible and is reported) |
| `Δ_c^early ≤ 0` | `NO_INITIAL_EFFECT` — removal did not hurt initially; time course not classified |

The time-course class is reported alongside the block label and does not
override it. A `REGENERATED` result with `SUBJECT_SIDE_SUFFICIENT` means the
structure was load-bearing but the organism regenerated it; a
`PERSISTENT_EFFECT` result means the structure is load-bearing and
non-regenerable within this horizon.

## 13. What each label licenses — written before any cell

- **`SUBJECT_SIDE_SUFFICIENT`.** The removed structure is load-bearing on the
  subject side: its absence degrades held-out prediction more than an
  unrelated structure's absence. The next step is a versioned engine
  hypothesis about structure-dependent prediction, tested on the shipped build
  with its own same-build control and seed axis (rule 31) — not a measure
  change. It does **not** imply that the predictor-side ablation would agree;
  the two are reported separately.
- **`SUBJECT_SIDE_NOT_SUFFICIENT`.** The target removal did not hurt more than
  the sham. The structure is not shown to be causally sufficient on the subject
  side. The next test is a different structure or a different removal point,
  in a new pre-registration.
- **`SUBJECT_SIDE_INERT`.** Neither removal moved the count beyond the floor.
  The removed structures were not load-bearing for this endpoint; the
  intervention's residual state (§4) may be the cause, and is reported.
- **`INCONCLUSIVE`.** No decision. The remedy is more seeds or a second
  stimulus, in a new pre-registration, not a re-reading of this block.
- **`VOID`.** Nothing. No inference is drawn from any arm.

## 14. Limits, stated before any cell

- **One stimulus, one world family, one engine build.** The five seeds vary the
  world (held cell, tag mapping) but not the family. The experiment measures
  the compositional world only.
- **In-process treatment, not the shipped build.** The removal is applied to an
  in-process memory instance. It shares one build and one stimulus with the
  control, which is what makes the contrast a comparison, and it is not the
  shipped organism (rule 31a). A positive result is a direction, not a claim
  about Organica.
- **Residual state.** The removal leaves co-occurrence, tag-frequency and
  event rows intact (§4). A structure whose effect runs through those
  channels rather than through temporal edges alone is not tested by this
  experiment.
- **Removal point.** Removal happens once, at the cycle-110 boundary. A
  removal at a different point (mid-formation, or after consolidation) is a
  different experiment.
- **A belief count / log loss says how well the predictor scores, not whether
  the structure is right.** No capability claim follows from any label.
- **The two routes are closed one at a time.** This experiment removes one
  structure. Interactions between removed structures are not measured.

## 15. Artifacts and checks (planned)

- Harness: `benchmarks/causal_sufficiency_subject_side.py`
  (`--measure`, `--finish`, `--render`, `--check`), to be built before the
  first cell.
- Artifact: `docs/causal_sufficiency_subject_side.json`; per-cell parts under
  `docs/causal_sufficiency_subject_side/parts/`.
- Page: `docs/CAUSAL-SUFFICIENCY-SUBJECT-SIDE.md`, rendered from the artifact.
- Tests: `tests/test_causal_sufficiency_subject_side.py`.
- The artifact records the SHA-256 of this document. `--check` fails if the
  document changed after the block ran, so a post-hoc edit cannot pass as the
  frozen protocol.

## 16. What this does not change

- No engine file is modified. No version bump, no re-pin, no new tag.
- The predictor-side protocol and harness are untouched.
- The functional-utility pre-registration, results and replication artifact
  are untouched.
- No seed is consumed, no cell is run, no grant is recorded. A dated grant and
  a built harness are required before the first cell.