# Regeneration Evidence Dose: Is One New Presentation Enough to Restore Re-Creation? — Pre-Registration and Grant Proposal

**Dated:** 2026-12-21

**Status: PROPOSAL — NOT APPROVED, NOT FROZEN, NOT RUN.** No harness exists for this proposal. No cell has run. No engine file, version, pin or tag is changed. This document grants nothing by itself. It requires the user's separate dated approval, naming this file and its SHA-256, before any harness build or any cell.

**Basis:** the completed regeneration-source block (`docs/CAUSAL-SUFFICIENCY-REGENERATION-SOURCE.md`). All nine gates passed. The block label is `NEW_EVIDENCE_REQUIRED` and the contrast class is `MASKING_INCREASES_EFFECT`. The cycle-200 transfer-split log-loss difference in differences had values `[0.001750, 0.001454, 0.001321, 0.001274, 0.001943]`, mean `0.001548`, and 95% bootstrap interval `[0.001329, 0.001780]` with floor `1e-6`. Under normal continuation the cycle-200 removal effect was `0.0` in every seed. Under masked continuation the removal effect was larger in every seed, while the target's outgoing row count still returned to `14`–`15`. Masking skipped `102`–`122` held-cell to flip-P events per seed. The block supports the new-evidence account for predictive recovery, but it leaves the amount of new evidence untested. The regeneration-source pre-registration, grant, harness, artifact, parts and page are frozen and are not changed, re-run or re-scored here.

## 1. Why this is the strongest next test

The regeneration-source block compared two extremes: it skipped every held-cell to flip-P event in cycles 110–199 (`masked`) or ingested every one (`normal`). Normal continuation restored the removed target's cycle-200 prediction to the no-removal level exactly (`mean D_normal(s, 200) = 0.0`). Masked continuation left a positive removal deficit (`mean D_masked(s, 200) = 0.001548`). The block also showed a separation between structure and prediction: under masking, the target's outgoing row count returned to `14`–`15` by cycle 200, but prediction stayed worse.

The next question is **how much new evidence is needed for the predictive repair.** The completed result leaves two accounts open:

1. **Single-cue account.** One new presentation of the held-cell to flip-P transition is enough to restore store-time re-creation of the removed relation to the normal-continuation level. On this account, regeneration has a threshold or switch character: the first matching event re-opens the route, and later events add little or nothing.
2. **Repeated-evidence account.** Predictive repair scales with repeated presentations. One event adds too little evidence, and the cycle-200 removal effect stays worse than under normal continuation. On this account, the requirement measured by the previous block is graded evidence, not a single cue.

These accounts lead to different mechanism readings. The first says the engine re-enters a re-creation route from one matched example. The second says re-creation of predictive strength needs repeated matched examples. The completed result also makes the contrast sharp: the question is about recovery of prediction, because the row topology already returns under masking.

The manipulation is the continuation ingestion schedule. It needs no engine change: the shipped `0.18.0` build can run all schedules, and the existing `MemoryService.remove_outgoing_temporal_edges(target, durable=False)` performs the removal.

## 2. Numbered hypothesis and primary contrast

**H1 — single-presentation sufficiency hypothesis.** One new presentation of the held-cell to flip-P transition during cycles 110–199 is sufficient to restore the cycle-200 removal effect in `removal_single` to the level in `removal_normal`.

**Falsifiability.** H1 is supported only if the masking and exposure gates are live, the masked deficit is present, and the cycle-200 difference-in-differences contrast between `single` and `normal` continuation is within the floor. H1 is refuted if that contrast is above the floor, which means one presentation is insufficient, or below the negative floor, which means one presentation moves the removal effect below the normal level. A failed liveness, manipulation, deficit or same-world gate makes the block `VOID`.

**Primary contrast — difference in differences.** Let `LL_a(s, t)` be the transfer-split log loss for arm `a` and seed `s` at cycle `t`. Define the cycle-200 removal effect for each exposure schedule:

`D_none(s) = LL_removal_none(s, 200) - LL_no_removal_none(s, 200)`

`D_single(s) = LL_removal_single(s, 200) - LL_no_removal_single(s, 200)`

`D_normal(s) = LL_removal_normal(s, 200) - LL_no_removal_normal(s, 200)`

