# Subject-Side Causal-Sufficiency Experiment V2 — Pre-Registration

**Status:** protocol. Not a result. No cell has run.
**Engine:** the frozen engine (`docs/engine_pin.json`); nothing here changes an
engine file.
**Supersedes for future runs only:** `docs/CAUSAL-SUFFICIENCY-SUBJECT-SIDE-PREREGISTRATION.md`
(V1). V1 and its grant, artifact, per-cell parts, page and blocker are frozen and
remain untouched. V1 returned `VOID` because its G4 gate failed; that block is not
re-read, re-scored, repaired or reused here (rule 31).

## 1. Why V2 exists

V1's G4 checked two different things in one gate:

1. the causal delta varies across the five seeds, and
2. every seed ends with at least one live belief and at least one live theory in
   every arm.

The V1 block is `VOID` because G4 failed: its final causal deltas were identical
across seeds and its final sleep report contained no live theories in any arm.
`VOID` is not evidence in either direction. The failure does identify an
instrument defect: V1 required a live theory layer on a stimulus that cannot
supply one.

The frozen engine forms a theory only when a subject retains at least two
competing hypotheses (`organica/sleep.py`, `_form_theories_and_questions`).
`MAX_HYPOTHESES = 15` limits the retained belief pool. The V1 compositional world
has 16 tags in four cells and draws two-tag events, so the retained beliefs do not
give a subject two competing expectations at the evaluation horizon. Requiring a
live theory there is an unreachable gate, not a test of the causal claim.

V2 makes three changes before any cell is run:

- **Theory liveness moves to a theory-bearing qualification stimulus.** V2 uses
  the frozen `lattice_L1` stimulus from `organica/branch_streams.py`
  (`L1_hub1_t3_disjoint`), whose shared triangles give subjects competing
  expectations and permit live theories under the same frozen engine. A separate
  qualification stage must pass before any primary cell runs.
- **The primary endpoint moves to immediately after removal (cycle 110).** V1's
  primary endpoint was the final evaluation at cycle 200, after 90 cycles in
  which the removed edges could regenerate. V2 scores the retained predictor at
  the cycle-110 boundary for the primary causal contrast. The cycle-200 evaluation
  remains the late time-course point.
- **G4 is split into explicit checks.** Seed variation, belief liveness in the
  primary arms, and theory-layer reachability on the qualification stimulus are
  separate conditions. None is a threshold softened after a run.

No V1 result value is used as evidence for a V2 hypothesis. The only V1 facts
used here are frozen gate outcomes and engine structure, which define the design
repair.

## 2. Question

When a tag's outgoing temporal edges are removed from the organism's stored
state at the end of formation, does held-out prediction immediately degrade more
than when an unrelated tag's edges are removed, and does continuation regenerate
the removed structure?

The causal claim is about **structural dependence at the removal point**. The
continuation is a separate time-course measurement of regeneration.

## 3. What "removing a structure" leaves behind

Removal deletes the rows in `precedes` where the removed tag is `tag_from`. It
does not remove:

- co-occurrence counts,
- tag-frequency counts,
- event rows containing the tag,
- hypotheses or other candidates that reference the tag.

The condition is **temporal-edge removal with derived counts retained** (rule
23b). Every arm states the same residual state. Any difference between arms must
come from the removed temporal edges, not from a different residual state.

## 4. Arms — frozen

| arm | procedure |
|---|---|
| **Control** | Train the frozen engine on the primary compositional world for 200 cycles. Remove nothing at cycle 110. Evaluate the retained predictor on the evaluation split at cycle 110 and the final predictor at cycle 200. |
| **Intervention** | Train 110 cycles (formation). At the cycle-110 boundary remove the target tag's outgoing temporal edges from the stored state. Evaluate the retained predictor immediately. Continue cycles 110–199 with normal ingestion and consolidation. Evaluate the final predictor at cycle 200. |
| **Sham** | Same as Intervention, but remove the sham tag's outgoing temporal edges at the cycle-110 boundary. |

All three arms use the same seed, same world, same ingestion order and same
evaluation split. Control also passes through the cycle-110 boundary; it removes
nothing. The removal happens once in every arm.

## 5. Primary world — frozen

- **Generator:** `benchmarks/acquisition_compositional.py`,
  `generate_compositional_world(seed=seed, cycles=200)`, the same world family as
  V1.
