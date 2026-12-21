# Regeneration Source: Does Re-Creation Require New Held-Out Evidence? — Pre-Registration and Grant Proposal

**Dated:** 2026-12-21

**Status: PROPOSAL — NOT APPROVED, NOT FROZEN, NOT RUN.** No harness exists for this proposal. No cell has run. No engine file, version, pin or tag is changed. This document grants nothing by itself. It requires the user's separate dated approval, naming this file and its SHA-256, before any harness build or any cell.

**Basis:** the completed durable-removal regeneration block (`docs/CAUSAL-SUFFICIENCY-REGENERATION.md`). All eight gates passed. The block label is `RECREATION_REQUIRED` and the contrast class is `PERSISTS`. The cycle-200 transfer-split log-loss difference (`durable_removal` minus `removal_control`) had mean `0.001571` and 95% bootstrap interval `[0.001453, 0.001688]` with floor `1e-6`; every seed was positive. Target outgoing rows stayed zero through cycles 111–200 in `durable_removal` and returned to `15` by cycle 200 in `removal_control`. The block supports store-time re-creation as necessary for regeneration in the `0.18.0` engine, this world family and this build. The regeneration pre-registration, grant, artifact, parts and page are frozen and are not changed, re-run or re-scored here.

## 1. Why this is the strongest next test

The regeneration block blocked store-time re-creation and showed that prediction stayed worse. It left one part of the mechanism untested: **what new evidence feeds the re-creation.**

In `benchmarks/acquisition_compositional.py`, the held cell's flip-P combination is withheld from the training stream **only during the acquisition phase, cycles 20–109**. From cycle 110 onward, the generated continuation includes those held-cell to flip-P transitions. Both V2 and the regeneration block ran continuation with normal ingestion. At the cycle-110 boundary the target's outgoing edges were removed. During cycles 110–199 the engine then saw new examples of the held-cell to flip-P transitions that the transfer split evaluates.

The regeneration block showed that store-time re-creation is necessary. It did not separate two accounts of why the removed edges came back:

1. **New-evidence account.** Re-creation needs new presentations of the held-cell to flip-P transitions during cycles 110–199. On this account, the V2 `REGENERATED` class is re-learning of the withheld combination, not repair from ordinary repetition of the rest of the world.
2. **Ordinary-repetition account.** Re-creation proceeds from the rest of the continuing stream without new presentations of the withheld combination. On this account, the removed structure is reconstructed by ordinary repeated observation.

These accounts lead to different readings of the completed result. The first says the removal effect is durable until the withheld evidence is shown again. The second says the engine rebuilds the removed relation from ordinary ongoing experience. A masking test separates them directly.

The manipulation is the continuation ingestion schedule. It needs no engine change: the shipped `0.18.0` build can run both schedules, and the existing `MemoryService.remove_outgoing_temporal_edges(target, durable=False)` performs the removal.

## 2. Numbered hypothesis and primary contrast

**H1 — new-evidence hypothesis.** Store-time re-creation in normal continuation depends on new presentations of the held-cell to flip-P transitions during cycles 110–199. If those transitions are withheld again during continuation, the cycle-200 removal effect is larger than under normal continuation.

**Falsifiability.** H1 is supported only if the masking operation occurs as declared and the cycle-200 difference-in-differences contrast between masked and normal continuation is above the floor. H1 is refuted if that contrast is within the floor while the masking operation is live. A failed liveness, manipulation or same-world gate makes the block `VOID`.

**Primary contrast — difference in differences.** The primary contrast compares the removal effect under masked continuation with the removal effect under normal continuation:

`P_s = [LL_removal_masked(s, 200) - LL_no_removal_masked(s, 200)] - [LL_removal_normal(s, 200) - LL_no_removal_normal(s, 200)]`

A positive `P_s` means removal leaves prediction relatively worse when the held-cell to flip-P transitions are withheld during continuation. This tests the new-evidence account while controlling for any main effect of withholding those transitions on prediction.

## 3. Engine build and harness provenance

**Proposed engine build: none. Use the shipped `0.18.0` build.** The engine is `0.18.0` (commit `f6f435df515f550873c9ac9dac38bac66bf4dcce`, engine SHA-256 `430db60b2d82a13f98fe3cf5648638e30aa394a70991c19b927d7f00cf0131c8`). No engine file, version, pin or tag changes. The predictor and removal methods are the shipped methods.

