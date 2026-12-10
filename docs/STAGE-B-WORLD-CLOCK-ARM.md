# Stage B — the arrival-clock arm (world/clock arm)

**Status: FROZEN, NOT RUN. NO STAGE B SEED IS ALLOCATED, NO CELL HAS RUN AND NO
VERDICT IS RE-SCORED.**

**Dated:** 2026-12-03. **Prepared by:** the agent, at the owner's request. The plan is
`docs/stage_b_world_clock_arm.json`, written by `benchmarks/stage_b_world_clock_arm.py`
from the world module's constants and the 24 committed design-block cells; the gate is
`python -m benchmarks.stage_b_world_clock_arm --check`.

**Build:** engine **0.16.1** (`6123795`, sha `429f7f75…`), the identity
`docs/stage_b_protocol.json` pins. A different build voids the plan.

**What the 2026-12-10 re-pin means for this arm.** The plan was written from
`docs/stage_b_protocol.json` on 2026-12-03, when that file pinned **0.16.0**. The
allocation record's header was re-pinned to **0.16.1** on 2026-12-10, so the plan is
regenerated against the same file and now names 0.16.1. This renames the build, it does
not change it: `organica/` differs from the 0.16.0 build (`3e2412f`) only in the
`__version__` line (`git diff 3e2412f HEAD -- organica/` is one file, one line), and the
0.16.1 commit (`383ac35`) records that no engine behaviour, cell, verdict or measurement
changed. Every number below — the 24 baseline onsets, the offsets, the predicted onsets,
the eligibility arithmetic and the decision rule — is unchanged, and the 24 baseline
cells keep the 0.16.0 stamp they were measured under. That stamp's `engine_commit`
(`716da31`) is the commit the pin was taken on, not the commit that holds the hashed
bytes; the dated note in `docs/stage_b_resolution_preflight.json` names the 0.16.0 byte
set and its first commit (`3e2412f`). The re-pin allocates no seed, runs no cell, moves
no bar and leaves the allocation record's §8 held.

---

## 1. The question the 24 cells leave open

The resolution-rule preflight puts DI onset at **109–165** cycles with a
within-configuration SD of **0.47–1.57** against the protocol's **3.0**-cycle bar, and
the second design band reproduces it. `docs/STAGE-B-ALLOCATION-RECORD-0.16.0.md` §7.2
records what that does and does not settle: it removes the seeds explanation (**Option
A lost**) and does not show that the compression is a clock or world parameter (**not
Option B winning**). This arm is that missing question, and it is a precursor to the
re-centred study, not the study.

Two hypotheses are on the table:

| hypothesis | claim | what it predicts for the arm |
| --- | --- | --- |
| **clock** | onset follows the late entities' arrival, and the compression is that clock's determinism — a fixed `0.25 × horizon` with no across-seed dispersion | onset moves by the arrival offset in every configuration; the arm's SD follows the clock's SD |
| **intrinsic** | onset is the build's DI dynamics and does not follow arrival | onset stays at its baseline value; the mean shift is ~0 while arrival moves |

## 2. What the baseline cells already show, and what they cannot

On all 24 design-block cells the world places the late entities at
`round(horizon × 0.25)` and onset lands **0–5 cycles** after that arrival:

| configuration | horizon | arrival | baseline onsets | lag (onset − arrival) |
| --- | --- | --- | --- | --- |
| `2:1` | 640 | 160 | 161, 160, 162, 165, 162, 163 | 1, 0, 2, 5, 2, 3 |
| `3:1` | 505 | 126 | 126, 128, 128, 128, 127, 128 | 0, 2, 2, 2, 1, 2 |
| `4:1` | 463 | 116 | 118, 116, 119, 117, 118, 117 | 2, 0, 3, 1, 2, 1 |
| `6:1` | 430 | 108 | 111, 111, 110, 110, 109, 109 | 3, 3, 2, 2, 1, 1 |

Two readings follow, and neither is a Stage B result.

