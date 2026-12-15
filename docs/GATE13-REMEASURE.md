# Gate 13 re-measured on the six diagnostic seeds

Generated from `docs/gate13_diagnostic_seeds.json` by `python -m benchmarks.gate13_diagnostic_seeds --render`. Do not edit by hand.

Decisions: `docs/DECISION-GATE13-HORIZON.md` (2026-12-15) sets Gate 13's horizon to the pre-registered 110-cycle acquisition endpoint; `docs/DECISION-GATE13-MEMORY.md` (2026-12-15) sets its memory to the shipped `MemoryService`, temporal decay on. Threshold 0.50.

Build `0.16.1`; compositional acquisition world; world edges 112; adopted gate horizon 110 cycles (pre-registered acquisition endpoint); retired contrast horizon 120 cycles; observer contrast 120 cycles.

| Seed | Gate asserted (shipped, 110) | Gate verdict | Lost: co-occurrence floor | Retired asserted (shipped, 120) | Retired verdict | Old observer asserted (120) | Old observer verdict |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 20261100 | 63 / 112 = 56.2 % | PASS | 49 | 62 / 112 = 55.4 % | PASS | 18 / 112 = 16.1 % | FAIL |
| 20261101 | 58 / 112 = 51.8 % | PASS | 54 | 51 / 112 = 45.5 % | FAIL | 22 / 112 = 19.6 % | FAIL |
| 20261102 | 53 / 112 = 47.3 % | FAIL | 59 | 58 / 112 = 51.8 % | PASS | 19 / 112 = 17.0 % | FAIL |
| 20261103 | 83 / 112 = 74.1 % | PASS | 29 | 67 / 112 = 59.8 % | PASS | 20 / 112 = 17.9 % | FAIL |
| 20261104 | 57 / 112 = 50.9 % | PASS | 55 | 56 / 112 = 50.0 % | PASS | 22 / 112 = 19.6 % | FAIL |
| 20261105 | 60 / 112 = 53.6 % | PASS | 52 | 67 / 112 = 59.8 % | PASS | 28 / 112 = 25.0 % | FAIL |

## Summary

- Shipped-memory gate at the adopted 110-cycle endpoint: **5 / 6** (mean coverage 55.7 %).
- Shipped-memory gate at the retired 120-cycle horizon: **5 / 6** (mean coverage 53.7 %).
- Old observer reading (decay no-op, 120 cycles): passes **0 / 6**, mean coverage 19.2 %.
- World edges asserted through a Layer-1 prediction, all seeds: **0**.

## Reading the table

The adopted horizon is the pre-registered end of acquisition (cycle 110). The two horizons disagree on seeds `20261101` and `20261102` and pass 5 of 6 either way; `docs/DECISION-GATE13-HORIZON.md` fixes the horizon at 110 because the pre-registration names it, not because of the pass count.

Asserted coverage on the shipped memory comes from `loop_candidate` structures (and, on some seeds, `dream` structures); Layer-1 predictions contribute none, because every world edge is a cross-cell pair whose co-occurrence count is 0, below `PREDICTION_COOCURRENCE_FLOOR = 35`. Every world edge is stored in raw temporal memory on every seed. No storage loss and no threshold loss occurs; the lost edges are lost to the co-occurrence floor.

The retired 120-cycle column is the same seed measured on the shipped memory ten cycles into retention, before `DECISION-GATE13-HORIZON`. The old observer column is the same seed measured through `_CountingMemoryService`, whose `decay_temporal_edges` is a no-op. Both are kept for comparison; neither is Gate 13's reading after the decisions.

## Limits

Six diagnostic preflight seeds, one world family, one build. These are re-measurements, not a new pre-registration and not a re-scoring of the archived acquisition verdicts; those remain as recorded.
