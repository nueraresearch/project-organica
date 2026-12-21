# Regeneration Source — Results

**Status:** RUN. **Block label:** `NEW_EVIDENCE_REQUIRED`.

Pre-registration: `docs/CAUSAL-SUFFICIENCY-REGENERATION-SOURCE-PREREGISTRATION-2026-12-21.md` (SHA-256 `e4abe043bdb1f9f8572e90c19cb589fccc314a10808484e08d3b21836d5d3d75`).
Harness: `benchmarks/causal_sufficiency_regeneration_source.py` (SHA-256 `c75814f4133e78ed8256349868c1f478df0290ec963b55c8fac07e4b05d120dc`).
Grant: `docs/AUTHORISATION-CAUSAL-SUFFICIENCY-REGENERATION-SOURCE.md`.
Engine: `0.18.0` (`f6f435df515f550873c9ac9dac38bac66bf4dcce`, sha256 `430db60b2d82a13f98fe3cf5648638e30aa394a70991c19b927d7f00cf0131c8`).

## Design

- Primary seeds: `20510001`, `20510002`, `20510003`, `20510004`, `20510005`.
- Replicate seed: `20510001` (second process).
- Bootstrap: 10000 replicates, seed `20510006`.
- Arms: no_removal_normal, removal_normal, no_removal_masked, removal_masked; 200 cycles each; removal at the cycle-110 boundary.
- Masking rule: for cycles 110-199, skip an event when cells[i - 1] == held_cell and cells[i] == held_cell_flip_p; events in cycles 0-109 are unchanged.
- Evaluation split: transfer split, cycles 150–199; primary endpoint: `late_transfer_split_log_loss_difference_in_differences_cycle_200` at cycle 200.
- Residual state: only the target tag's outgoing temporal rows are deleted; co-occurrence counts, tag-frequency counts and event rows remain; no tombstones are written in any arm.

## Gates

| gate | pass | evidence |
|---|---|---|
| G1 shipped_build_identity | PASS | build problems=0; part problems=0; harness=c75814f4133e78ed8256349868c1f478df0290ec963b55c8fac07e4b05d120dc |
| G2 removal_fired | PASS | seed 20510001: before=15/15/15/15 post=15/0/15/0 removed=0/15/0/15; seed 20510002: before=15/15/15/15 post=15/0/15/0 removed=0/15/0/15; seed 20510003: before=15/15/15/15 post=15/0/15/0 removed=0/15/0/15; seed 20510004: before=15/15/15/15 post=15/0/15/0 removed=0/15/0/15; seed 20510005: before=15/15/15/15 post=15/0/15/0 removed=0/15/0/15 |
| G3 same_world_and_pre_continuation | PASS | seed 20510001: metadata=True target before=15/15/15/15 c110 no-removal diff=0.0 c110 removal diff=0.0 formation rows=774/774/774/774 total rows=1494/1494/1383/1383; seed 20510002: metadata=True target before=15/15/15/15 c110 no-removal diff=0.0 c110 removal diff=0.0 formation rows=745/745/745/745 total rows=1465/1465/1344/1344; seed 20510003: metadata=True target before=15/15/15/15 c110 no-removal diff=0.0 c110 removal diff=0.0 formation rows=766/766/766/766 total rows=1486/1486/1384/1384; seed 20510004: metadata=True target before=15/15/15/15 c110 no-removal diff=0.0 c110 removal diff=0.0 formation rows=753/753/753/753 total rows=1473/1473/1351/1351; seed 20510005: metadata=True target before=15/15/15/15 c110 no-removal diff=0.0 c110 removal diff=0.0 formation rows=760/760/760/760 total rows=1480/1480/1367/1367 |
| G4 masking_fired | PASS | seed 20510001: generated=111/111/111/111 ingested=111/111/0/0 skipped=0/0/111/111; seed 20510002: generated=121/121/121/121 ingested=121/121/0/0 skipped=0/0/121/121; seed 20510003: generated=102/102/102/102 ingested=102/102/0/0 skipped=0/0/102/102; seed 20510004: generated=122/122/122/122 ingested=122/122/0/0 skipped=0/0/122/122; seed 20510005: generated=113/113/113/113 ingested=113/113/0/0 skipped=0/0/113/113 |
| G5 initial_effect_present | PASS | mean cycle-110 normal effect=0.001124; positive=5/5; floor=1e-06 |
| G6 normal_regeneration_live | PASS | final target rows=15/15/15/15/15; mean c200 normal effect=0.0 < 0.000562 |
| G7 floor_measurable | PASS | second process=True; largest diff=0.0; floor=1e-06 |
| G8 endpoint_is_the_claim | PASS | endpoint=late_transfer_split_log_loss_difference_in_differences_cycle_200 at cycle 200 (transfer_split_log_loss_only) |
| G9 seed_axis_live | PASS | distinct digests=5; distinct no-removal-normal c200=5; distinct normal c110 deltas=5 |