- **Formation:** cycles 0–109. No removal during formation.
- **Removal:** at the cycle-110 boundary.
- **Continuation:** cycles 110–199, normal ingestion and consolidation.
- **Evaluation split:** transfer split, cycles 150–199, consecutive event pairs
  from the same world, exactly as V1. The retained cycle-110 predictor is scored
  on this split for the primary endpoint; the cycle-200 predictor is scored on the
  same split for the late time-course point.
- **Organica readout:** temporal edges with calibrated back-off `alpha = 256.0`
  (`docs/FUNCTIONAL-STRUCTURE-PREREGISTRATION.md`), base rates from formation
  rows (cycles 0–109).
- **Baseline:** tuned bigram on `BIGRAM_GRID`, selected on the last 15 formation
  cycles and refit on all formation rows, as in V1. It is reported descriptively.
- **Score:** mean pairwise log loss in nats with
  `benchmarks.acquisition_baselines.score`, word-level tags,
  `exclude_self=True`. Lower is better.

## 6. Target and sham selection — frozen

Selection is by **world metadata**, not by measured edge counts.

- **Target:** the first tag (sorted alphabetically) of the held cell.
- **Sham:** the first tag (sorted alphabetically) of the cell diagonally
  opposite to the held cell (both P and Q flipped).

This is the V1 rule, applied to the fresh V2 seeds. G3 verifies that target and
sham differ and belong to different cells before any outcome is read.

## 7. Theory-bearing qualification stimulus — frozen

The qualification stage exists only to prove that the frozen engine's theory
layer is reachable and live at the V2 measurement horizon on a stimulus that
supplies competing expectations. It is not a causal arm and its endpoint is not
the causal claim.

- **Design:** `L1_hub1_t3_disjoint` from
  `organica/branch_streams.py` (`lattice_designs(NEUTRAL_HUB, NEUTRAL_PETALS)`).
  The three triangles share the hub `alpha` and use petals `bravo`–`golf`.
- **Stream:** `lattice_stream(triangles, block_repeat=4, repeats=6)`: 216 events.
  For qualification seed index `j = 0, 1, 2, 3, 4`, rotate the stream by `j`
  events (the P3 rotation convention).
- **Cycle loop:** cycles 0–199, eight events per cycle from
  `organica.streams.EVENTS_PER_CYCLE`, cycling through the rotated stream as in
  `benchmarks/p3_belief_replication.py`. One no-removal cell per qualification
  seed. The engine is the unmodified `SleepService` with its default retention
  and decay settings.
- **Measurement:** after the cycle-110 sleep report and after the final
  cycle-200 sleep report, record `len(report.hypotheses)` and
  `len(report.theories)`.
- **Qualification rule:** the qualification passes only if **every**
  qualification seed has at least one live belief and at least one live theory at
  **both** cycle 110 and cycle 200. If it fails, the primary block is **not run**;
  the qualification failure is recorded and no causal `VOID` block is created.

This uses the existing theory-bearing stimulus and does not change the engine.
The G0 qualification check is a precondition, not a result about causal
sufficiency.

## 8. Seeds — frozen

- **Primary seeds:** `20350101`, `20350102`, `20350103`, `20350104`, `20350105`
  (5 fresh seeds). They are disjoint from the V1 seeds
  (`20261100`–`20261104`) and from the consumed seed records at the time of this
  pre-registration.
- **Determinism rerun:** primary seed `20350101` run twice in separate processes,
  in all three arms.
- **Qualification seeds:** `20350106`, `20350107`, `20350108`, `20350109`,
  `20350110` (5 fresh seeds, one cell each). They are not primary seeds and are
  used only for the qualification stage.
- **Rationale:** five primary seeds match V1 and the functional-utility
  replication. Five qualification seeds make the reachability check a
  seed-level check rather than a single-draw check.

## 9. Metrics — frozen

At the **primary evaluation** (retained predictor at cycle 110, evaluated on the
transfer split):

- `Δ_c = LL_intervention − LL_control`
- `Δ_s = LL_sham − LL_control`
- `C = Δ_c − Δ_s`

A positive delta means the removal made prediction worse. Lower log loss is
better.

At the **late evaluation** (final predictor at cycle 200, same split):

- `Δ_c^late = LL_intervention^late − LL_control^late`
- `Δ_s^late = LL_sham^late − LL_control^late`

