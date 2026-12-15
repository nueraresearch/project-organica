# Decision: Gate 13 runs to the pre-registered 110-cycle acquisition endpoint

**Date:** 2026-12-15
**Status:** ADOPTED 2026-12-15 — Gate 13 runs to the pre-registered 110-cycle acquisition endpoint
**Scope:** Gate 13's run length only. Its memory rule (`DECISION-GATE13-MEMORY`), 0.50 threshold, asserted basis and every archived verdict are untouched.
**Amends:** no pre-registration, no frozen engine file, no published result artifact.

## 1. The question

`gate_acquisition_sufficiency` defaulted to `SHORT_CYCLES = 120`. Its own comment said
that horizon "covers warmup (0-19) + acquisition (20-109)", but warmup plus acquisition
is 110 cycles: at 120 cycles the loop runs ten more cycles, inside the retention phase
(cycles 110-149 in `benchmarks/acquisition_compositional.py`). The pre-registration
(§8 requirement 13) asks for coverage "at the end of acquisition", and §4.4 puts the
retention window at 110-149. So cycle 120 measures a different quantity: the asserted
structure after ten further cycles of learning inside retention.

Under `DECISION-GATE13-MEMORY` (shipped memory, temporal decay on) the two horizons
disagree on two diagnostic seeds: seed `20261101` fails at 120 cycles (51 / 112) and
passes at 110 (58 / 112); seed `20261102` passes at 120 (58 / 112) and fails at 110
(53 / 112). The pass count is 5 / 6 at either horizon; the mean coverage is 55.7 % at
110 and 53.7 % at 120. The question is which horizon Gate 13 should use.

## 2. The decision

**D1 — Gate 13 runs to the pre-registered 110-cycle acquisition endpoint.**
`gate_acquisition_sufficiency` defaults to `GATE13_CYCLES = PHASE_ACQUISITION[1]` = 110.
`SHORT_CYCLES = 120` stays for Gates 10-12 and the presence blocks that run at it;
Gate 13 does not use it.

**D2 — The 120-cycle shipped reading and the old observer reading stay in the re-measurement as contrasts, and are not Gate 13's verdict.**
The six diagnostic seeds are re-measured at 110 cycles (`docs/GATE13-REMEASURE.md`); the
retired 120-cycle reading and the observer no-decay reading are reported beside it.

**D3 — The archived acquisition verdicts stay as recorded; the re-measurement is reported beside them, not substituted for them.**
Amendment 3 and the archived acquisition record are untouched. No engine file changed;
the 0.50 threshold and the asserted basis are unchanged.

## 3. Why

- **The pre-registration names cycle 110.** Requirement 13 asks whether the asserted
  structure covers the world "at the end of acquisition", and the acquisition phase is
  defined as cycles 20-109 with the endpoint at cycle 110. An endpoint must measure
  the claim it is used for (AGENTS.md rule 23(a)); a gate reading ten cycles into
  retention measures coverage after extra learning, not at acquisition.
- **The 120-cycle default is an arithmetic slip in the harness, not a pre-registered value.**
  Its own comment says it covers warmup (0-19) plus acquisition (20-109); that span is
  110 cycles. The pre-registration was never revised to 120.
- **Choosing the horizon by the verdicts would re-score the protocol.** The horizons
  disagree on two seeds and give the same pass count (5 / 6); picking one after seeing
  the rows would make the gate follow the result (AGENTS.md rule 14). The protocol
  decides the horizon, not the verdict.

## 4. Rejected alternatives — each must be able to fail later

- **Keep the 120-cycle horizon.** It reads ten cycles into the retention window, so
  the gate would report coverage after continued learning rather than at the end of
  acquisition; the pre-registration names cycle 110.
- **Pick the horizon by the verdicts it gives.** The two horizons disagree on seeds
  `20261101` and `20261102` and agree on the pass count (5 / 6), so choosing between
  them after seeing the rows is a re-scoring of the protocol, not a measurement.
- **Re-score the archived acquisition verdicts at 110 cycles.** The archived record was
  produced under its recorded instrument and a published record is not rewritten; the
  re-measurement is reported beside it.

## 5. The re-measurement — six diagnostic seeds, build 0.16.1

Artifacts: `docs/gate13_diagnostic_seeds.json` (parts under
`docs/gate13_diagnostic_seeds_parts/`), page `docs/GATE13-REMEASURE.md`,
harness `benchmarks/gate13_diagnostic_seeds.py`, single-seed split
`docs/assertion_gap_split.json`. 112 world edges per seed; gate threshold 0.50.

| Seed | Shipped, 110 cycles (adopted) | Verdict | Shipped, 120 cycles (retired contrast) | Verdict |
| --- | --- | --- | --- | --- |
| 20261100 | 63 / 112 = 56.2 % | PASS | 62 / 112 = 55.4 % | PASS |
| 20261101 | 58 / 112 = 51.8 % | PASS | 51 / 112 = 45.5 % | FAIL |
| 20261102 | 53 / 112 = 47.3 % | FAIL | 58 / 112 = 51.8 % | PASS |
| 20261103 | 83 / 112 = 74.1 % | PASS | 67 / 112 = 59.8 % | PASS |
| 20261104 | 57 / 112 = 50.9 % | PASS | 56 / 112 = 50.0 % | PASS |
| 20261105 | 60 / 112 = 53.6 % | PASS | 67 / 112 = 59.8 % | PASS |

Summary, shipped memory: **5 / 6 pass** at the 110-cycle endpoint (mean 55.7 %) and
**5 / 6 pass** at the retired 120-cycle horizon (mean 53.7 %). Old observer memory:
**0 / 6 pass** (mean 19.2 %). On every seed at 110 cycles: raw temporal memory holds
112 / 112, 0 world edges asserted via a Layer-1 prediction, all loss is the
co-occurrence floor, not stored 0, thresholded 0, cap 0.

## 6. Consequences

- `gate_acquisition_sufficiency` defaults to `GATE13_CYCLES` (110), reports the cycles it
  ran, and `run_all_gates` passes `GATE13_CYCLES` to Gate 13 when no cycle count is given.
- `tests/test_acquisition_harness.py` and `tests/test_assertion_gap_split.py` are updated
  for the new horizon; `tests/test_gate13_diagnostic_seeds.py` checks the re-measurement.
- `docs/assertion_gap_split.json` and `docs/ASSERTION-GAP-SPLIT.md` re-record seed
  `20261100` at the adopted horizon and keep the 120-cycle reading as a contrast.
- The open point in §6 of `docs/DECISION-GATE13-MEMORY.md` is closed by this record.
- No engine file changed; no archived verdict or published measurement was re-scored.
