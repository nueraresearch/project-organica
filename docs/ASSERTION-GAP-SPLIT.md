# The assertion gap, split — one seed, three readings

Artifact: `docs/assertion_gap_split.json`. Harness:
`python -m benchmarks.assertion_gap_split --seed 20261100` (writes with `--write`,
re-checks with `--check`). This is a diagnostic reading of one seed on build
`0.16.1`. It decides no gate of its own and fits no threshold.

## What was measured

Seed `20261100`, the compositional acquisition world, 112 world law edges
derived from the trainable acquisition stream. The state is read as the final
sleep cycle sees it, so the replay of the Layer-1 admission rule matches the
cycle's own report (`replay_matches_report: true` in all three readings).

| Reading | Cycles | Memory | Asserted | Coarse verdict | Lost |
| --- | --- | --- | --- | --- | --- |
| Gate 13 adopted horizon (pre-registered end of acquisition) | 110 | shipped `MemoryService` | 63 / 112 = 56.2 % | PASS | 49 |
| Retired Gate 13 horizon (contrast) | 120 | shipped `MemoryService` | 62 / 112 = 55.4 % | PASS | 50 |
| Old gate memory (historical contrast) | 120 | `_CountingMemoryService` | 18 / 112 = 16.1 % | FAIL | 94 |

Raw temporal memory holds 112 / 112 in every reading.

## The split at the adopted horizon (110 cycles, shipped memory)

| Category | Edges |
| --- | --- |
| Asserted via a Layer-1 prediction | 0 |
| Asserted via another structure (`loop_candidate`) | 63 |
| Lost: not stored | 0 |
| Lost: thresholded (stored count < 5) | 0 |
| Lost: co-occurrence floor | 49 |
| Lost: cap (ranked past 112) | 0 |
| Lost: other | 0 |

The loss is not storage and not the count threshold. Every world edge is stored
with a count between 7 and 13, above `PREDICTION_MIN_COUNT = 5`. The world's
law edges join tags of two different cells, and tags of different cells never
appear in one event, so every world edge has a co-occurrence count of 0, far
below `PREDICTION_COOCURRENCE_FLOOR = 35`. Layer-1 **predictions** therefore
admit none of the 112; the 63 that count as asserted arrive through Layer-1
`loop_candidate` structures, which have no co-occurrence floor.

## The instrument moves the verdict

`gate_acquisition_sufficiency` used to run on `_CountingMemoryService`, which
inherits from `ObservingMemoryService`. That class's `decay_temporal_edges` is
a no-op (`benchmarks/audit_trace_probe.py`), so the gate measured a temporal
graph the shipped engine does not have: one whose counts never decay. That
reading matched the old gate field for field (18 edges, fingerprint
`ef9df9b71c376806`).

**Decided 2026-12-15 (`docs/DECISION-GATE13-MEMORY.md`): Gate 13 runs on the
shipped memory, temporal decay on.** The gate reports a production quantity,
so it measures the organism the project ships. With temporal decay on, the same
seed clears the 0.50 threshold (56.2 % at cycle 110, 55.4 % at cycle 120) —
through loops, not predictions. The archived 0–3 / 112 failures were measured
on an older build (cap 20) and through the old gate memory. So three things
changed at once: the cap rose to 112, the co-occurrence floor was added, and
the gate's observer turned decay off. This block separates them for one seed;
the six diagnostic seeds are re-measured in `docs/GATE13-REMEASURE.md`.

**Decided 2026-12-15 (`docs/DECISION-GATE13-HORIZON.md`): Gate 13 runs to the
pre-registered 110-cycle acquisition endpoint.** The gate defaulted to
`SHORT_CYCLES = 120`, which reads ten cycles into the retention window
(cycles 110–149) even though the pre-registration asks for coverage at the end
of acquisition (cycle 110). The 120-cycle shipped reading is kept here as a
contrast; the 110-cycle reading is Gate 13's reading.

## Limits and next steps

- One seed, one stimulus, one build. No claim is made about the other five
  diagnostic seeds or the campaign seeds.
- The split describes the state the engine reads at the horizon, not the cause
  of every earlier cycle's path.
- Next: check whether the gate should define the asserted basis as predictions
  only or as all structure.