`P_s = D_single(s) - D_normal(s)`

A positive `P_s` means one presentation leaves removal prediction worse than normal continuation. A `P_s` within the floor means one presentation matches normal continuation. A negative `P_s` beyond the floor means one presentation makes prediction better than normal continuation. The contrast controls for any main effect of the continuation schedule through the paired no-removal arms.

## 3. Engine build and harness provenance

**Proposed engine build: none. Use the shipped `0.18.0` build.** The engine is `0.18.0` (commit `f6f435df515f550873c9ac9dac38bac66bf4dcce`, engine SHA-256 `430db60b2d82a13f98fe3cf5648638e30aa394a70991c19b927d7f00cf0131c8`). No engine file, version, pin or tag changes. The predictor and removal methods are the shipped methods.

**Harness.** If approved, the planned harness is `benchmarks/causal_sufficiency_regeneration_dose.py`. It must be fixed and its SHA-256 recorded before any cell runs. Every part and the artifact must record `harness_sha256`. The harness must write its canonical runner label `benchmarks.causal_sufficiency_regeneration_dose` explicitly, and `--check` must fail if the current harness bytes differ from the recorded digest or if the recorded runner is wrong. No in-process subclass cell is included.

## 4. Arms — frozen

All six arms use the same shipped `0.18.0` build, seed, generated world, event order for ingested events, removal boundary and evaluation split.

| arm | procedure at the cycle-110 boundary | continuation, cycles 110–199 |
|---|---|---|
| **no_removal_none** | Remove nothing. | Ingest every trainable event except the held-cell to flip-P events. Auxiliary reference for the zero-exposure schedule. |
| **removal_none** | Remove the target tag's outgoing temporal edges with `durable=False`. | Ingest every trainable event except the held-cell to flip-P events. Zero-exposure removal arm. |
| **no_removal_single** | Remove nothing. | Ingest every trainable event except that exactly the first generated held-cell to flip-P event in cycles 110–199 is ingested and every later such event is skipped. Auxiliary reference for the single-exposure schedule. |
| **removal_single** | Remove the target tag's outgoing temporal edges with `durable=False`. | Ingest exactly the first generated held-cell to flip-P event in cycles 110–199 and skip every later such event. Single-exposure treatment arm. |
| **no_removal_normal** | Remove nothing. | Ingest every trainable event generated for cycles 110–199. Auxiliary reference for the full schedule. |
| **removal_normal** | Remove the target tag's outgoing temporal edges with `durable=False`. | Ingest every trainable event generated for cycles 110–199. Normal-continuation reference. |

**Exposure rule — frozen.** For cycles 110–199, a held-cell to flip-P event is an event where the previous event's cell is the held cell and the current event's cell is the held cell's flip-P cell. For event index `i`, the previous state is `cells[i - 1]`; the condition is `cells[i - 1] == world["held_cell"]` and `cells[i] == world["held_cell_flip_p"]`.

- In `none` arms, skip every held-cell to flip-P event in cycles 110–199.
- In `single` arms, ingest exactly the first generated held-cell to flip-P event in cycles 110–199, in generated event index order, and skip every later held-cell to flip-P event in cycles 110–199.
- In `normal` arms, ingest every trainable held-cell to flip-P event in cycles 110–199.
- In every arm, ingest all other trainable events in cycles 110–199 and leave cycles 0–109 unchanged, including the generator's original acquisition mask.

The first held-cell to flip-P event is fixed by the generated world, not by its tags or by any outcome. Every part records its event index, cycle and event text. All removal arms use `durable=False`, so no tombstone is written and regeneration can occur in the normal reference. All six arms share the same target tag and the same residual state.

## 5. World, target and readout — frozen