**Harness.** If approved, the planned harness is `benchmarks/causal_sufficiency_regeneration_source.py`. It must be fixed and its SHA-256 recorded before any cell runs. Every part and the artifact must record `harness_sha256`. The harness must write its canonical runner label explicitly and `--check` must fail if the current harness bytes differ from the recorded digest or if the recorded runner is wrong. This is the provenance standard adopted for the completed regeneration block.

## 4. Arms — frozen

All four arms use the same shipped `0.18.0` build, seed, generated world, event order for ingested events, removal boundary and evaluation split.

| arm | procedure at the cycle-110 boundary | continuation, cycles 110–199 |
|---|---|---|
| **no_removal_normal** | Remove nothing. | Ingest every trainable event generated for cycles 110–199. Auxiliary reference. |
| **removal_normal** | Remove the target tag's outgoing temporal edges with `durable=False`. | Ingest every trainable event generated for cycles 110–199. Normal-continuation control. |
| **no_removal_masked** | Remove nothing. | Ingest every trainable event except the held-cell to flip-P events. Auxiliary reference for the schedule's main effect. |
| **removal_masked** | Remove the target tag's outgoing temporal edges with `durable=False`. | Ingest every trainable event except the held-cell to flip-P events. Single-variable treatment arm. |

**Masking rule — frozen.** For cycles 110–199, skip an event when the previous event's cell is the held cell and the current event's cell is the held cell's flip-P cell. This is the same combination the generator withholds during acquisition (cycles 20–109). For event index `i`, the previous state is `cells[i - 1]`; the condition is `cells[i - 1] == world["held_cell"]` and `cells[i] == world["held_cell_flip_p"]`. Events in cycles 0–109 are unchanged in every arm, including the generator's original acquisition mask. Both `removal` arms use `durable=False`, so no tombstone is written and regeneration can occur in the normal control.

The primary contrast is `removal_masked` minus `no_removal_masked`, minus `removal_normal` minus `no_removal_normal`, at cycle 200. `no_removal_normal` and `no_removal_masked` are auxiliary references. They do not enter the primary contrast except through the two removal effects being compared.

## 5. World, target and readout — frozen

- **Generator:** `benchmarks/acquisition_compositional.generate_compositional_world(seed=seed, cycles=200)`, the same compositional world family as V2 and the regeneration block.
- **Formation:** cycles 0–109, unchanged generator mask for the held-cell flip-P events in acquisition. **Removal:** at the cycle-110 boundary. **Continuation:** cycles 110–199. **Evaluation split:** transfer split, cycles 150–199, consecutive event pairs from the same generated world.
- **Target:** the first tag alphabetically of the held cell, selected by world metadata. There is no sham arm; this test compares two continuation schedules for removal of the same target.
- **Organica readout:** `precedes` temporal edges with `min_count=1`, calibrated back-off `alpha = 256.0`, base rates from formation rows (cycles 0–109), scored with `benchmarks.acquisition_baselines.score`, word-level tags, `exclude_self=True`. Lower log loss is better.
- **Bigram baseline:** the tuned bigram is reported descriptively only and is not an endpoint.
- **Residual state:** only the target tag's outgoing temporal rows are deleted. Co-occurrence counts, tag-frequency counts and event rows remain. No tombstones are written in any arm. Every arm has the same residual state.

## 6. Primary seeds and seed axis — frozen

- **Primary seeds:** `20510001`, `20510002`, `20510003`, `20510004`, `20510005` (5 fresh seeds).
- **Determinism replicate:** primary seed `20510001`, run a second time in a separate process in all four arms.
- **Bootstrap seed:** `20510006` (used only for the interval; not a cell).
- **Freshness:** these six integers appear in no pre-existing seed record or artifact in the repository as checked on 2026-12-21. They are disjoint from the regeneration block (`20500101`–`20500106`), V2 (`20350101`–`20350110`) and V1 (`20261100`–`20261104`). If any appears in a new artifact before approval, the block is not run and the seeds are replaced only by a dated amendment before any cell.

## 7. Endpoints — frozen

For arm `a` and seed `s`, let `LL_a(s, t)` be transfer-split log loss of the retained predictor at cycle `t`.

**Primary endpoint:** `late_transfer_split_log_loss_difference_in_differences_cycle_200`

`D_normal(s) = LL_removal_normal(s, 200) - LL_no_removal_normal(s, 200)`

`D_masked(s) = LL_removal_masked(s, 200) - LL_no_removal_masked(s, 200)`