The early and late causal deltas form the time course. The primary contrast and
the block label use the cycle-110 endpoint only. The cycle-200 endpoint is
descriptive for the time-course class and does not re-score the primary
contrast.

## 10. Gates — frozen, all required

| gate | what it checks |
|---|---|
| **G0 `qualification_theory_layer_live`** | Before any primary cell runs: every qualification seed (`20350106`–`20350110`) has at least one live belief and at least one live theory at both cycle 110 and cycle 200 on the `L1_hub1_t3_disjoint` stream. Failure stops the block before primary cells; no primary result is produced. |
| **G1 `intervention_fired`** | Read back from the organism's state, not assumed: after removal the target (sham) tag's outgoing temporal edge count is 0 in the Intervention (Sham) arm, `edges_removed` equals the pre-removal count, and both counts are unchanged in Control and in the other arm's untouched tag. |
| **G2 `single_variable`** | Every primary arm stores the same number of world observation rows (`event_type='observe'`, `source='env'`) on the same stimulus. Total event rows, which include sleep payloads, are recorded descriptively and are not gated. |
| **G3 `target_sham_distinct`** | Target ≠ sham and they belong to different cells, by world metadata. |
| **G4a `seeds_vary`** | All five primary cycle-110 causal deltas exist and are not all identical. |
| **G4b `beliefs_live`** | Every primary seed ends with at least one live belief in every arm at both cycle 110 and cycle 200. |
| **G4c `theory_layer_reachable`** | G0 passed on the qualification seeds. Primary-arm theory counts are recorded descriptively because the compositional world is not a theory-bearing stimulus; the live-theory requirement is satisfied on the qualification stimulus, not silently dropped. |
| **G5 `floor_measurable`** | A second-process replicate of primary seed `20350101` exists in every arm. The floor `f` is the larger of 1 item (`1e-6` nats in the sixth decimal of log loss) and the largest absolute replicate difference across primary-arm log losses and derived deltas. |
| **G6 `endpoint_is_the_claim`** | The primary scored quantity is transfer-split log loss at cycle 110; no structural metric (edge count, theory count, hypothesis count) is the endpoint. |
| **G7 `residual_state_named`** | Every arm's report states the residual state from §3: temporal edges removed; co-occurrence, tag-frequency and event rows retained. |

If any required gate fails after the primary block runs, the block is **`VOID`**.
`VOID` is not evidence in either direction, and the remedy is a new
pre-registration. A G0 qualification failure stops the block before primary
cells; it is recorded as a qualification failure, not as a causal `VOID` result.

## 11. Contrast and decision rule — frozen

Paired over the five primary seeds. The interval is a percentile bootstrap of the
mean over seeds: 95%, 10,000 replicates, seed `20261217`.

With `C = Δ_c − Δ_s` and floor `f` from G5:

