# Decision: Gate 13 runs on the shipped memory, temporal decay on

**Date:** 2026-12-15
**Status:** ADOPTED 2026-12-15 — Gate 13 runs on the shipped MemoryService, temporal decay on
**Scope:** the memory class Gate 13 measures with. Its threshold, readout basis, run length and every archived verdict are untouched.
**Amends:** no pre-registration, no frozen engine file, no published result artifact.

## 1. The question

`benchmarks/assertion_gap_split.py` reproduced Gate 13 on seed `20261100` and found two things.

1. The gate ran on `_CountingMemoryService`, which inherits
   `ObservingMemoryService.decay_temporal_edges` — a no-op kept so the A7 audit probe's
   aggregate invariant holds. So the gate measured a temporal graph whose counts never
   decay, while the shipped engine decays temporal edges by 5 % every sleep cycle.
2. On the shipped memory with decay on, the same seed clears the frozen 0.50 threshold:
   63 / 112 = 56.2 % at the 110-cycle acquisition horizon and 62 / 112 = 55.4 % at the
   gate's 120-cycle horizon. Through the old gate memory it reads 18 / 112 = 16.1 %, FAIL.

The reading was 18 edges, or 62 edges, for the same engine and the same seed. The choice
of memory class decides the gate's verdict, so it needs a record.

## 2. The decision

**D1 — Gate 13 runs on the shipped engine's memory, with temporal decay on.**
`gate_acquisition_sufficiency` constructs `_GateMemoryService`, a named `MemoryService`
subclass that adds no behaviour of its own. Each sleep cycle decays temporal edges exactly
as the organism does (`organica/sleep.py` calls
`decay_temporal_edges(factor=self.TEMPORAL_DECAY_FACTOR, min_count=1)`).

**D2 — The old gate memory's decay no-op is kept for the audit probe and other gates, and is no longer Gate 13's memory.**
`_CountingMemoryService` and `ObservingMemoryService` keep their behaviour; Gates 10–12
and the probe tools still use them.

**D3 — The archived acquisition verdicts stay as recorded; the re-measurement is reported beside them, not substituted for them.**

## 3. Why

- **Gate 13 reports a production quantity.** It asks whether the organism's asserted
  structure covers at least half the world's law edges after acquisition, and its
  verdict is used to decide whether a seed can be labelled `acquisition_failed`. A
  production quantity must be measured on the organism the project ships, and the
  shipped organism decays its temporal counts.
- **The no-op was built for a different invariant.** `ObservingMemoryService`
  disables decay so that an edge's attributed event count equals its `precedes` row
  during the A7 audit. That is right for the probe and wrong for a gate.
- **The gate is the one place the difference changes a decision.** On the six
  diagnostic seeds the old memory passes 0 of 6 and the shipped memory passes 5 of 6
  (`docs/GATE13-REMEASURE.md`).

## 4. Rejected alternatives — each must be able to fail later

- **Keep the observer's no-op decay in Gate 13.** The no-op measures a temporal graph the
  shipped engine does not have, so the gate would pass or fail a counterfactual organism.
- **Change the 0.50 threshold or the asserted basis at the same time.** The threshold and
  the readout are frozen in the acquisition preregistration and are not this decision's to
  change.
- **Re-score the archived acquisition verdicts under the new rule.** The archived verdicts
  were produced under a recorded instrument and a published record is not rewritten; the
  re-measurement is reported beside them.

## 5. The re-measurement — six diagnostic seeds, build 0.16.1

Artifacts: `docs/gate13_diagnostic_seeds.json` (parts under
`docs/gate13_diagnostic_seeds_parts/`), page `docs/GATE13-REMEASURE.md`,
harness `benchmarks/gate13_diagnostic_seeds.py`. 112 world edges per seed; gate threshold
0.50.

| Seed | Shipped, 120 cycles | Verdict | Shipped, 110 cycles | Verdict | Old observer, 120 cycles | Verdict |
| --- | --- | --- | --- | --- | --- | --- |
| 20261100 | 62 / 112 = 55.4 % | PASS | 63 / 112 = 56.2 % | PASS | 18 / 112 = 16.1 % | FAIL |
| 20261101 | 51 / 112 = 45.5 % | FAIL | 58 / 112 = 51.8 % | PASS | 22 / 112 = 19.6 % | FAIL |
| 20261102 | 58 / 112 = 51.8 % | PASS | 53 / 112 = 47.3 % | FAIL | 19 / 112 = 17.0 % | FAIL |
| 20261103 | 67 / 112 = 59.8 % | PASS | 83 / 112 = 74.1 % | PASS | 20 / 112 = 17.9 % | FAIL |
| 20261104 | 56 / 112 = 50.0 % | PASS | 57 / 112 = 50.9 % | PASS | 22 / 112 = 19.6 % | FAIL |
| 20261105 | 67 / 112 = 59.8 % | PASS | 60 / 112 = 53.6 % | PASS | 28 / 112 = 25.0 % | FAIL |

Summary, shipped memory: **5 / 6 pass** at the gate's 120-cycle horizon (mean coverage
53.7 %) and **5 / 6 pass** at the 110-cycle acquisition horizon (mean 55.7 %). Old
observer memory: **0 / 6 pass** (mean 19.2 %). Raw temporal memory holds 112 / 112 on
every seed in every reading.

The split at the 110-cycle acquisition horizon, all six seeds: **0** world edges asserted
through a Layer-1 prediction on any seed; every asserted edge arrives through a
`loop_candidate` structure (a few also through `dream` at 120 cycles). The loss is always
one category: the co-occurrence floor (29–59 of 112 edges per seed). Not stored is 0 and
thresholded is 0 on every seed: every world edge is stored above the count threshold, and
its co-occurrence count is 0 because tags of two different cells never appear in one
event, below `PREDICTION_COOCURRENCE_FLOOR = 35`.

## 6. Open point this decision does not settle

Gate 13's run length is `SHORT_CYCLES = 120`, which reaches ten cycles into the retention
phase; the pre-registered acquisition endpoint is cycle 110. The two horizons disagree on
seed `20261101` (110 passes, 120 fails) and seed `20261102` (120 passes, 110 fails).
This decision fixes the memory only. Which horizon Gate 13 should use is a separate
question for the owner.

**Settled 2026-12-15 by `docs/DECISION-GATE13-HORIZON.md`:** Gate 13 runs to the
pre-registered 110-cycle acquisition endpoint.

## 7. Consequences

- `gate_acquisition_sufficiency` returns `memory_class` and `temporal_decay` fields so a
  reader can see which rule produced a number.
- `docs/assertion_gap_split.json` records the gate agreement against the shipped reading;
  the old observer reading is kept under `observer_no_decay` as a contrast.
- The Gate 13 tests in `tests/test_acquisition_harness.py` are updated: on the default
  seed the shipped memory passes at the frozen threshold, and the failure branch is shown
  by the impossibly high threshold test.
- No engine file changed; no verdict or published measurement was re-scored.
