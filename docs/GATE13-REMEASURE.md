# Gate 13 re-measured on the six diagnostic seeds

Generated from `docs/gate13_diagnostic_seeds.json` by `python -m benchmarks.gate13_diagnostic_seeds --render`. Do not edit by hand.

Decision: `docs/DECISION-GATE13-MEMORY.md` (2026-12-15). Gate 13 runs on the shipped memory, temporal decay on, at the frozen 0.50 threshold.

Build `0.16.1`; compositional acquisition world; world edges 112; gate horizon 120 cycles; acquisition horizon 110 cycles.

| Seed | Gate asserted (shipped, 120) | Gate verdict | Split asserted, 110 | Split lost: co-occurrence floor | Old observer asserted (120) | Old observer verdict |
| --- | --- | --- | --- | --- | --- | --- |
| 20261100 | 62 / 112 = 55.4 % | PASS | 63 | 49 | 18 / 112 = 16.1 % | FAIL |
| 20261101 | 51 / 112 = 45.5 % | FAIL | 58 | 54 | 22 / 112 = 19.6 % | FAIL |
| 20261102 | 58 / 112 = 51.8 % | PASS | 53 | 59 | 19 / 112 = 17.0 % | FAIL |
| 20261103 | 67 / 112 = 59.8 % | PASS | 83 | 29 | 20 / 112 = 17.9 % | FAIL |
| 20261104 | 56 / 112 = 50.0 % | PASS | 57 | 55 | 22 / 112 = 19.6 % | FAIL |
| 20261105 | 67 / 112 = 59.8 % | PASS | 60 | 52 | 28 / 112 = 25.0 % | FAIL |

## Summary

- Shipped-memory gate passes: **5 / 6** (mean coverage 53.7 %); at the 110-cycle acquisition horizon: **5 / 6** (mean 55.7 %).
- Old observer reading (decay no-op): passes **0 / 6**, mean coverage 19.2 %.
- World edges asserted through a Layer-1 prediction, all seeds: **0**.

## Reading the table

Asserted coverage on the shipped memory comes from `loop_candidate` structures (and, on some seeds, `dream` structures); Layer-1 predictions contribute none, because every world edge is a cross-cell pair whose co-occurrence count is 0, below `PREDICTION_COOCURRENCE_FLOOR = 35`. Every world edge is stored in raw temporal memory on every seed. No storage loss and no threshold loss occurs; the lost edges are lost to the co-occurrence floor.

The old observer column is the same seed measured through `_CountingMemoryService`, whose `decay_temporal_edges` is a no-op. It is kept for comparison; it is not Gate 13's reading after the decision.

## Limits

Six diagnostic preflight seeds, one world family, one build. These are re-measurements, not a new pre-registration and not a re-scoring of the archived acquisition verdicts; those remain as recorded.
