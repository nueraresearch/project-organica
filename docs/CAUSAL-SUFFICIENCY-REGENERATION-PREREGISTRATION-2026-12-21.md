# Durable Removal of Temporal Edges — Pre-Registration and Grant Proposal

**Dated:** 2026-12-21

**Status: PROPOSAL — NOT APPROVED, NOT FROZEN, NOT RUN.** No cell has run and no `0.18.0` build exists. This document is a pre-registration-and-grant proposal only. It requires the user's separate dated approval, naming this file and its SHA-256, before any build change or any cell is executed. It grants nothing by itself.

**Basis:** the completed V2 subject-side block (`docs/CAUSAL-SUFFICIENCY-SUBJECT-SIDE-V2.md`): all gates G0–G7 passed; cycle-110 contrast C mean `0.000724`, 95% percentile bootstrap interval `[0.000311, 0.001112]`, floor `1e-6`, block label `SUBJECT_SIDE_SUFFICIENT`; time-course class `REGENERATED` with mean causal delta `0.001315` at cycle 110 and `0.0` at cycle 200. V2 is frozen and is not changed or re-run here.

## 1. Why this is the strongest next test

V2 shows an immediate causal effect at cycle 110 that is absent at cycle 200. In the frozen engine, `MemoryService._record_temporal_edges` runs on every non-sleep event and adds counts to `precedes` from tags in the previous three stored non-sleep events to tags in the new event. `decay_temporal_edges` can lower existing counts but cannot recreate a deleted row. The V2 readout uses the `precedes` rows and formation-row base rates. Therefore the direct regeneration channel is store-time re-creation of the removed outgoing edges from new world observation events during cycles 110–199. Blocking exactly that re-creation is a one-variable, falsifiable engine test: if removed edges remain absent and the cycle-200 prediction is worse than in the same-build removal control, store-time re-creation is necessary for regeneration. If the cycle-200 prediction difference is zero or reversed while the edges remain absent, the hypothesis fails and another channel must be tested in a new pre-registration.

## 2. Numbered hypothesis and single manipulated variable

**H1 — durable-removal hypothesis.** Continuation regenerates the removed target outgoing temporal structure by store-time re-creation from new world observation rows. If removal of the target tag's outgoing temporal edges leaves a durable tombstone that prevents `_record_temporal_edges` from re-adding those exact `(tag_from, tag_to)` pairs, then the target's outgoing row count remains zero through cycle 200 and the cycle-200 held-out prediction stays worse than in the same-build removal control without a tombstone.

**Falsifiability.** H1 is supported only if the tombstone is live (target outgoing rows stay zero through cycle 200 in the treatment arm) and the cycle-200 held-out log-loss contrast between treatment and same-build control is above the floor. It is refuted if the tombstone is live but the cycle-200 contrast is within the floor or has the opposite sign. A failed liveness or manipulation gate makes the block `VOID`.

**Single manipulated variable.** The only variable is `durable` on the single cycle-110 removal call:

- `durable=True` (treatment): delete the target tag's outgoing `precedes` rows and record the deleted `(tag_from, tag_to)` pairs in a tombstone table; later `_record_temporal_edges` calls skip those pairs.
- `durable=False` (same-build control): delete the same rows and record no tombstones; this is the V2 raw-deletion behavior.

Every other setting is held fixed: temporal decay `0.95`, source-frequency decay `0.95`, thresholds, caps, retention policy, sleep rules, world, ingestion order, target rule and evaluation split. Co-occurrence counts, tag-frequency counts and event rows are retained in every arm. The tombstone stores pair keys only; it carries no counts and is not read by the predictor. It blocks re-creation of the removed pairs.

## 3. Versioned engine build and shipped-build reproduction requirement

**Proposed versioned engine build: `0.18.0`.** It is not implemented or released by this document. If approved, the build adds exactly one rule to `MemoryService` (durable removal), implemented in two tied parts:

1. a removal method `remove_outgoing_temporal_edges(tag_from, durable)` that deletes `precedes` rows for `tag_from` and, only when `durable=True`, records the deleted `(tag_from, tag_to)` pairs in a `temporal_tombstones` table;
2. filtering in `_record_temporal_edges` that skips any edge key present in `temporal_tombstones`.

When the removal method is not used, the tombstone table is empty and observable behavior is unchanged from the current shipped build. The build must carry the normal version record: bump `organica/__init__.py`, `pyproject.toml` and `CITATION.cff` to `0.18.0`; add a `CHANGELOG.md` entry; regenerate `docs/engine_pin.json` over all 14 engine modules; and pass `python -m benchmarks.engine_pin --check`, `tests/test_engine_pin.py` and `tests/test_v1_freeze.py`. No frozen engine file is changed by this proposal.

**Shipped-build reproduction requirement.** The verdict of this protocol is read only from cells run end to end on the shipped, pinned `0.18.0` build. Every primary cell must import that build and its artifact stamp must record `engine_version = "0.18.0"` with the same `engine_sha256` as the digest derived from the committed `docs/engine_pin.json`. A benchmark-only subclass or an in-process direction on the current build is not a shipped-build reproduction and cannot produce a label or a claim. If an exploratory direction is run first under separate approval, it has its own seeds and remains a direction only; the hypothesis claim requires this shipped-build block.

