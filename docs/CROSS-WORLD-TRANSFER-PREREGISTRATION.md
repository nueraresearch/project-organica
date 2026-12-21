# Cross-World Transfer Experiment — Pre-Registration

**Status:** protocol. Not a build result, not an outcome. No cell has run.
**Engine:** frozen at `v0.9.0` / `audit-trace-v1`; nothing here changes it.

## 1. What the 5-seed replication showed

`docs/FUNCTIONAL-UTILITY-TRANSFER-RESULTS.md` records the replication on seeds
`20261100`–`20261104` (200 cycles, 110 formation cycles, 0.05-nat bar):

- Withheld margins: `+0.482924` to `+0.515575` (5/5 pass).
- Transfer margins: `+0.004116` to `+0.026755` (5/5 positive, 0/5 pass).
- Both headroom gates pass on every seed.

The gap is **temporal retention transfer**: Organica beats the tuned bigram by
~0.50 nats on withheld acquisition events, but the advantage shrinks to
~0.004–0.027 nats on the transfer split, which is the same law at later
cycles (150–199). The structure that helps on withheld combinations does not
consolidate into a reusable advantage over time. This pre-registration tests a
harder case: does the learned structure transfer across **different surface
realisations of the same law**?

## 2. Question

Does a predictor built from Organica's temporal memory, trained on one
compositional world, score better than a tuned bigram on a **second**
compositional world whose tag-to-cell mapping and held cell differ, when both
predictors are trained only on the first world?

## 3. Fixed design

- **Training world:** compositional world, seed `20261100`, 110 formation
  cycles (cycles 0–109). The engine sees no event from the transfer world
  during formation.
- **Transfer world:** compositional world, seed `20261101`. Its tag-to-cell
  mapping and held cell differ from the training world (verified by comparing
  `cell_tags` and `held_cell`).
- **Formation rows:** training world's acquisition events (trainable only),
  exactly as in `functional_utility_transfer_experiment.py`.
- **Transfer rows:** transfer world's withheld events (the held cell's
  flip-P transitions), which are absent from the training stream of *both*
  worlds. If the withheld set is empty on the transfer world, the block is
  `VOID`.
- **Organica readout:** temporal edges with back-off `alpha = 256.0`.
- **Baseline:** tuned bigram on `BIGRAM_GRID`, selected on the last 15
  formation cycles of the **training** world and refit on all its formation
  rows. The baseline is trained on the training world only, so both learners
  face the same out-of-distribution transfer world.
- **Score:** mean pairwise log-loss in nats, word-level tags,
  `exclude_self=True`. Lower is better.

## 4. Success threshold (fixed now)

Let `margin = baseline log loss − Organica log loss` on the transfer world's
withheld events.

- **Success:** `margin >= 0.05` nats.
- The 0.05-nat bar is the project's existing benchmark headroom gate. It is
  fixed here before any run.

## 5. Design-limit checks (reported, not used to move the threshold)

- **Headroom:** the Bayes ceiling on the transfer world must beat the tuned
  bigram by at least 0.05 nats, or a null is a design limit, not evidence
  about Organica.
- **Label balance:** positive rate on the transfer withheld split must equal
  `0.125` (2 positives over 16 tags), or the split is not comparable.
- **Empty split:** a split with zero scored pairs is "not measurable," never
  reported as a zero margin.

## 6. Seeds

- Training world seed: `20261100` (fixed).
- Transfer world seeds: `20261101`, `20261102`, `20261103`, `20261104`,
  `20261105` (5 seeds), one run per transfer world against the same training
  world. This isolates transfer-world variation while holding the learner fixed.
- Determinism rerun: training world `20261100` + transfer world `20261101`,
  run twice in separate processes.

## 7. Gates — frozen

| gate | what it checks |
|---|---|
| **G1 `worlds_differ`** | Training and transfer worlds have different `cell_tags` and different `held_cell`. |
| **G2 `transfer_split_non_empty`** | The transfer world's withheld split has > 0 scored pairs. |
| **G3 `label_balance`** | Positive rate on the transfer split is 0.125. |
| **G4 `headroom`** | Bayes ceiling beats tuned bigram by >= 0.05 nats on the transfer split. |
| **G5 `seeds_live`** | Margin varies across the 5 transfer worlds. |
| **G6 `determinism`** | Replicate of seed pair 20261100/20261101 reproduces the margin. |

A gate that fails makes the block `VOID`.

## 8. Decision rule

- If all gates pass and margin >= 0.05 on at least 4 of 5 transfer worlds:
  `CROSS_WORLD_TRANSFER`.
- If all gates pass and margin < 0.05 on at least 4 of 5: `NO_CROSS_WORLD_TRANSFER`.
- If headroom fails: `DESIGN_LIMIT`.
- Otherwise: `INCONCLUSIVE` or `VOID`.

## 9. Limits

- One training world. The learner is fixed; only the transfer world varies.
- The baseline is trained on the training world only. A baseline retrained on
  the transfer world would be a different experiment.
- Tag names are shared across worlds but map to different cells, so this tests
  surface-invariant structure, not tag memory. Organica has only tag-level
  temporal edges, so a null is expected unless structure is more abstract than
  counts.
- In-process treatment, not the shipped build (rule 31).

## 10. Artifacts (planned)

- Harness: `benchmarks/cross_world_transfer_experiment.py`.
- Artifact: `docs/cross_world_transfer.json`.
- Tests: `tests/test_cross_world_transfer_experiment.py`.

No engine file, seed, cell, verdict or measurement changes. No run performed.