| condition | class |
|---|---|
| `lo > f` (lower bound of C's interval exceeds f) | `CAUSALLY_SUFFICIENT` |
| `hi < −f` | `SHAM_LARGER` |
| `lo ≥ −f` and `hi ≤ f` | `NOT_SUFFICIENT` |
| anything else | `UNRESOLVED` |

**Block label** (from C's class and the gates):

| class | label |
|---|---|
| any required gate fails | `VOID` |
| `CAUSALLY_SUFFICIENT` | `SUBJECT_SIDE_SUFFICIENT` |
| `SHAM_LARGER` | `SUBJECT_SIDE_NOT_SUFFICIENT` |
| `NOT_SUFFICIENT` | `SUBJECT_SIDE_INERT` |
| `UNRESOLVED` | `INCONCLUSIVE` |

The qualification gate G0 is judged before the primary cells. If G0 fails, no
primary label is produced.

## 12. Time-course classification — frozen

Using the means of the five primary seeds for the early (cycle-110) and late
(cycle-200) causal deltas:

| condition | class |
|---|---|
| `|Δ_c^late| < 0.5 × |Δ_c^early|` and `Δ_c^early > 0` | `REGENERATED` |
| `|Δ_c^late| ≥ 0.5 × |Δ_c^early|` and `Δ_c^early > 0` | `PERSISTENT_EFFECT` |
| `Δ_c^early ≤ 0` | `NO_INITIAL_EFFECT` |

The time-course class is reported alongside the block label and does not override
it. Per-seed early and late deltas are recorded. A `REGENERATED` result with
`SUBJECT_SIDE_SUFFICIENT` means the structure was load-bearing immediately after
removal and the organism later regenerated it; `PERSISTENT_EFFECT` means the
effect remains at cycle 200.

## 13. What each label licenses — written before any cell

- **`SUBJECT_SIDE_SUFFICIENT`.** The removed structure is load-bearing immediately
  after removal: its absence degraded held-out prediction more than an unrelated
  structure's absence at cycle 110. The next step is a versioned engine hypothesis
  tested on the shipped build with its own same-build control and seed axis (rule
  31), not a measurement change.
- **`SUBJECT_SIDE_NOT_SUFFICIENT`.** The target removal did not hurt more than the
  sham removal at the immediate endpoint. The structure is not shown to be
  causally sufficient on the subject side. The next test is a different structure
  or removal point in a new pre-registration.
- **`SUBJECT_SIDE_INERT`.** Neither removal moved the immediate endpoint beyond
  the floor. The residual state (§3) may be the cause and is reported.
- **`INCONCLUSIVE`.** No decision. The remedy is a new pre-registration, not a
  re-reading of this block.
- **`VOID`.** Nothing. No inference is drawn from any primary arm. A G0
  qualification failure stops before primary cells and licenses nothing about the
  causal claim.

No capability, transfer, retention or general engine claim follows from any
label.

## 14. Limits, stated before any cell

- **One primary world family, one engine build.** The five primary seeds vary the
  world's tag mapping and held cell, not the family. The primary world is the
  compositional world only.
- **The primary world is not theory-bearing.** V2 makes no claim that the primary
  arms' theory layer is live. G0 establishes reachability on `L1_hub1_t3_disjoint`
  under the same frozen engine; primary-arm theory counts are descriptive.
- **In-process treatment, not the shipped build.** Removal is applied to an
  in-process memory instance. The treatment and control share one build and
  stimulus, but this is a direction, not a claim about the shipped organism.
- **Residual state.** Co-occurrence, tag-frequency and event rows remain. A
  structure whose effect runs through those channels is not tested by removing
  temporal edges alone.
- **Removal point.** Removal happens once, at the cycle-110 boundary. A different
  removal point is a different experiment.
- **Immediate endpoint.** The primary endpoint measures dependence right after
  removal; it does not measure long-run prediction after regeneration. The
  late endpoint is only the time-course diagnostic.
- **One stimulus qualification.** G0 uses `L1_hub1_t3_disjoint` and five declared
  qualification seeds. It does not show that every stimulus has live theories.

## 15. Artifacts and checks (planned)

- **Harness:** `benchmarks/causal_sufficiency_subject_side_v2.py` with
  `--qualify`, `--measure`, `--finish`, `--render`, `--check`. It must exist and
  be tested before the first cell; the V1 harness is left untouched.
- **Artifact:** `docs/causal_sufficiency_subject_side_v2.json`.
- **Parts:** `docs/causal_sufficiency_subject_side_v2/parts/qualification/` and
  `docs/causal_sufficiency_subject_side_v2/parts/primary/`.
- **Page:** `docs/CAUSAL-SUFFICIENCY-SUBJECT-SIDE-V2.md`, rendered from the
  artifact with no hand-typed values.
- **Tests:** `tests/test_causal_sufficiency_subject_side_v2.py`, including tests
  that `--check` refuses a changed pre-registration, a missing qualification, a
  failed G0, incomplete seeds/cycles and a gate mismatch.
- The artifact records the SHA-256 of this document. `--check` fails if this
  document changes after the block is run, or if the qualification did not pass
  before primary cells.
- **Stop condition:** the V2 harness covers only the stages, arms, seeds, gates,
  contrast and time course declared here. It has no extra arms, endpoints or
  post-hoc rescoring.

## 16. What this does not change

- V1 (`docs/CAUSAL-SUFFICIENCY-SUBJECT-SIDE-PREREGISTRATION.md`), its grant,
  `docs/causal_sufficiency_subject_side.json`, its parts, its result page and its
  blocker are untouched. V1 remains frozen `VOID`.
- No engine file is modified. No version bump, re-pin or tag is made.
- The predictor-side protocol and harness are untouched.
- No seed is consumed and no cell is run until a dated grant and a built harness
  exist. A dated grant must name this document and its SHA-256 before the first
  cell.