1. **`onset ≥ arrival` is structural, not measured.** No late feature exists before the
   late entities arrive, so DI cannot be non-zero earlier. The arm tests whether onset
   **follows** arrival; it cannot test whether onset can precede it.
2. **The baseline confounds clock with horizon.** The four configurations have four
   horizons, so the cells show onset tracking a clock they never vary at a fixed
   horizon, and the arrival has **no across-seed dispersion** at all.

The second reading decides what "re-centring" can mean. A deterministic arrival is a
deterministic function of the horizon, so a longer horizon moves the **mean** onset and
leaves the **SD** where it is. The variable this arm perturbs is therefore the clock's
across-seed **dispersion**, not its level: a level shift cannot separate the hypotheses
because neither one predicts a spread change from it.

## 3. The design: one variable

**Varies:** the late entities' arrival cycle, moved by a fixed offset per design seed.
**Held:** everything else — the build, the four support ratios, the six consumed design
seeds and their pairing, each configuration's horizon, the arrival fraction, events per
cycle (12), the noise rate (0.10), the withheld transition `early_0 → late_0` and its
release at confirmation + 50, the onset rule (first cycle of the first 10-cycle
sustained non-zero run), and the 3.0-cycle bar read from
`docs/di_transition_construct.json`.

| variable | value |
| --- | --- |
| offsets, paired with `DESIGN_SEEDS` in order (`20261023`, `20261024`, `20261025`, `20261501`, `20261502`, `20261503`) | **+15, +9, +3, −3, −9, −15** cycles |
| mean offset | **0** |
| SD of the offsets | **10.247** cycles |
| cells | **24** (four configurations × six design seeds) |

The offsets are balanced so the clock's **mean** arrival does not move and its
dispersion does. That is the only single variable this arm changes.

**Predicted onsets under the clock hypothesis** (baseline onset + offset), per
configuration, in seed order:

| configuration | arm arrivals | predicted onsets under the clock |
| --- | --- | --- |
| `2:1` | 175, 169, 163, 157, 151, 145 | 176, 169, 165, 162, 153, 148 |
| `3:1` | 141, 135, 129, 123, 117, 111 | 141, 137, 131, 125, 118, 113 |
| `4:1` | 131, 125, 119, 113, 107, 101 | 133, 125, 122, 114, 109, 102 |
| `6:1` | 123, 117, 111, 105, 99, 93 | 126, 120, 113, 107, 100, 94 |

**Eligibility is arithmetically intact under either hypothesis.** The latest predicted
onset is **176**, so `onset + 101 = 277` against the shortest horizon, **430**. Under
the intrinsic hypothesis onset does not move from a baseline that is already eligible.
This is arithmetic on the plan, not a measurement.

## 4. The decision rule, frozen before the run

Per configuration, with `d` = arm onset − baseline onset for the same seed, `e = d −
offset`, and SD over the six arm onsets:

| outcome | rule | decision it enables |
| --- | --- | --- |
| **`CLOCK_PARAMETER`** | every configuration: `max \|e\| ≤ 8` **and** `SD ≥ 3.0` **and** `SD ≥ 0.6 × 10.247 = 6.148` | the spread follows the world's arrival clock. Re-centring the **horizon** alone cannot satisfy the bar, because a deterministic clock has no dispersion; any re-centred study must vary the arrival cycle across seeds, and that is a new pre-registration with its own allocation under §D14 — the owner's decision, not this arm's. |
| **`LEVEL_TRACKS_SPREAD_COMPRESSED`** | every configuration: `max \|e\| ≤ 8`, but the SD condition fails | the onset level tracks the clock, but the spread does not follow it closely enough to call the compression a clock property: engine damping and partial following are the same arithmetic, and this arm cannot separate them. No re-centring that keeps the residual tolerance and the **0.6** share floor passes this arm's clock test — but a re-centred study whose only change is a larger dispersion could clear the **3.0**-cycle bar without the spread following the clock, so it would need its own residual test. The routes left are a different predictor or an amended criterion with a new measurement basis — neither authorised here. |
| **`INTRINSIC`** | `max \|e\| > 8` somewhere, **and** every configuration: `\|mean d\| ≤ 3` and `SD < 3.0` | onset does not follow the arrival clock; the compression is the build's DI dynamics. Re-centring is closed for this build, and the remaining route to Option A is an amended criterion re-derived on data it does not judge (AGENTS rule 19). |
| **`INCONCLUSIVE`** | none of the above | the arm separated nothing. Do not spend the Stage B block, and do not read a null as either hypothesis. |