- **Generator:** `benchmarks/acquisition_compositional.generate_compositional_world(seed=seed, cycles=200)`, the same compositional world family as V2, the regeneration block and the regeneration-source block.
- **Formation:** cycles 0–109, unchanged generator mask for the held-cell flip-P events in acquisition. **Removal:** at the cycle-110 boundary. **Continuation:** cycles 110–199. **Evaluation split:** transfer split, cycles 150–199, consecutive event pairs from the same generated world.
- **Target:** the first tag alphabetically of the held cell, selected by world metadata. There is no sham arm; this test compares exposure schedules for removal of the same target.
- **Organica readout:** `precedes` temporal edges with `min_count=1`, calibrated back-off `alpha = 256.0`, base rates from formation rows (cycles 0–109), scored with `benchmarks.acquisition_baselines.score`, word-level tags, `exclude_self=True`. Lower log loss is better.
- **Bigram baseline:** the tuned bigram is reported descriptively only and is not an endpoint.
- **Residual state:** only the target tag's outgoing temporal rows are deleted. Co-occurrence counts, tag-frequency counts and event rows remain. No tombstones are written in any arm. Every arm has the same residual state.

## 6. Primary seeds and seed axis — frozen

- **Primary seeds:** `20520001`, `20520002`, `20520003`, `20520004`, `20520005` (5 fresh seeds).
- **Determinism replicate:** primary seed `20520001`, run a second time in a separate process in all six arms.
- **Bootstrap seed:** `20520006` (used only for the interval; not a cell).
- **Freshness:** these six integers appear in no pre-existing seed record or artifact in the repository as checked on 2026-12-21. They are disjoint from the regeneration-source block (`20510001`–`20510006`), the regeneration block (`20500101`–`20500106`), V2 (`20350101`–`20350110`) and V1 (`20261100`–`20261104`). If any appears in a new artifact before approval, the block is not run and the seeds are replaced only by a dated amendment before any cell.

## 7. Endpoints — frozen

For arm `a` and seed `s`, let `LL_a(s, t)` be transfer-split log loss of the retained predictor at cycle `t`.

**Primary endpoint:** `late_transfer_split_log_loss_single_minus_normal_removal_effect_cycle_200`

`D_none(s) = LL_removal_none(s, 200) - LL_no_removal_none(s, 200)`

`D_single(s) = LL_removal_single(s, 200) - LL_no_removal_single(s, 200)`

`D_normal(s) = LL_removal_normal(s, 200) - LL_no_removal_normal(s, 200)`

`P_s = D_single(s) - D_normal(s)`

The primary contrast is the mean of `P_s` over the five primary seeds. Its interval is a 95% percentile bootstrap of the mean over seeds: 10,000 replicates, seed `20520006`. The floor `f` comes from G8.

**Secondary, recorded and not decisive:**

- `LL_a(s, 110)` and `LL_a(s, 200)` for all six arms;
- removal effects `D_none(s, t)`, `D_single(s, t)` and `D_normal(s, t)` at cycles 110 and 200;
- masked deficit `D_none(s, 200) - D_normal(s, 200)` and single residual `D_single(s, 200) - D_normal(s, 200)` for each seed;
- schedule main effects at cycle 200: `LL_no_removal_none - LL_no_removal_normal`, `LL_no_removal_single - LL_no_removal_none` and `LL_no_removal_single - LL_no_removal_normal`;
- target outgoing row count before removal, immediately after removal, after every cycle 111–200 and at cycle 200;
- target outgoing rows to tags in the held cell's flip-P cell at cycles 110 and 200, and target outgoing rows to all other tags at the same cycles;
- sum of `precedes.count` over the target's outgoing rows, and sum restricted to tags in the held cell's flip-P cell, at cycles 110 and 200;
- `edges_removed`, held-cell to flip-P event totals during continuation, ingested counts and skipped counts per arm, and for each `single` arm the ingested event index, cycle and event text;
- world observation row counts, total event rows and the bigram baseline log loss;
- replicate differences.

Structural counts are used only in the gates and secondary record; they are never the primary endpoint.

## 8. Gates — frozen, all ten required

Any failed gate makes the block **`VOID`**. No primary contrast or label is read from a `VOID` block.