`P_s = D_masked(s) - D_normal(s)`

The primary contrast is the mean of `P_s` over the five primary seeds. Its interval is a 95% percentile bootstrap of the mean over seeds: 10,000 replicates, seed `20510006`. The floor `f` comes from G7.

**Secondary, recorded and not decisive:**

- `LL_a(s, 110)` and `LL_a(s, 200)` for all four arms;
- removal effects `D_normal(s, t)` and `D_masked(s, t)` at cycles 110 and 200;
- schedule main effect `LL_no_removal_masked(s, 200) - LL_no_removal_normal(s, 200)`;
- target outgoing row count before removal, immediately after removal, after every cycle 111–200 and at cycle 200;
- target outgoing rows to tags in the held cell's flip-P cell at cycles 110 and 200, and target outgoing rows to all other tags at the same cycles;
- `edges_removed`, held-cell to flip-P event totals during continuation, ingested counts and skipped counts per arm;
- world observation row counts, total event rows and the bigram baseline log loss;
- replicate differences.

Structural counts are used only in the gates; they are never the primary endpoint.

## 8. Gates — frozen, all nine required

Any failed gate makes the block **`VOID`**. No primary contrast or label is read from a `VOID` block.

| gate | pass condition |
|---|---|
| **G1 `shipped_build_identity`** | Every arm and every seed runs the shipped `0.18.0` build. Every part and artifact records `engine_version = "0.18.0"`, every `engine_sha256` equals the digest derived from the committed `docs/engine_pin.json`, and the memory and sleep classes are the shipped classes. The harness bytes are fixed before any cell; every part and the artifact record the frozen `harness_sha256` and the canonical runner label, and `--check` fails if the current harness bytes or runner label differ. No in-process subclass cell is included. |
| **G2 `removal_fired`** | Read back from the organism's state. For every primary seed, the target has at least one outgoing row before removal. In both `removal_normal` and `removal_masked`, target outgoing rows equal `0` immediately after removal and `edges_removed` equals the pre-removal count. In both no-removal arms, target outgoing rows immediately after the cycle-110 boundary equal the pre-boundary count. |
| **G3 `same_world_and_pre_continuation`** | Within each seed, all four arms have the same world digest, target tag, target cell, held cell, vocabulary and world config. All four arms have equal target outgoing rows before removal. The removal arms have equal cycle-110 transfer log loss after removal, and the two no-removal arms have equal cycle-110 transfer log loss, in the recorded six-decimal value (absolute difference `0.0`). Up to cycle 110 all four arms have equal world observation row counts (`event_type='observe'`, `source='env'`). Within each continuation schedule, the removal and no-removal arms have equal world observation row counts. |
| **G4 `masking_fired`** | For every primary seed, the generated continuation cycles 110–199 contain at least one held-cell to flip-P event. Each normal-continuation arm ingests at least one such event. Each masked-continuation arm ingests zero such events and skips at least one. The skipped events are exactly the held-cell to flip-P events in cycles 110–199. |
| **G5 `initial_effect_present`** | In `removal_normal`, the mean cycle-110 removal effect over the five primary seeds, `mean_s(LL_removal_normal(s,110) - LL_no_removal_normal(s,110))`, is greater than the floor `f` from G7, and at least 4 of 5 seeds have a positive cycle-110 removal effect. The masked schedule has the same cycle-110 history and removal by G3. |
| **G6 `normal_regeneration_live`** | In `removal_normal`, target outgoing rows at cycle 200 are at least `1` for every primary seed, and `mean_s D_normal(s, 200)` is less than `0.5 × mean_s D_normal(s, 110)`. This confirms that the same-build normal continuation regenerates the removed structure and that there is a recovery effect to explain. |
| **G7 `floor_measurable`** | A second-process replicate of primary seed `20510001` exists in all four arms. The floor is `f = max(1e-6, L)`, where `L` is the largest absolute replicate difference across all arm cycle-110 and cycle-200 transfer log losses and the derived `D_normal(s, 200)`, `D_masked(s, 200)` and `P_s`. |
| **G8 `endpoint_is_the_claim`** | The scored primary quantity is `late_transfer_split_log_loss_difference_in_differences_cycle_200` at primary cycle `200`; the plotted/paired contrast is based only on transfer-split log loss; no structural metric enters the primary contrast. The artifact records the endpoint name and primary cycle. |
| **G9 `seed_axis_live`** | All five primary seeds are present and produce at least two distinct world digests, at least two distinct `no_removal_normal` cycle-200 log losses, and at least two distinct cycle-110 removal effects `D_normal(s, 110)`. |