## Per-seed results

| seed | target | LL no_removal_normal c110/c200 | LL removal_normal c110/c200 | LL no_removal_masked c110/c200 | LL removal_masked c110/c200 | D_normal c200 | D_masked c200 | P_s | schedule main c200 | final target rows normal/masked removal |
|---|---|---|---|---|---|---|---|---|---|---|
| 20510001 | birch | 0.4065 / 0.403451 | 0.407537 / 0.403451 | 0.4065 / 0.404133 | 0.407537 / 0.405883 | 0.0 | 0.00175 | 0.00175 | 0.000682 | 15 / 15 |
| 20510002 | olive | 0.404377 / 0.403012 | 0.405346 / 0.403012 | 0.404377 / 0.403379 | 0.405346 / 0.404833 | 0.0 | 0.001454 | 0.001454 | 0.000367 | 15 / 15 |
| 20510003 | cedar | 0.40184 / 0.401098 | 0.402887 / 0.401098 | 0.40184 / 0.401146 | 0.402887 / 0.402467 | 0.0 | 0.001321 | 0.001321 | 4.8e-05 | 15 / 14 |
| 20510004 | amber | 0.402539 / 0.402073 | 0.404085 / 0.402073 | 0.402539 / 0.402414 | 0.404085 / 0.403688 | 0.0 | 0.001274 | 0.001274 | 0.000341 | 15 / 15 |
| 20510005 | crimson | 0.405313 / 0.402494 | 0.406332 / 0.402494 | 0.405313 / 0.403036 | 0.406332 / 0.404979 | 0.0 | 0.001943 | 0.001943 | 0.000542 | 15 / 15 |

## Secondary counts