| gate | pass condition |
|---|---|
| **G1 `shipped_build_identity`** | Every arm and every seed runs the shipped `0.18.0` build. Every part and artifact records `engine_version = "0.18.0"`, every `engine_sha256` equals the digest derived from the committed `docs/engine_pin.json`, and the memory and sleep classes are the shipped classes. The harness bytes are fixed before any cell; every part and the artifact record the frozen `harness_sha256` and the canonical runner label, and `--check` fails if the current harness bytes or runner label differ. No in-process subclass cell is included. |
| **G2 `removal_fired`** | Read back from the organism's state. For every primary seed, the target has at least one outgoing row before removal. In all three removal arms, target outgoing rows equal `0` immediately after removal and `edges_removed` equals the pre-removal count. In all three no-removal arms, target outgoing rows immediately after the cycle-110 boundary equal the pre-boundary count. |
| **G3 `same_world_and_pre_continuation`** | Within each seed, all six arms have the same world digest, target tag, target cell, held cell, held flip-P cell, vocabulary and world config. All six arms have equal target outgoing rows before removal. The three removal arms have equal cycle-110 transfer log loss after removal, and the three no-removal arms have equal cycle-110 transfer log loss, in the recorded six-decimal value (absolute difference `0.0`). Up to cycle 110 all six arms have equal world observation row counts (`event_type='observe'`, `source='env'`). Within each exposure schedule, the removal and no-removal arms have equal world observation row counts. |
| **G4 `exposure_schedule_fired`** | For every primary seed, the generated continuation cycles 110–199 contain at least one held-cell to flip-P event. Let that count be `N`. Each `normal` arm ingests all `N` such events and skips `0`. Each `none` arm ingests `0` and skips `N`. Each `single` arm ingests exactly `1` and skips `N - 1`. The ingested event in both `single` arms is the same event: the first generated held-cell to flip-P event in cycles 110–199 in generated event index order. The skipped events are exactly the remaining held-cell to flip-P events in cycles 110–199. |
| **G5 `initial_effect_present`** | In `removal_normal`, the mean cycle-110 removal effect over the five primary seeds, `mean_s(LL_removal_normal(s,110) - LL_no_removal_normal(s,110))`, is greater than the floor `f` from G8, and at least 4 of 5 seeds have a positive cycle-110 removal effect. The other removal schedules have the same cycle-110 history and removal by G3. |
| **G6 `normal_regeneration_live`** | In `removal_normal`, target outgoing rows at cycle 200 are at least `1` for every primary seed, and `mean_s D_normal(s, 200)` is less than `0.5 × mean_s D_normal(s, 110)`. This confirms that the same-build normal continuation regenerates the removed structure and that there is a recovery effect to explain. |
| **G7 `masked_deficit_present`** | For the fresh primary seeds, `mean_s(D_none(s, 200) - D_normal(s, 200))` is greater than the floor `f` from G8, and at least 4 of 5 seeds have a positive deficit. This confirms that the masked deficit reported by the regeneration-source block is present on these seeds, so the sufficiency contrast is not vacuous. |
| **G8 `floor_measurable`** | A second-process replicate of primary seed `20520001` exists in all six arms. The floor is `f = max(1e-6, L)`, where `L` is the largest absolute replicate difference across all arm cycle-110 and cycle-200 transfer log losses and the derived `D_none(s, 200)`, `D_single(s, 200)`, `D_normal(s, 200)` and `P_s`. |
| **G9 `endpoint_is_the_claim`** | The scored primary quantity is `late_transfer_split_log_loss_single_minus_normal_removal_effect_cycle_200` at primary cycle `200`; the plotted/paired contrast is based only on transfer-split log loss; no structural metric enters the primary contrast. The artifact records the endpoint name and primary cycle. |
| **G10 `seed_axis_live`** | All five primary seeds are present and produce at least two distinct world digests, at least two distinct `no_removal_normal` cycle-200 log losses, and at least two distinct cycle-110 removal effects `D_normal(s, 110)`. |

## 9. Decision classes and outcome mapping — frozen

With `[lo, hi]` the 95% bootstrap interval of the mean `P_s`, and `f` from G8:

| condition | contrast class | block label |
|---|---|---|
| any gate fails | — | **`VOID`** |
| `lo > f` | `REPETITION_REQUIRED` | **`SINGLE_PRESENTATION_INSUFFICIENT`** |
| `lo >= -f` and `hi <= f` | `SINGLE_EVENT_SUFFICIENT` | **`SINGLE_PRESENTATION_SUFFICIENT`** |
| `hi < -f` | `SINGLE_EVENT_OPPOSED` | **`SINGLE_PRESENTATION_OPPOSED`** |
| anything else | `UNRESOLVED` | **`INCONCLUSIVE`** |

