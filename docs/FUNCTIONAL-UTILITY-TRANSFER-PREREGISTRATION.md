# Functional-Utility and Transfer Experiment — Pre-Registration

**Status:** threshold fixed before the corrected 200-cycle run on 2026-12-17.
The earlier 40-cycle phase-2 run is a design diagnostic only. It had an empty
transfer split and a scorer that read event strings as characters, so its
zero margin is not a test of Organica.

**Engine:** frozen `0.16.0` / `audit-trace-v1` baseline. This protocol changes
no engine file. All runs use scratch databases only.

## Question

Does Organica's persisted temporal memory predict held-out events better than
a tuned count baseline, and does that advantage appear on a non-empty transfer
split?

## Fixed design

- **World:** compositional world, seed `20261100`, 200 cycles.
- **Formation exposure:** cycles `0–110` only (warm-up plus acquisition).
  The engine sees no transfer event during formation.
- **Withheld split:** acquisition events where the held cell moves by flip-P.
  These events are absent from formation.
- **Transfer split:** consecutive event pairs in cycles `150–200`, the
  unmodified continuation of the same law.
- **Organica readout:** temporal edges with the calibrated back-off
  `alpha = 256.0`, the value fixed in `docs/FUNCTIONAL-STRUCTURE-PREREGISTRATION.md`.
- **Baseline:** bigram table swept over the declared `BIGRAM_GRID`. The best
  configuration is selected on the last 15 formation cycles and then refit on
  all formation rows. It is the strongest simple baseline in this harness.
- **Score:** mean pairwise log-loss in nats, using
  `benchmarks.acquisition_baselines.score` with word-level tags and
  `exclude_self=True`. Lower is better.

## Success threshold (fixed now)

Let

`margin = baseline log loss - Organica log loss`.

A success requires **both**:

1. `margin >= 0.05` nats on the withheld split, and
2. `margin >= 0.05` nats on the transfer split.

The 0.05-nat bar is the project's existing benchmark headroom gate. It is fixed
here before the outer corrected run and will not move after the numbers are
seen.

## Design-limit checks (reported, not used to move the threshold)

- **Label balance.** The compositional world has two positive tags per event
  over 16 tags, so the expected positive rate is `2 / 16 = 0.125`. The run
  reports positive and negative cell counts, positive rate, and observed tag
  counts for each split.
- **World difficulty.** The Bayes ceiling must beat the tuned baseline by at
  least `0.05` nats on a split for that split to have measurable headroom. If
  the ceiling headroom is below `0.05` nats, a null on that split is a design
  limit, not evidence about Organica.
- **Empty split.** A split with zero scored pairs is “not measurable.” It is
  never reported as a zero margin.

## Decision rule

- If a split fails the world-difficulty gate, a null there is a **design
  limit**.
- If a split passes the world-difficulty gate and `margin < 0.05`, the null is
  a **real limit of Organica under this design**.
- If both splits reach `margin >= 0.05`, the run is a **positive result** for
  this design only.

## Stop rule

One corrected run. No seed change, no threshold change, and no re-run after the
result. The earlier 40-cycle result stays recorded as a design diagnostic.
