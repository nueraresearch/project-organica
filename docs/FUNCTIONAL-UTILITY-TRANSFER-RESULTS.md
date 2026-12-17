# Functional-Utility and Transfer Experiment — Results

**Pre-registration:** `docs/FUNCTIONAL-UTILITY-TRANSFER-PREREGISTRATION.md`.
The pre-registered thresholds are unchanged: `0.05` nats for the success bar
and `0.05` nats for the Bayes-ceiling world-difficulty gate.

**Artifact:** `docs/functional_utility_transfer_replication.json` stores the five
raw per-seed JSON outputs. `python -m benchmarks.functional_utility_transfer_results --check`
checks both tables below against it.

## Original pre-registered run (seed 20261100)

Recorded before the replication below and left unchanged. The run uses the
corrected harness at 200 cycles with 110 formation cycles.

| Split | Organica log loss | Baseline log loss | Margin (baseline − Organica) | Positive rate | Ceiling headroom | Bar |
|---|---:|---:|---:|---:|---:|---|
| Withheld | 0.457319 | 0.961136 | +0.503817 | 0.125 | 0.723421 | PASS |
| Transfer | 0.405324 | 0.432079 | +0.026755 | 0.125 | 0.159696 | FAIL |

Overall pre-registered `success`: **false**.

## Post-hoc replication (not pre-registered)

**Date:** 2026-12-17. **Seeds:** 20261100–20261104 (n = 5).

This section is post-hoc. It adds no seed-level pre-registration, changes no
threshold, and changes no baseline grid. Each seed was run through the same
corrected harness, scorer, 110-cycle formation stream, 200-cycle world, tuned
bigram baseline and calibrated Organica back-off. The command was:

```bash
PYTHONHASHSEED=0 python -m benchmarks.functional_utility_transfer_experiment --seed <SEED> --cycles 200 --json
```

| Seed | Withheld margin | Withheld positive rate | Withheld ceiling headroom | Withheld bar | Transfer margin | Transfer positive rate | Transfer ceiling headroom | Transfer bar | Overall success |
|---|---:|---:|---:|---|---:|---:|---:|---|---|
| 20261100 | +0.503817 | 0.125 | 0.723421 | PASS | +0.026755 | 0.125 | 0.159696 | FAIL | false |
| 20261101 | +0.515575 | 0.125 | 0.733929 | PASS | +0.018933 | 0.125 | 0.148125 | FAIL | false |
| 20261102 | +0.495181 | 0.125 | 0.723351 | PASS | +0.020546 | 0.125 | 0.151633 | FAIL | false |
| 20261103 | +0.482924 | 0.125 | 0.694151 | PASS | +0.009582 | 0.125 | 0.143431 | FAIL | false |
| 20261104 | +0.515069 | 0.125 | 0.729034 | PASS | +0.004116 | 0.125 | 0.134469 | FAIL | false |

### Summary

- **Withheld margin:** range `+0.482924` to `+0.515575`, mean `+0.502513`,
  standard deviation `0.013852`. All 5 seeds pass the `0.05`-nat bar.
- **Transfer margin:** range `+0.004116` to `+0.026755`, mean `+0.015986`,
  standard deviation `0.009047`. All 5 seeds are positive, and 0 of 5 seeds
  reach the `0.05`-nat bar.
- **Label balance:** positive rate is exactly `0.125` on both splits for all
  5 seeds.
- **World difficulty:** withheld ceiling headroom ranges `0.694151` to
  `0.733929`; transfer ceiling headroom ranges `0.134469` to `0.159696`.
  Both headroom gates pass for all 5 seeds.
- **Overall success:** 0 of 5 seeds pass both pre-registered bars.

### Verdict

The transfer shortfall reproduces across independent seeds. The transfer margin
stays positive on every seed and stays consistently below `0.05` nats. The
withheld split clearly clears the bar, and both world-difficulty gates hold.
Therefore the shortfall is a **reproducible real limit of Organica on this task
and this bar**, not a single-seed or design artefact.

The spread across seeds also describes the bar. The mean transfer margin is
`+0.015986` nats, with a standard deviation of `0.009047` nats. The `0.05` bar
is about 3.1 times the mean and about 1.9 times the largest observed seed
margin. The highest seed is still `0.023245` nats below the bar. More seeds
would tighten the mean, but this spread gives no sign that the transfer effect
is being sampled near the bar. A claim of practical transfer on this task
would need a larger effect or a different task, not more seeds alone.

This verdict is limited to these 5 seeds, this compositional world family and
this corrected harness. It does not establish a limit on all Organica transfer.