| seed | arm | target rows before/post/final | rows to flip-P c110 before/post, c200 | rows to other tags c110 before/post, c200 | edges removed | observe rows formation/total | event rows total | tombstones final |
|---|---|---|---|---|---|---|---|---|
| 20510001 | no_removal_normal | 15 / 15 / 15 | 4 / 4, 4 | 11 / 11, 11 | 0 | 774 / 1494 | 37238 | 0 |
| 20510001 | removal_normal | 15 / 0 / 15 | 4 / 0, 4 | 11 / 0, 11 | 15 | 774 / 1494 | 34932 | 0 |
| 20510001 | no_removal_masked | 15 / 15 / 15 | 4 / 4, 4 | 11 / 11, 11 | 0 | 774 / 1383 | 31579 | 0 |
| 20510001 | removal_masked | 15 / 0 / 15 | 4 / 0, 4 | 11 / 0, 11 | 15 | 774 / 1383 | 29793 | 0 |
| 20510002 | no_removal_normal | 15 / 15 / 15 | 4 / 4, 4 | 11 / 11, 11 | 0 | 745 / 1465 | 32729 | 0 |
| 20510002 | removal_normal | 15 / 0 / 15 | 4 / 0, 4 | 11 / 0, 11 | 15 | 745 / 1465 | 31657 | 0 |
| 20510002 | no_removal_masked | 15 / 15 / 15 | 4 / 4, 4 | 11 / 11, 11 | 0 | 745 / 1344 | 30246 | 0 |
| 20510002 | removal_masked | 15 / 0 / 15 | 4 / 0, 4 | 11 / 0, 11 | 15 | 745 / 1344 | 28998 | 0 |
| 20510003 | no_removal_normal | 15 / 15 / 15 | 4 / 4, 4 | 11 / 11, 11 | 0 | 766 / 1486 | 34910 | 0 |
| 20510003 | removal_normal | 15 / 0 / 15 | 4 / 0, 4 | 11 / 0, 11 | 15 | 766 / 1486 | 32977 | 0 |
| 20510003 | no_removal_masked | 15 / 15 / 15 | 4 / 4, 4 | 11 / 11, 11 | 0 | 766 / 1384 | 33300 | 0 |
| 20510003 | removal_masked | 15 / 0 / 14 | 4 / 0, 3 | 11 / 0, 11 | 15 | 766 / 1384 | 30504 | 0 |
| 20510004 | no_removal_normal | 15 / 15 / 15 | 4 / 4, 4 | 11 / 11, 11 | 0 | 753 / 1473 | 34373 | 0 |
| 20510004 | removal_normal | 15 / 0 / 15 | 4 / 0, 4 | 11 / 0, 11 | 15 | 753 / 1473 | 32403 | 0 |
| 20510004 | no_removal_masked | 15 / 15 / 15 | 4 / 4, 4 | 11 / 11, 11 | 0 | 753 / 1351 | 30889 | 0 |
| 20510004 | removal_masked | 15 / 0 / 15 | 4 / 0, 4 | 11 / 0, 11 | 15 | 753 / 1351 | 29284 | 0 |
| 20510005 | no_removal_normal | 15 / 15 / 15 | 4 / 4, 4 | 11 / 11, 11 | 0 | 760 / 1480 | 33463 | 0 |
| 20510005 | removal_normal | 15 / 0 / 15 | 4 / 0, 4 | 11 / 0, 11 | 15 | 760 / 1480 | 30768 | 0 |
| 20510005 | no_removal_masked | 15 / 15 / 15 | 4 / 4, 4 | 11 / 11, 11 | 0 | 760 / 1367 | 31053 | 0 |
| 20510005 | removal_masked | 15 / 0 / 15 | 4 / 0, 4 | 11 / 0, 11 | 15 | 760 / 1367 | 28084 | 0 |

## Primary contrast

- P_s values: [0.00175, 0.001454, 0.001321, 0.001274, 0.001943].
- Mean: 0.001548; 95% percentile bootstrap [0.001329, 0.00178] (10000 replicates, seed 20510006).
- Floor f: 1e-06.
- Contrast class: `MASKING_INCREASES_EFFECT`.
- Block label: `NEW_EVIDENCE_REQUIRED`.

## Readings fixed before any cell

- **`NEW_EVIDENCE_REQUIRED`** — lo > f: withholding the held-cell to flip-P transitions during continuation keeps the removal effect larger than under normal continuation beyond the floor; regeneration requires new presentations of those transitions.
- **`ORDINARY_REPETITION_SUFFICIENT`** — lo >= -f and hi <= f: the contrast is within the floor while masking was live; regeneration occurs without new presentations of those transitions.
- **`NEW_EVIDENCE_OPPOSED`** — hi < -f: withholding the transitions reduces the removal effect beyond the floor; the sign needs a new pre-registration.
- **`INCONCLUSIVE`** — interval overlaps both the floor and effect region; no decision, remedy is a new pre-registration.
- **`VOID`** — a gate failed; no primary contrast or label is read from the block.

## Limits

No capability, transfer, retention or general engine claim follows from any label. The block measures one world family, one engine build, five primary seeds, one continuation schedule contrast and one removal point. Structural counts are used only in the gates and are never the primary endpoint. The block does not change the frozen regeneration pre-registration, harness or results.