## 4. Arms — frozen

All three arms use the same shipped `0.18.0` build, same seed, same world, same ingestion order and same evaluation split.

| arm | procedure at the cycle-110 boundary |
|---|---|
| **no_removal** | Train 200 cycles. Remove nothing at cycle 110. Auxiliary reference for the early effect and descriptive causal deltas. |
| **removal_control** | Train 110 cycles. Remove the target tag's outgoing temporal edges with `durable=False`. Continue cycles 110–199 with normal ingestion and consolidation. This is the same-build control. |
| **durable_removal** | Train 110 cycles. Remove the target tag's outgoing temporal edges with `durable=True`. Continue cycles 110–199 with normal ingestion and consolidation. This is the single-variable treatment arm. |

The primary contrast is `durable_removal` minus `removal_control` at cycle 200. The `no_removal` arm is not a second treatment arm and does not enter the primary contrast.

## 5. World, target and readout — frozen

- **Generator:** `benchmarks/acquisition_compositional.generate_compositional_world(seed=seed, cycles=200)`, the same compositional world family as V2.
- **Formation:** cycles 0–109. **Removal:** at the cycle-110 boundary. **Continuation:** cycles 110–199, normal ingestion and consolidation. **Evaluation split:** transfer split, cycles 150–199, consecutive event pairs from the same world.
- **Target:** the first tag alphabetically of the held cell, selected by world metadata. There is no sham arm here because this test compares two durability levels of the same target removal; V2 already established that target removal differs from sham removal.
- **Organica readout:** `precedes` temporal edges with `min_count=1`, calibrated back-off `alpha = 256.0`, base rates from formation rows (cycles 0–109), scored with `benchmarks.acquisition_baselines.score`, word-level tags, `exclude_self=True`. Lower log loss is better.
- **Bigram baseline:** the tuned bigram is reported descriptively only and is not an endpoint.
- **Residual state:** only the target tag's outgoing temporal rows are deleted. Co-occurrence counts, tag-frequency counts and event rows remain. In `durable_removal`, the tombstone table also holds the removed pair keys.

## 6. Primary seeds and seed axis — frozen

- **Primary seeds:** `20500101`, `20500102`, `20500103`, `20500104`, `20500105` (5 fresh seeds).
- **Determinism replicate:** primary seed `20500101`, run a second time in a separate process in all three arms.
- **Bootstrap seed:** `20500106` (used only for the interval; not a cell).
- **Freshness:** these seven integers appear in no pre-existing seed record or artifact in the repository as checked on 2026-12-21; they are disjoint from V1 (`20261100`–`20261104`) and V2 (`20350101`–`20350110`). If any appears in a new artifact before approval, the block is not run and the seeds are replaced only by a dated amendment before any cell.

## 7. Endpoints — frozen

For arm `a` and seed `s`, let `LL_a(s, t)` be transfer-split log loss of the retained predictor at cycle `t`.

**Primary endpoint:** `late_transfer_split_log_loss_difference_cycle_200`

`P_s = LL_durable_removal(s, 200) - LL_removal_control(s, 200)`

A positive `P_s` means durable removal leaves held-out prediction worse at cycle 200 than same-build removal without tombstones. The primary contrast is the mean of `P_s` over the five primary seeds. Its interval is a 95% percentile bootstrap of the mean over seeds: 10,000 replicates, seed `20500106`. The floor `f` comes from G6.

**Secondary, recorded and not decisive:**

- `LL_a(s, 110)` and `LL_a(s, 200)` for all three arms;
- early causal deltas `LL_removal_control(s, 110) - LL_no_removal(s, 110)` and `LL_durable_removal(s, 110) - LL_no_removal(s, 110)`;
- late causal deltas `LL_removal_control(s, 200) - LL_no_removal(s, 200)` and `LL_durable_removal(s, 200) - LL_no_removal(s, 200)`;
- target outgoing row count before removal, immediately after removal, after every cycle 111–200 and at cycle 200;
- `edges_removed`, tombstone row count, world observation row counts and total event rows;
- replicate differences and the bigram baseline log loss.

Structural counts are used only in the gates; they are never the primary endpoint.

## 8. Gates — frozen, all eight required

Any failed gate makes the block **`VOID`**. No primary contrast or label is read from a `VOID` block.