**Readings fixed before any cell:**

- **`SINGLE_PRESENTATION_INSUFFICIENT`** — one new presentation leaves the cycle-200 removal effect larger than normal continuation beyond the floor while the masked deficit is live. Under this build and masking rule, one matched event is not enough; predictive repair needs repeated presentations. This does not locate the number of presentations required.
- **`SINGLE_PRESENTATION_SUFFICIENT`** — the `single` versus `normal` contrast is within the floor while the masked deficit is live. One new presentation restores the cycle-200 removal effect to the normal-continuation level. This supports a single-cue threshold account for predictive re-creation under this masking rule. It does not show that any single event works, that timing is irrelevant, or that one event is necessary at other horizons.
- **`SINGLE_PRESENTATION_OPPOSED`** — one new presentation makes the cycle-200 removal effect smaller than normal continuation beyond the floor. The sign is not predicted and must be investigated by a new pre-registration.
- **`INCONCLUSIVE`** — the interval overlaps both the floor and effect region. No decision; the remedy is a new pre-registration, not a re-reading of this block.
- **`VOID`** — the block measured nothing admissible. No inference is drawn from any arm.

No capability, transfer, retention or general engine claim follows from any label.

## 10. Approval, grant scope and protections

**Approval required.** This is a proposal. No harness, seed, arm, cell, artifact, part or page is created by this document. Before any harness build or cell execution, the user must record a dated approval that names this file and its SHA-256.

**If approved, this grant authorises only:** (a) building and testing `benchmarks/causal_sufficiency_regeneration_dose.py`; (b) the six-arm block on the five primary seeds `20520001`–`20520005` plus the second-process replicate of `20520001`; and (c) the endpoints, gates, floor, bootstrap and decision mapping fixed in §§6–9.

**This grant does not authorise:**

- any engine change, version bump, pin change, tag or promotion;
- any change to the V1 or V2 frozen pre-registration, grant, artifact, parts, page or blocker, or any V1 or V2 re-run, re-score or reuse of cells;
- any change to the regeneration pre-registration, grant, artifact, parts or page, or any re-run, re-score or reuse of its cells;
- any change to the regeneration-source pre-registration, grant, harness, artifact, parts or page, or any re-run, re-score or reuse of its cells;
- any other seed, arm, cycle count, removal point, endpoint, gate, threshold, contrast or post-hoc re-reading;
- any capability, transfer, retention or general engine claim.

**Stop condition.** One mechanism, one shipped build, one block of 30 primary cells plus 6 replicate cells (6 arms × 5 seeds, plus 6 replicate cells for seed `20520001`). The record may be corrected if found wrong; it may not grow into a second mechanism, a second endpoint or an additional block without a new pre-registration and a new approval.

## 11. Limits and what this does not establish

- **One world family, one build, five primary seeds.** The seeds vary the world's tag mapping and held cell, not the world family. The block measures the compositional world on `0.18.0` only.
- **One exposure timing rule.** The single presentation is the first generated held-cell to flip-P event in cycles 110–199. The block does not measure other timings, and it does not separate the amount from the timing of the first exposure.
- **One exposure amount.** The block compares zero, one and all held-cell to flip-P events. It does not locate a full dose-response curve or the exact number of presentations required when one is insufficient.
- **Masking is an ingestion schedule, not an engine rule.** The harness applies the schedule; the engine is unchanged. Other events and other routes into the lookback window remain. The block tests the held-cell to flip-P presentation in this design.
- **Topology is not the endpoint.** The prior block found that target outgoing rows return to `14`–`15` under masking while prediction stays worse. This block tests predictive recovery; it does not test whether edge rows exist.
- **Residual state is unchanged from the regeneration and regeneration-source blocks.** Only target outgoing temporal rows are deleted; co-occurrence counts, tag-frequency counts and event rows remain.
- **One removal point and one horizon.** Removal happens once, at the cycle-110 boundary, and the primary endpoint is at cycle 200.
- **No capability, transfer, retention or general engine claim follows.** The block asks how much new evidence restores the removed relation, not whether that recovery improves any task or should be adopted.