## 9. Decision classes and outcome mapping — frozen

With `[lo, hi]` the 95% bootstrap interval of the mean `P_s`, and `f` from G7:

| condition | contrast class | block label |
|---|---|---|
| any gate fails | — | **`VOID`** |
| `lo > f` | `MASKING_INCREASES_EFFECT` | **`NEW_EVIDENCE_REQUIRED`** |
| `hi < -f` | `MASKING_REDUCES_EFFECT` | **`NEW_EVIDENCE_OPPOSED`** |
| `lo >= -f` and `hi <= f` | `NO_DIFFERENCE` | **`ORDINARY_REPETITION_SUFFICIENT`** |
| anything else | `UNRESOLVED` | **`INCONCLUSIVE`** |

**Readings fixed before any cell:**

- **`NEW_EVIDENCE_REQUIRED`** — withholding the held-cell to flip-P transitions during continuation keeps the removal effect larger than under normal continuation beyond the floor. In this engine, world family and build, regeneration of the removed target edges requires new presentations of those withheld transitions. The V2 `REGENERATED` class is explained by new learning and is not evidence for self-repair from ordinary repetition.
- **`ORDINARY_REPETITION_SUFFICIENT`** — the contrast is within the floor while masking was live. Regeneration occurs without new presentations of the held-cell to flip-P transitions during continuation. The completed regeneration is not explained by re-exposure of the withheld combination alone.
- **`NEW_EVIDENCE_OPPOSED`** — withholding the transitions reduces the removal effect beyond the floor. The sign is not predicted and must be investigated by a new pre-registration.
- **`INCONCLUSIVE`** — the interval overlaps both the floor and effect region. No decision; the remedy is a new pre-registration, not a re-reading of this block.
- **`VOID`** — the block measured nothing admissible. No inference is drawn from any arm.

No capability, transfer, retention or general engine claim follows from any label.

## 10. Approval, grant scope and protections

**Approval required.** This is a proposal. No harness, seed, arm, cell, artifact, part or page is created by this document. Before any harness build or cell execution, the user must record a dated approval that names this file and its SHA-256.

**If approved, this grant authorises only:** (a) building and testing `benchmarks/causal_sufficiency_regeneration_source.py`; (b) the four-arm block on the five primary seeds `20510001`–`20510005` plus the second-process replicate of `20510001`; and (c) the endpoints, gates, floor, bootstrap and decision mapping fixed in §§6–9.

**This grant does not authorise:**

- any engine change, version bump, pin change, tag or promotion;
- any change to the V1 or V2 frozen pre-registration, grant, artifact, parts, page or blocker, or any V1 or V2 re-run, re-score or reuse of cells;
- any change to the regeneration pre-registration, grant, artifact, parts or page, or any re-run, re-score or reuse of its cells;
- any other seed, arm, cycle count, removal point, endpoint, gate, threshold, contrast or post-hoc re-reading;
- any capability, transfer, retention or general engine claim.

**Stop condition.** One mechanism, one shipped build, one block of 20 primary cells plus 4 replicate cells (4 arms × 5 seeds, plus 4 replicate cells for seed `20510001`). The record may be corrected if found wrong; it may not grow into a second mechanism, a second endpoint or an additional block without a new pre-registration and a new approval.

## 11. Limits and what this does not establish

- **One world family, one build, five primary seeds.** The seeds vary the world's tag mapping and held cell, not the world family. The block measures the compositional world on `0.18.0` only.
- **Masking is an ingestion schedule, not an engine rule.** The harness applies the schedule; the engine is unchanged. A positive result is about the input needed for store-time re-creation in this engine and world, not about a new cognitive mechanism.
- **The mask covers only held-cell to flip-P transitions.** Other events and other routes into the lookback window remain. A null result does not show that no new presentation matters; it shows that this specific presentation is not required for regeneration in this design.
- **Residual state is unchanged from the regeneration block.** Only target outgoing temporal rows are deleted; co-occurrence counts, tag-frequency counts and event rows remain.
- **One removal point and one horizon.** Removal happens once, at the cycle-110 boundary, and the primary endpoint is at cycle 200.
- **No capability, transfer, retention or general engine claim follows.** The block asks how the removed structure comes back, not whether that recovery improves any task or should be adopted.