| gate | pass condition |
|---|---|
| **G1 `shipped_build_identity`** | Every arm and every seed runs the shipped `0.18.0` build. Every part and artifact records `engine_version = "0.18.0"`, and every `engine_sha256` equals the digest derived from the committed `docs/engine_pin.json`. No current-build cell and no in-process subclass cell is included. |
| **G2 `removal_fired`** | Read back from the organism's state. For every primary seed, the target has at least one outgoing row before removal. In both `removal_control` and `durable_removal`, target outgoing rows equal `0` immediately after removal, and `edges_removed` equals the pre-removal count. In `no_removal`, target outgoing rows immediately after the cycle-110 boundary equal the pre-boundary count. |
| **G3 `same_build_single_variable`** | Within each seed, all three arms have the same `event_type='observe', source='env'` row count, the same target tag and cell, and the same world metadata. `removal_control` and `durable_removal` have equal cycle-110 transfer log loss in the recorded six-decimal value (absolute difference `0.0`), so the tombstone cannot affect prediction before continuation. |
| **G4 `initial_effect_present`** | In `removal_control`, the mean cycle-110 causal delta over the five primary seeds, `mean_s(LL_removal_control(s,110) - LL_no_removal(s,110))`, is greater than the floor `f` from G6, and at least 4 of 5 seeds have a positive cycle-110 causal delta. |
| **G5 `tombstone_live`** | In `durable_removal`, target outgoing rows equal `0` at every cycle from 111 through 200 (read after each cycle's sleep report) and at cycle 200, and tombstone rows equal `edges_removed`. In `removal_control`, target outgoing rows at cycle 200 are at least `1`, so regeneration occurs in the same-build control. |
| **G6 `floor_measurable`** | A second-process replicate of primary seed `20500101` exists in all three arms. The floor is `f = max(1e-6, L)`, where `L` is the largest absolute replicate difference across all arm cycle-110 and cycle-200 transfer log losses and the derived primary contrast. |
| **G7 `endpoint_is_the_claim`** | The scored primary quantity is `late_transfer_split_log_loss_difference_cycle_200` at primary cycle `200`; the plotted/paired contrast is based only on transfer-split log loss; no structural metric enters the primary contrast. The artifact records the endpoint name and primary cycle. |
| **G8 `seed_axis_live`** | All five primary seeds are present and produce at least two distinct world digests (world digest is the SHA-256 of the generated world's event list, config and held cell), at least two distinct `no_removal` cycle-200 log losses, and at least two distinct `removal_control` cycle-110 causal deltas. |

## 9. Decision classes and outcome mapping — frozen

With `[lo, hi]` the 95% bootstrap interval of the mean `P_s`, and `f` from G6:

| condition | contrast class | block label |
|---|---|---|
| any gate fails | — | **`VOID`** |
| `lo > f` | `PERSISTS` | **`RECREATION_REQUIRED`** |
| `hi < -f` | `REVERSED` | **`RECREATION_OPPOSED`** |
| `lo >= -f` and `hi <= f` | `NO_DIFFERENCE` | **`RECREATION_NOT_REQUIRED`** |
| anything else | `UNRESOLVED` | **`INCONCLUSIVE`** |

**Readings fixed before any cell:**

- **`RECREATION_REQUIRED`** — durable removal keeps the cycle-200 prediction worse than same-build removal beyond the floor while target outgoing rows stay zero. This supports H1: store-time re-creation is necessary for regeneration in this engine/world/build. It licenses only a new pre-registration for the next mechanism question, not an adoption or capability claim.
- **`RECREATION_OPPOSED`** — durable removal makes cycle-200 prediction better than same-build removal beyond the floor. H1 is not supported and the sign must be explained by a new pre-registration.
- **`RECREATION_NOT_REQUIRED`** — the cycle-200 contrast is within the floor while the tombstone is live. Blocking re-creation of the removed edges did not keep the prediction worse, so the simple store-time re-creation account is refuted; a new mechanism pre-registration is required.
- **`INCONCLUSIVE`** — interval overlaps both the floor and effect region. No decision; remedy is a new pre-registration, not re-reading this block.
- **`VOID`** — the block measured nothing admissible. No inference is drawn from any arm.

No capability, transfer, retention or general engine claim follows from any label.

## 10. Approval, grant scope and protections

**Approval required.** This is a proposal. No `0.18.0` build, seed, arm, cell or artifact is created by this document. Before any build implementation or cell execution, the user must record a dated approval that names this file and its SHA-256.

**If approved, this grant authorises only:** (a) the one-rule `0.18.0` build in §3 with its version bump, pin and tests; (b) the three-arm block on the five primary seeds `20500101`–`20500105` plus the second-process replicate of `20500101`; and (c) the endpoints, gates, floor, bootstrap and decision mapping fixed in §§6–9.

**This grant does not authorise:**

- any change to the V2 frozen pre-registration, grant, artifact, parts or result page, or any V2 re-run, re-score or reuse of V2 cells;
- any change to V1 or its frozen files;
- any other engine change, version bump, pin, tag or promotion beyond the one-rule `0.18.0` test build described in §3;
- any other seed, arm, cycle count, removal point, endpoint, gate, threshold, contrast or post-hoc re-reading;
- any capability, transfer, retention or general engine claim.

**Stop condition.** One mechanism, one versioned build, one block of 15 primary cells plus 3 replicate cells (3 arms × 5 seeds, plus 3 replicate cells for seed `20500101`). The record may be corrected if found wrong; it may not grow into a second mechanism, a second endpoint or an additional block without a new pre-registration and a new approval.