The residual tolerance is **8** cycles: the baseline lag is 0–5, so 8 leaves three
cycles of slack. It deliberately exceeds the six-cycle spacing between adjacent offsets,
because the verdict is aggregate — the mean shift, the SD and the largest residual — not
a per-seed attribution of one onset to one offset, so a seed may sit within a couple of
cycles of its neighbour's prediction without changing the outcome. The share **0.6** is a
pre-committed floor, not a number chosen after seeing the arm: a result that merely
crosses 3.0 while sitting far below the clock's own SD would not show that the spread
follows the clock.

**What each hypothesis predicts, stated before the run.** The clock hypothesis predicts
`CLOCK_PARAMETER`: residuals inside 8 cycles and an SD near **10.2–15.2**, because the
offsets' own SD is 10.247 and the baseline SD is 0.47–1.57. The intrinsic hypothesis
predicts `INTRINSIC`: a mean shift near zero and an SD that stays below 3.0 despite
arrival moving by up to 15 cycles. `LEVEL_TRACKS_SPREAD_COMPRESSED` is a real third
outcome, not a failed clock result, and the rule names it rather than folding it into
either hypothesis; it does not by itself show that no re-centred design could clear the
3.0-cycle bar.

## 5. What this arm does not do

- It **allocates no seed**: it runs on the six consumed design seeds, which are smoke
  and never Stage B seeds. The runner's allocation guard covers the 724-integer block;
  this arm names none of it.
- It **runs no cell as part of this record**. Writing the plan runs no engine; `--run`
  is a separate invocation.
- It **scores no behavioural outcome** and computes no onset–outcome relation. A clock
  result says nothing about the Stage B claim, positive or negative.
- It **does not move the 3.0-cycle bar**, re-score the 0.9.0 `NOT SUPPORTED` verdict, or
  amend the protocol. An amended criterion would be a dated amendment re-derived on
  data it does not judge.
- It **does not authorise the re-centred study**. If the clock wins, that study starts
  at its own pre-registration with its own allocation under §D14.

## 6. Stop condition

One block of **24** cells, one verdict from the frozen rule, and one dated entry in the
manual. The arm may be **fixed** if it is found wrong; no level, configuration, seed,
gate or decision rule may be **added** afterwards (AGENTS rule 23c).

## Appendix — provenance of every number here

| claim | artifact |
| --- | --- |
| horizons, baseline arrivals and onsets, lags | `docs/stage_b_resolution_preflight.json` → `cells` |
| offsets, arms, predicted onsets, eligibility arithmetic | `docs/stage_b_world_clock_arm.json` → `variable`, `cells`, `eligibility` |
| the 3.0-cycle bar and its 0.9.x calibration | `docs/di_transition_construct.json` → `stage_b_measurement_criteria` |
| arrival fraction 0.25, 12 events/cycle, 0.10 noise | `benchmarks/phase_l_campaign.py` → `ARRIVAL_FRACTION`, `EVENTS_PER_CYCLE`, `NOISE_RATE` |
| the withheld transition and its release | `benchmarks/stage_b_stream_withholding.py` → `WITHHOLD`, `build_world` |
| the six design seeds and the two bands | `benchmarks/stage_b_stream_withholding.py` → `DESIGN_BAND_1`, `DESIGN_BAND_2`; `docs/stage_b_resolution_preflight.json` → `design_block` |
| build identity | `docs/stage_b_protocol.json` → `engine_version`, `engine_commit`, `engine_sha256` |
| the decision the arm feeds | `docs/STAGE-B-ALLOCATION-RECORD-0.16.0.md` §7.2; `docs/DECISION-STAGE-B-SEQUENCE.md` §D14 |
