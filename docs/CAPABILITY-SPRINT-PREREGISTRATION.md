# Capability sprint — retrieval/ranking change (pre-registration)

**Status:** committed **before** the run. Do not edit §1–§7 to match a result;
amend and disclose instead (`AGENTS.md` rule 30).

**Date fixed:** 2026-12-04.

## 1. The question

After frozen acquisition on the compositional world, does ranking the
organism's raw temporal edges by **relation-family separation** recover the
world's law edges at higher precision, at the engine's admission budget, than
the engine's own count ranking and two simple baselines?

## 2. Why this question, and not a bigger one

The acquisition campaign's finding is not that the world's relations were
absent. On every inspected seed **112 of 112** world edges were present in raw
temporal memory, while the asserted structure held **0–3**. The loss is in
retrieval and ranking, not in memory. `docs/GATE13-RANKING-CRITERION.md`
measured every per-tag frequency formula the engine could build and closed that
route, and named the remaining direction as a **relation-level** discriminator.

The compositional world separates the two relation families cleanly: the law
only transitions between cells that differ in one factor, so a law edge joins
tags from two **different** cells, and those tags never co-occur inside one
event. The substrate already stores the families in different tables
(`cooccurrences` vs `precedes`).

## 3. The task and the held-out split

* **World:** the compositional world of `benchmarks/acquisition_compositional.py`
  (16 tags, four cells, a flip-exactly-one-factor law, tag-to-cell mapping
  randomised per world).
* **Acquisition:** the frozen engine runs warm-up and acquisition
  (cycles 0–109) with the withheld combination removed from training.
* **Candidate set:** the organism's own `precedes` edges (`temporal_edges`).
* **Ground truth:** the world's **law edges** — every ordered tag pair whose
  target cell flips exactly one factor. This is scoring-side information; no
  ranker receives the tag-to-cell mapping.
* **Held-out unit:** a **world**, never a cycle. Hyperparameters are chosen on
  `TUNING_SEEDS` and the verdict is read on the disjoint `HOLDOUT_SEEDS`. If
  the gate passes, the treatment is re-run on disjoint `CONFIRMATORY_SEEDS`.

## 4. The primary score, locked

**Precision at the admission budget B = 40** — the documented Layer-1 budget
in the acquisition record — over the world's law edges. Precision is the metric
the Gate-13 ranking audit reported, and it is the one the bottleneck is stated
in. Secondary budgets: 20 and the current engine cap. Coverage of the law edges
is reported beside precision because the acquisition gate is a coverage gate.

## 5. Conditions

| condition | what it is |
|---|---|
| `frozen_count` | the engine's own admission ranking (`temporal_count`). **Control.** |
| `structural` | **Treatment.** Order the same candidates by relation-family separation — an edge whose endpoints never co-occurred in an event first — then by temporal count. Fixed before the run; not tuned. |
| `transition_counting` | best of `{count, ratio, cosine, pmi}`, selected on the tuning worlds. A tuned frequency baseline. |
| `graph_retrieval` | best of `{Adamic-Adar on the temporal graph, Adamic-Adar on the union graph, 2-hop common neighbours, 2-step walk}`, selected on the tuning worlds. A graph baseline. |

No engine file is edited. The treatment is a change of **ordering** over the
same candidate set, implemented in the benchmark layer.

## 6. The gate

Read on the held-out worlds only:

1. the treatment's mean precision@40 exceeds **each** baseline's by at least
   **0.10**;
2. the **99%** bootstrap lower bound of the paired difference
   (treatment − baseline), resampling **worlds**, is above **0** for each
   baseline;
3. the **control fails**: the frozen count ranking's mean precision@40 is below
   **0.50**. If the control cannot fail, the harness measured nothing and no
   result is reported.

The gate is judged whole (`AGENTS.md` rule 14). A stable headline number is not
a substitute for a criterion that failed.

## 7. The decision the result licenses

* **Pass:** re-run the treatment on the fresh confirmatory seeds and report the
  confirmatory interval. A pass licenses a *readout* change and a follow-up
  engine-change decision; it does **not** license an engine edit (rule 12).
* **Fail:** report the per-world breakdown (candidate generation, ranking,
  evidence threshold, calibration) and choose **one** follow-up intervention.
  A negative result is a result.

## 8. What this cannot establish

* It does not show that the engine's **asserted** structure would improve. The
  engine is frozen; the finding is at the candidate/readout level.
* It does not establish transfer, generalisation to new tag mappings beyond the
  held-out worlds, or anything about intelligence.
* It does not re-score the acquisition campaign's Gate 13. A readout-level
  coverage number is not an asserted-structure coverage number.

## 9. Reproduction

```bash
python -m benchmarks.capability_sprint            # the sprint, all seeds
python -m benchmarks.capability_sprint --holdout 12
```

Artifact: `docs/capability_sprint.json` (stamped with the engine build).
