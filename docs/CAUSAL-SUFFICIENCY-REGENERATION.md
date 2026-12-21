# Durable Removal of Temporal Edges — Results

**Status:** RUN. **Block label:** `RECREATION_REQUIRED`.

Pre-registration: `docs/CAUSAL-SUFFICIENCY-REGENERATION-PREREGISTRATION-2026-12-21.md` (SHA-256 `cd120138ff0d4b9709a4f6b78e205b4672be3fc6d5dec6f973ff40cb47797f66`).
Harness: `benchmarks/causal_sufficiency_regeneration.py` (SHA-256 `b3f385db818119245070f5df5c14d8d2bc3f394bea17a0ca53a0eb8fc621769e`).
Grant: `docs/AUTHORISATION-CAUSAL-SUFFICIENCY-REGENERATION.md`.
Engine: `0.18.0` (`f6f435df515f550873c9ac9dac38bac66bf4dcce`, sha256 `430db60b2d82a13f98fe3cf5648638e30aa394a70991c19b927d7f00cf0131c8`).

## Design

- Primary seeds: `20500101`, `20500102`, `20500103`, `20500104`, `20500105`.
- Replicate seed: `20500101` (second process).
- Arms: no_removal, removal_control, durable_removal; 200 cycles each; removal at the cycle-110 boundary.
- Evaluation split: transfer split, cycles 150–199; primary endpoint: `late_transfer_split_log_loss_difference_cycle_200` at cycle 200.
- Residual state: only the target tag's outgoing temporal rows are deleted; co-occurrence counts, tag-frequency counts and event rows remain; in durable_removal the tombstone table also holds the removed pair keys.

## Gates

| gate | pass | evidence |
|---|---|---|
| G1 shipped_build_identity | PASS | build problems=0; part problems=0 |
| G2 removal_fired | PASS | seed 20500101: before=15/15/15 post=15/0/0; seed 20500102: before=15/15/15 post=15/0/0; seed 20500103: before=15/15/15 post=15/0/0; seed 20500104: before=15/15/15 post=15/0/0; seed 20500105: before=15/15/15 post=15/0/0 |
| G3 same_build_single_variable | PASS | seed 20500101: rows=1473/1473/1473 metadata=True c110 diff=0.0; seed 20500102: rows=1482/1482/1482 metadata=True c110 diff=0.0; seed 20500103: rows=1485/1485/1485 metadata=True c110 diff=0.0; seed 20500104: rows=1472/1472/1472 metadata=True c110 diff=0.0; seed 20500105: rows=1462/1462/1462 metadata=True c110 diff=0.0 |
| G4 initial_effect_present | PASS | mean cycle-110 control delta=0.001291; positive=5/5; floor=1e-06 |
| G5 tombstone_live | PASS | seed 20500101: durable all zero=True tombstone post/final=15/15 control final=15; seed 20500102: durable all zero=True tombstone post/final=15/15 control final=15; seed 20500103: durable all zero=True tombstone post/final=15/15 control final=15; seed 20500104: durable all zero=True tombstone post/final=15/15 control final=15; seed 20500105: durable all zero=True tombstone post/final=15/15 control final=15 |
| G6 floor_measurable | PASS | second process=True; largest diff=0.0; floor=1e-06 |
| G7 endpoint_is_the_claim | PASS | endpoint=late_transfer_split_log_loss_difference_cycle_200 at cycle 200 (transfer_split_log_loss_only) |
| G8 seed_axis_live | PASS | distinct digests=5; distinct no_removal c200=5; distinct control c110 deltas=5 |

## Per-seed results

| seed | target | LL no_removal c110/c200 | LL control c110/c200 | LL durable c110/c200 | early control delta | late control delta | P_s (durable - control c200) | control/durable final target rows | durable tombstone rows |
|---|---|---|---|---|---|---|---|---|---|
| 20500101 | amber | 0.401557 / 0.401452 | 0.402779 / 0.401452 | 0.402779 / 0.402886 | 0.001222 | 0.0 | 0.001434 | 15 / 0 | 15 |
| 20500102 | fern | 0.40546 / 0.404187 | 0.407024 / 0.404187 | 0.407024 / 0.405956 | 0.001564 | 0.0 | 0.001769 | 15 / 0 | 15 |
| 20500103 | amber | 0.4031 / 0.401741 | 0.404477 / 0.401741 | 0.404477 / 0.403424 | 0.001377 | 0.0 | 0.001683 | 15 / 0 | 15 |
| 20500104 | birch | 0.400742 / 0.400342 | 0.401982 / 0.400342 | 0.401982 / 0.401878 | 0.00124 | 0.0 | 0.001536 | 15 / 0 | 15 |
| 20500105 | birch | 0.403691 / 0.403279 | 0.404741 / 0.403279 | 0.404741 / 0.40471 | 0.00105 | 0.0 | 0.001431 | 15 / 0 | 15 |

## Primary contrast

- P_s values: [0.001434, 0.001769, 0.001683, 0.001536, 0.001431].
- Mean: 0.001571; 95% percentile bootstrap [0.001453, 0.001688] (10000 replicates, seed 20500106).
- Floor f: 1e-06.
- Contrast class: `PERSISTS`.
- Block label: `RECREATION_REQUIRED`.

## Readings fixed before any cell

- **`RECREATION_REQUIRED`** — lo > f: durable removal keeps cycle-200 prediction worse than same-build removal beyond the floor while target outgoing rows stay zero; supports store-time re-creation as necessary for regeneration in this engine/world/build.
- **`RECREATION_OPPOSED`** — hi < -f: durable removal makes cycle-200 prediction better than same-build removal beyond the floor; H1 is not supported and the sign needs a new pre-registration.
- **`RECREATION_NOT_REQUIRED`** — lo >= -f and hi <= f: the cycle-200 contrast is within the floor while the tombstone is live; the simple store-time re-creation account is refuted.
- **`INCONCLUSIVE`** — interval overlaps both the floor and effect region; no decision, remedy is a new pre-registration.
- **`VOID`** — a gate failed; no primary contrast or label is read from the block.

## Limits

No capability, transfer, retention or general engine claim follows from any label. The block measures one world family, one engine build, five primary seeds and one removal point. Structural counts are used only in the gates and are never the primary endpoint.

