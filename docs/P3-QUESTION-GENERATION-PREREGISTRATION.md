# P3 Reversal — Does Question Generation Buy Held-Out Performance?

**A preregistered, multi-seed test of internal development and held-out task performance**

**Status:** frozen 2026-12-04, before any run of this protocol. Written against engine
`0.16.1` (commit `61237950781c`). No artifact exists yet; this document defines the
experiment whose artifact would be `docs/question_generation.json`.
**Scope:** Organica 1. This is a readout/ablation study, not an engine change.
**Preregistration rules:** the protocol below is committed before the run. A change after
the freeze is an addendum with its own date and does not alter the frozen text. The numbers
quoted in §2 are checked against `docs/verdicts.json` by
`tests/test_question_generation_prereg.py`.

---

## 0. What this test decides

Paper 07 reports that removing question generation **raised** the development measure in a
single seed on a single stimulus. That is one direction, one world, one seed, and one
measure — an inventory count. This test asks two questions that the original run could not:

1. **Does the reversal replicate across independent worlds?**
2. **Does it extend to a held-out task, or is it a property of the inventory measure only?**

The test compares the current mechanism (`FULL`, question generation on) with a clearly
specified alternative (`NO_QUESTIONS`, the question layer removed in-process) and a strong
simple baseline (a tuned co-occurrence / transition counter). It scores **both** internal
development and held-out task performance on independent worlds.

**What this test is not.** It is not a capability claim for Organica, not a claim that
question generation is useless in general, and not an engine change. The ablation is an
in-process subclass (rule 31); the `FULL` arm is the shipped engine. A positive or negative
result here is a direction for the next build, not a new engine finding.

---

## 1. The reversal being tested (P3)

Paper 07's P3 was *"Curiosity needs explicit questions"*, tested by the `NO_QUESTIONS`
colony. The preregistered direction was **harm**. The measured direction was the opposite.

| quantity | value | source |
|---|---|---|
| `FULL`, M5 at 3,000 cycles | **2.467** | `docs/verdicts.json`, P3 detail |
| `NO_QUESTIONS`, M5 at 3,000 cycles | **3.733** | `docs/verdicts.json`, P3 detail |
| Δ (`NO_QUESTIONS` − `FULL`) | **+1.266** | `docs/verdicts.json`, P3 detail |
| noise floor on M5 at 3,000 cycles | **0.033** (one item) | `docs/verdicts.json`, `noise_floor` |
| verdict | **REVERSED** | `docs/verdicts.json`, P3 |
| seed / stimulus | `20261023` / `lattice_L1` | `docs/force_matrix.json` |

The reversal is the largest in the campaign (38 times the one-item floor: 1.266 / 0.033). It is
also the cleanest intervention in the campaign: `NO_CONTRADICTIONS` de-weights a term in a
formula, and `ANTI_EIG` flips a ranking sign, but `NO_QUESTIONS` removes a layer entirely.
There is no naming gap between "the mechanism is disabled" and "the mechanism is absent".
Its question duty cycle (M2) is exactly `0.0000` by construction.

**Why P3 and not P2 or P5.** P2's intervention is a weight in a share-based formula, and the
paper itself flags that the colony de-weights rather than removes contradiction. P5's
intervention flips a ranking sign and its reversal is +0.366, smaller than P3's. P3's intervention is
the least ambiguous, the effect is the largest, and Paper 07 §5.2 names the exact follow-up:
*"an outcome that is not an inventory... a task within reach of the organism is required to
test attribution."* P3 also has a matched Phase K family (K1) whose matched-ablation interval
already contains zero, which gives this test a cross-check to reproduce.

---

## 2. The two readings, and the decision they force

Paper 07 §5 offers two readings of the reversals. Both are live, and they make opposite
predictions about a held-out task. This test is built to separate them.

**Reading A — the mechanism is mis-specified.** Question generation is capped at
`MAX_QUESTIONS = 6` per cycle, and the belief pool already exceeds its cap. Removing the
layer may release capacity rather than remove curiosity. On this reading the inventory rise
is real, but there is no held-out gain: the organism is not doing anything better, it is
spending less.

**Reading B — the measure and the architecture interact.** The development measure is an
inventory count. Question generation focuses attention, and a focused search discovers fewer
distinct structures but covers the ones that matter. On this reading removing questions
raises the inventory and **lowers** held-out performance.

The test's two co-primary differences encode the readings directly:

- **I** = `NO_QUESTIONS` − `FULL` on distinct structures at the development horizon.
  `I > 0` means the P3 reversal replicates.
- **E** = `FULL` − `NO_QUESTIONS` on held-out task performance.
  `E > 0` means question generation buys external performance.

The 2×2 below is the whole decision rule. It is committed before the run, and each cell
names the architectural decision it licenses.

| | **E > 0** (questions help held-out) | **E ≤ 0** (no held-out gain) |
|---|---|---|
| **I > 0** (reversal replicates) | **Reading B.** Questions cost inventory and buy held-out performance. Decision: **keep** question generation; the next change is a breadth-controlled development measure (a versioned engine change), not a mechanism change. | **Mechanism not load-bearing externally.** The inventory reversal is real but does not extend to held-out performance. Decision: do **not** expand the architecture; redesign question generation (Reading A) or retire it as a capability mechanism. |
| **I ≤ 0** (reversal does not replicate) | **Questions help both.** The one-seed reversal was unstable. Decision: **keep** questions and re-open P3 with a multi-seed replication; do not treat the single-seed reversal as a finding. | **Mechanism inert on both.** At this scale and world family, question generation changes neither inventory nor held-out performance. Decision: retire or redesign; no expansion. |

A cell is only claimed when both intervals are decidable against their noise floors. If
either is `INCONCLUSIVE`, the table is reported as `INCONCLUSIVE` and no decision is taken.

---

## 3. Frozen protocol

### 3.1 Arms (three, single variable)

| arm | what it is | role |
|---|---|---|
| `FULL` | the shipped engine, question generation on | current mechanism |
| `NO_QUESTIONS` | the same build; `NoQuestionsService` overrides `_form_theories_and_questions` to return no questions (the Phase K K1 subclass) | clearly specified alternative |
| `BEST_SIMPLE_BASELINE` | the tuned co-occurrence / temporal-transition counter of §5 | strong simple baseline |

Two references are run but are **not** arms and are not part of the primary comparison:

- **`CEILING`** — a rule-holder that knows the branch assignment. It must score the
  task ceiling; otherwise the scoring is broken.
- **`K0`** — a known-loss control: Phase K's K1 task, on which Organica scored `0.5923`
  against a baseline of `0.9360`. The pipeline must reproduce a loss there. If it reports a
  win, the pipeline cannot be trusted.

`FULL` and `NO_QUESTIONS` differ in **exactly one variable**: the question layer. Build,
seed, stimulus, cycle count, hash seed, and random stream are identical. The intervention
audit (§6, gate 3) verifies the variable actually moved.

### 3.2 World family and held-out design

The world is `branch_L2`: a set of `B` independent branches, each a four-tag entity, active
over its window. Each cycle emits eight events; each event is a pair of tags drawn from one
branch, and with probability 0.10 an event is a noise pair from a noise-only vocabulary.
Gold pairs are the within-branch pairs.

- **Development phase:** cycles `0 .. 2999`. `B − h` branches are active.
- **Held-out phase:** cycles `3000 .. 3499`. `h` new branches switch on at cycle 3000 and
  are never seen in the development stream. The development branches continue.
- **Held-out task:** the organism must incorporate the `h` new branches **online** during
  the held-out phase. The primary external score is F1 on the held-out branches' gold pairs
  at cycle 3499. The development stream contains no evidence of these branches, so the score
  measures whether the mechanism helps the organism find and cover novelty.
- **Branch count:** `B = 20`, `h = 4`, so 16 branches in development, above the
  `MAX_QUESTIONS = 6` question budget and above the `MAX_HYPOTHESES = 15` belief budget. The
  design audit (§6, gate 4) confirms the world presents more independent branches than the
  question layer can cover in a cycle, which is the condition under which "focusing" is
  supposed to matter (Paper 07 §5.1).
- **Calibration:** `B` is chosen on tuning worlds from the ladder `{20, 24, 28}` to satisfy
  the discriminativeness gate (§6, gate 1). If no ladder value passes, the study does **not** run.
  The chosen `B` is frozen before the held-out worlds are touched.

The independent unit is the **world (seed)**, not the cycle. Cycles within a world are not
independent observations, and the bootstrap resamples worlds.

### 3.3 Seeds and process control

All seeds are disjoint from every block recorded in `docs/stage_b_protocol.json`
(`seeds.consumed_blocks`):

| block | seeds | use |
|---|---|---|
| tuning | `20261400 … 20261405` (6) | calibrate `B`, the baseline grid, the noise floor, the gates |
| held-out | `20261406 … 20261419` (14) | the verdict |
| confirmatory | `20261420 … 20261429` (10) | a fresh rerun if a cell is claimed |

`PYTHONHASHSEED=0` in every process, so hash order is common-mode across arms. Tuning
worlds are never part of the verdict. A result computed on tuning worlds is calibration, not
evidence.

### 3.4 The ablation

`NO_QUESTIONS` is the Phase K `NoQuestionsService` subclass: it calls the parent's
`_form_theories_and_questions` and discards the question list, exactly as the K1 matched
ablation does. It changes no engine file. This is an in-process direction, consistent with
rule 31; the protocol does not claim it is the shipped engine's behavior.

---

## 4. Measures

### 4.1 Internal development (primary, `I`)

**Distinct structures at cycle 2999** — the item count, which is the scale-invariant form of
M5. The paper's own note says M5's floor scales with run length; the item count's floor does
not. M5 (per 100 cycles) is reported alongside for continuity with Paper 07, but the
verdict uses the count, because a one-item floor at 3,000 cycles is `0.033` and at 3,500
cycles it is `0.029`, while the item floor is exactly one item at any length.

`I = count(NO_QUESTIONS) − count(FULL)`, paired over held-out worlds. `I > 0` replicates P3.

### 4.2 Internal breadth control (supporting)

**Distinct-branch coverage at cycle 2999**: the number of development branches for which the
organism asserts at least one gold pair, divided by `B − h`. This is the
breadth-controlled measure Paper 07 §5.4 asks for. If `I > 0` but coverage does not move,
the reversal is an inventory artifact, not a change in what the organism covers.

### 4.3 Held-out task performance (primary, `E`)

**Held-out-branch F1 at cycle 3499**: precision and recall of the organism's asserted pairs
against the `h` held-out branches' gold pairs, combined as F1. A false positive is any
asserted pair that is not a gold pair (noise pairs and cross-branch pairs are false
positives). `E = F1(FULL) − F1(NO_QUESTIONS)`, paired over held-out worlds. `E > 0` means
questions help.

**Supporting:** held-out false-positive rate (asserted pairs that are not gold), and
held-out coverage (fraction of held-out branches with at least one asserted gold pair).
A score on a held-out branch that never appears is **not measurable**, never `0.0`.

### 4.4 The trace-derived criterion (`T1`)

A positive `E` can have two causes: question generation focuses on under-covered branches
(the hypothesis), or it changes capacity in a way that helps for an unrelated reason. The
audit trace separates them.

**`T1` — question targeting.** In `FULL`, the fraction of generated questions whose subject
is a branch with no asserted gold pair yet (an under-covered branch) must exceed the
fraction whose subject is an already-covered branch, by a margin frozen on tuning worlds.
If `T1` fails, a positive `E` is reported as **`NOT ATTRIBUTABLE`** to focusing, even if the
interval is above zero. This is a trace-derived criterion in the sense of rule 18: a
predicted-correct headline whose supporting evidence does not show the mechanism engaged is
not an attribution result.

`T1` is a criterion, not a diagnostic footnote. It can fail, and its failure changes the
verdict.

---

## 5. The baseline, and the grid it gets

Two baseline families, both independent of Organica's machinery — they count co-occurrences
and temporal transitions over the event text and nothing else.

| baseline | grid swept |
|---|---|
| **Online co-occurrence** (undirected, trailing window) | window ∈ {all, 300, 150, 75, 30} cycles × min_count ∈ {3, 5, 10} |
| **Temporal transition graph** (undirected, lookback of events) | lookback ∈ {1, 3, 5} events × min_count ∈ {3, 5, 10} |

For each world, the best configuration of each family on the **held-out-branch F1** is
selected, and the better of the two becomes `BEST_SIMPLE_BASELINE` for that world. As in
Phase K, the configuration is selected using the gold labels. That is deliberate and
generous to the baseline: it can only make a win harder to claim. The baseline sees the same
development and held-out streams and the same noise.

The baseline is compared to each arm separately. A mechanism effect (`E`) does not require
either arm to beat the baseline; a capability claim does. The two are reported separately,
and the decision table uses only the mechanism comparison.

---

## 6. Gates that must pass before the run

All six are checked on tuning worlds. If any fails, the study does **not** run, and the
failure is reported as a calibration failure; the design is revised in a new preregistration
rather than patched in place.

1. **Discriminativeness.** `BEST_SIMPLE_BASELINE`'s held-out F1 is below the `CEILING` by at
   least `0.10` and above the floor, so the task has headroom. At least one `B` in
   `{20, 24, 28}` satisfies this.
2. **Control can fail.** `K0` (Phase K's K1 task) reproduces Organica's known loss with this
   pipeline; the pipeline reports a loss when one exists.
3. **Intervention.** The question duty cycle `M2` is `0.0` in `NO_QUESTIONS` and `> 0` in
   `FULL`, on every tuning world, and the number of questions formed in `FULL` is `> 0`.
4. **Design.** The held-out branches have zero events in the development phase (checked from
   the generator's event log), `B > MAX_QUESTIONS`, `B − h > MAX_HYPOTHESES`, and every
   condition has a non-empty denominator.
5. **Noise floor.** The item-count floor and the held-out-F1 floor are measured from
   replicate `FULL` runs at the same seed and frozen (§7).
6. **`T1` measurable.** The trace exposes question subjects, and the under-covered-branch
   rate is non-degenerate on tuning worlds (not `0/0`).

The `CEILING` reference must reproduce the task's closed-form ceiling within tolerance. If
it does not, the scoring is broken and no gate below it is meaningful.

---

## 7. Noise floor and thresholds

Measured on tuning worlds only, frozen before held-out worlds are touched. Thresholds are
not recomputed on the judged run (rule 19).

- **Item-count floor:** run `FULL` twice at the same seed in separate processes; the floor is
  the **larger of one item and** the maximum absolute difference. The measure is discrete,
  so one item is the resolution floor even when replicate runs agree exactly. Paper 07
  measured `0.00` within process and one item between processes; the protocol uses the
  larger of the measured value and one item, not the assumption.
- **Held-out F1 floor:** score the same fitted model on two disjoint halves of a tuning
  world's held-out events; the floor is the absolute difference. Alternatively, replay
  `FULL` at the same seed; the floor is the larger of the two.
- **`T1` margin:** the under-covered-branch targeting rate's floor is measured from replicate
  `FULL` runs; the margin is frozen from tuning worlds.
- A difference counts as moved only if it exceeds the floor for its measure. A difference
  inside the floor is `INCONCLUSIVE`, not a null.

---

## 8. Uncertainty and the decision rule

- **Paired percentile bootstrap**, 10,000 replicates, over the 14 held-out worlds, resampling
  worlds (not cycles). The paired differences are computed within a world, so world-level
  scale differences cancel.
- **Multiplicity:** two co-primary measures (`I`, `E`). Bonferroni gives
  `α = 0.05 / 2 = 0.025` two-sided, so the decision interval is the **97.5%** percentile
  interval. Supporting measures are reported with the same interval but are not criteria.
- **Distributions, not just means.** Report the per-world differences' minimum, quartiles,
  median, maximum, and the number of worlds on each side of zero, beside the mean and the
  interval (rule 29). A stable headline does not substitute for a stable distribution
  (rule 16).
- **Decidability:** `I` is `REPLICATED` if its 97.5% interval lies wholly above the item
  floor; `NOT REPLICATED` if it lies wholly below `−floor`; otherwise `INCONCLUSIVE`. `E` is
  `GAIN` if its interval lies wholly above the F1 floor; `LOSS` if wholly below `−floor`;
  otherwise `INCONCLUSIVE`. `T1` is `PASS` or `FAIL` against its frozen margin.
- **`NOT INTERPRETABLE`** is kept distinct from `INCONCLUSIVE`: a world whose held-out
  branches produce no gold pairs, or an arm with an empty prediction set, is not measurable
  and is excluded from the paired means with its count reported.

---

## 9. Pre-committed terminal outcomes

The run reports, in this order:

1. `INTERNAL`: `REPLICATED` / `NOT REPLICATED` / `INCONCLUSIVE`.
2. `EXTERNAL`: `GAIN` / `LOSS` / `INCONCLUSIVE`.
3. `ATTRIBUTION`: `ATTRIBUTABLE` / `NOT ATTRIBUTABLE` (gated by `T1`).
4. `CAPABILITY`: each arm vs `BEST_SIMPLE_BASELINE` — `WIN` / `LOSS` / `INCONCLUSIVE`,
   reported separately from the mechanism comparison.
5. `CELL`: the 2×2 cell of §2, or `INCONCLUSIVE` if either co-primary measure is
   undecidable.

A `GAIN` with `T1 = FAIL` is reported as `GAIN / NOT ATTRIBUTABLE`, not as support for
Reading B. A `LOSS` with `T1 = FAIL` is reported as a loss but not attributed to the
focusing hypothesis.

### 9.1 What each outcome licenses

- **Reading B cell (I > 0, E > 0, T1 PASS):** keep question generation. The next change is a
  breadth-controlled development measure, versioned as an engine change and tested on the
  same worlds. Do not expand the architecture.
- **Mechanism-not-load-bearing cell (I > 0, E ≤ 0):** do not expand. Redesign question
  generation (Reading A) or retire it as a capability mechanism; the next block is a
  versioned engine spec, not another measurement.
- **Questions-help-both cell (I ≤ 0, E > 0):** keep questions; re-open P3 with a multi-seed
  replication. The single-seed reversal is not a finding.
- **Inert cell (I ≤ 0, E ≤ 0):** retire or redesign; no expansion.
- **Any `INCONCLUSIVE`:** no decision. The next step is a calibration or power fix, in a new
  preregistration, not a reinterpretation of the same run.

Each of these is a different decision, which is why the test is worth running (rule 30).

---

## 10. Limits

- **In-process ablation.** `NO_QUESTIONS` is a subclass, not a shipped build. The result is a
  direction for an engine decision, not an engine finding (rule 31).
- **One world family.** `branch_L2` is a synthetic branch world. The result is about this
  family, not about all stimuli. A second family is a separate preregistration.
- **Structural held-out score.** Held-out-branch F1 is a task score, not an inventory count,
  but it is still structural. A behavioural outcome is future work.
- **One scale.** 3,000 development cycles + 500 held-out cycles is one scale. The original
  reversal was measured at 3,000; a scale effect is not ruled out.
- **The baseline is simple.** A stronger baseline could change the capability verdict, but
  not the `FULL` vs `NO_QUESTIONS` attribution, which is within-organism and single-variable.
- **Two co-primary measures.** Bonferroni at 97.5% controls the family-wise error across
  them; the supporting measures are descriptive.

---

## 11. Artifacts and checks

- `docs/P3-QUESTION-GENERATION-PREREGISTRATION.md` — this document (frozen).
- `docs/question_generation.json` — the result artifact, stamped (engine version, commit,
  per-world predictions, scores, config, failures).
- `docs/QUESTION-GENERATION-RESULT.md` — the result, rendered from the artifact.
- `benchmarks/question_generation_test.py` — the harness (acquire, arms, world generator,
  baseline grid, scoring, bootstrap, gates).
- `tests/test_question_generation_prereg.py` — checks that the numbers quoted here match
  `docs/verdicts.json`, that the seed block is disjoint from `docs/stage_b_protocol.json`,
  that the 2×2 table has four cells and four decisions, and that the gate list contains the
  required controls. The checker is tested to fail when a number is mutated.

---

## 12. Freeze and amendment policy

The protocol above is frozen before the run. Any change after the freeze is an addendum
below this line, dated, with the reason and the affected gate named. The frozen text is not
edited to match a result. If the change alters a threshold, a seed, an arm, or the decision
table, the run restarts under a new preregistration; the old one is kept for the record.

<!-- Addenda appear below this line, newest last. -->

---

## Addendum A — 2026-12-14: the frozen test is superseded before any run

**Status:** the design in §0–§12 is **not run and will not be run**. No
`docs/question_generation.json` exists. This addendum records the pre-run audit, restates what
Phase K's K1 ablation already answers about held-out performance, and replaces the design with
the two-part study in §A.4. The frozen text above is unchanged. This is what §12 requires: a
change to an arm or to the decision table restarts the study under a new preregistration, and
§A.4 is that preregistration.

The audit was a reading of committed artifacts. It ran no cells.

### A.1 Why the held-out score cannot separate the two readings

**A.1.1 The internal score is a composite that sums the category the intervention deletes.**
M5 counts beliefs, questions, dreams and experiments (`benchmarks/discovery_report.py:125`).
The committed decomposition (`docs/discovery.json`) is:

| category | `FULL` | `NO_QUESTIONS` | change |
|---|---|---|---|
| beliefs | 16 | 18 | **+2** |
| questions | 11 | 0 | **−11** |
| dreams | 36 | 49 | **+13** |
| experiments | 11 | 45 | **+34** |
| inventory (M5 total) | 74 | 112 | **+38** |
| theories | 11 | 9 | −2 |
| investigations | 11 | 45 | +34 |

So the reversal is 38 items, and only 2 of them are beliefs. The arm that loses a layer gains
items because the layer's absence changes the chain below it: investigations are ranked from
questions **and** dreams (`organica/sleep_inquiry.py:148`), experiments are built one-for-one
from investigations (`organica/sleep_inquiry.py:215`), and every experiment stores an
`experiment_result` event back into memory (`organica/sleep_inquiry.py:327`). A count that sums
four categories cannot tell "the organism developed more" from "the inventory moved from one
category to another". Reading A of §2 predicted exactly this, and the frozen `I` could not test
it, because `I` is the same sum.

**A.1.2 The external score would not decide at the declared n.** §8 needs the 97.5% interval
of `E` to lie wholly above the held-out F1 floor. K1's matched ablation gives the width this
interval has at this effect size: per-seed SD 0.032588 (10 seeds, §A.2). At the 14 held-out
worlds of §3.3 the standard error is 0.008710, the 97.5% half-width is 0.019522, and the 80%
minimum detectable effect is 0.026852. The observed effect is 0.009485 — a factor of 2.8 below
what the design would need. The most likely outcome of the frozen run is `E = INCONCLUSIVE`,
and therefore `CELL = INCONCLUSIVE` under §9, after roughly 30 worlds × 2 arms × 3,500 cycles.
A design whose expected answer is "the interval is too wide" is not worth its build.

**A.1.3 `T1` tests a mechanism the engine does not implement.** `T1` asks whether questions
target branches with no asserted gold pair. But questions are formed from hypotheses over
temporal and frequency structure, after the belief layer and before the dream layer
(`organica/sleep.py:338`–`352`); no step in the loop reads branch coverage or the gold pairs.
The channel that does exist is question → conditional dream (`questions[:3]`) → investigation →
experiment → `experiment_result` event. `T1` would fail by construction on the frozen design,
and §4.4 turns that failure into `NOT ATTRIBUTABLE` — a decision about focusing that the
intervention cannot support. A criterion that cannot pass is not a criterion (rule 25c).

**A.1.4 The §1 numbers are a different build.** `docs/force_matrix.json` records
`git_commit ea8e6d2`, `git_describe v0.7.0-14`. The frozen document was written against engine
`0.16.1`. The 16/74 and 18/112 inventories are therefore a measurement of the v0.7.0 build, and
the replacement below cannot use them as a reproduction target. It is a replication of the
direction on the shipped build, not a reproduction of the numbers.

### A.2 What K1 already answers about held-out performance

K1 is the matched ablation the frozen §1 named as its cross-check. It ran the same task with
question generation on and off, at n=10 seeds, with the decision interval the campaign's own
Bonferroni rule fixes (98.33% across three families). From `docs/phase_k_results.json`:

| comparison | value |
|---|---|
| `FULL` held-out F1, mean of 10 seeds | **0.592314** |
| `NO_QUESTIONS` held-out F1, mean | **0.601799** |
| paired `FULL` − `NO_QUESTIONS` | **−0.009485**, 98.33% interval **[−0.032850, +0.014039]** |
| best simple baseline, mean | **0.935972** |
| paired `FULL` − best baseline | **−0.343658**, 98.33% interval **[−0.377256, −0.312293]** |

Per seed, `FULL` − `NO_QUESTIONS` is +0.038406, −0.044444, 0.0, −0.020790, 0.0, 0.0,
−0.016194, −0.067476, +0.036438, −0.020790: **2 wins, 5 losses, 3 ties** for the full system.

**What this answers.** On the K1 task, removing question generation does not measurably change
held-out performance. The interval contains zero at 98.33%, the sign is mixed across seeds, and
the removal is not better either. The external half of the P3 question is therefore already
measured, at the width that measurement has, and it comes back null — not in favour of questions
and not against them.

**What this does not answer.** K1 is one task family, one held-out entity and a 300-cycle
horizon; its ablation is an in-process subclass (rule 31). It says nothing about other tasks,
other stimuli, or the internal measure. It also cannot settle Reading A versus Reading B, because
both predict a null on a task where the organisation's held-out F1 sits 0.34 below a simple
baseline: at that level of task competence a small mechanism effect is not visible. That is a
sentence about the task, not about the mechanism.

### A.3 The audit's conclusion

The frozen design buys an internal score that is confounded by construction, an external score
that is already measured and would most likely come back `INCONCLUSIVE`, and a trace criterion
the engine cannot satisfy. It is adjusted by **replacement**, not by patching: S1 re-reads K1
(no cells), and S2 measures the one category that is not bookkeeping.

### A.4 The replacement — new preregistration

**Frozen 2026-12-14, before any cell of S2 runs.** Written against engine `0.16.1`.

**S1 — a zero-run re-reading.** §A.2 is S1: the external question is answered from
`docs/phase_k_results.json`, with no new cells. It is reported as a reading, not a result, and
it changes no verdict.

**S2 — the belief-count replication.** One question: when question generation is removed, does
the **belief count** move? If it does not, the P3 reversal lives entirely in the categories the
layer feeds, and it is bookkeeping. If it does, the reversal carries a non-bookkeeping change
and the next step is a mechanism test, not a measure change.

#### A.4.1 Arms, world and unit

| item | value |
|---|---|
| arms | `FULL` and `NO_QUESTIONS`, the same classes the campaign and Phase K use (`benchmarks/force_matrix.py`) |
| world | `lattice_L1`, design `L1_hub1_t3_disjoint`, unchanged: 216 events, 9 distinct events, 7 words, 3 triangles, experience period 9 cycles |
| rotation axis | 8 phase offsets, `0`–`7`; rotation `r` is `stream[r:] + stream[:r]` |
| horizon | 3000 cycles, the P3 horizon |
| engine seed | `20261023`, fixed; `PYTHONHASHSEED=0` |
| replicate | rotation `0` run twice, in separate processes, per arm |
| cells | 8 rotations × 2 arms + 2 replicate cells = 18 |

The unit of inference is the **rotation**, not a new world. The eight rotations are eight views
of one stimulus, so a result here is a statement about phase sensitivity on `lattice_L1`, not
about a world family. This is the limit §10 already set; it is restated because the rotation
axis is new.

A fixed stream under a fixed engine seed produced byte-identical counts on two different seeds
in a pre-freeze check, so the seed is not a live axis on this stimulus; the rotation is. The
protocol uses the axis that varies and says so.

#### A.4.2 Primary measure

The primary is the **number of distinct beliefs ever formed by cycle 3000** — an item whose id
was not seen in any earlier cycle. It is the same quantity M5 counts for that category, so it is
comparable with §1 and it is not a sum.

Secondary, reported beside it and never substituted for it: distinct theories, questions,
dreams, experiments and investigations; the M5 rate; and the whole §A.1.1 table recomputed on
the current build.

#### A.4.3 Gates

1. **Intervention.** `NO_QUESTIONS` forms zero questions in every cycle of every cell; `FULL`
   forms at least one question and has a non-zero question duty cycle.
2. **Rotation is live.** The eight `FULL` cells do not all return the same belief count. If they
   do, the axis is dead and the block is `VOID` (rule 13c).
3. **Paired completeness.** Every rotation has both arms.
4. **Reference arm alive.** Every `FULL` cell holds at least one belief and one theory in its
   final tenth of cycles.
5. **Floor is measurable.** Both replicate cells exist for both arms, and the floor is the
   larger of one item and the maximum absolute replicate difference on the primary.
6. **The endpoint is the claim.** The primary equals the belief entry of the same cell's M5
   decomposition, and the M5 total equals the sum of its four categories, for every cell.

If any gate fails, the block is `VOID` and no decision is taken. A `VOID` block measured nothing
about the question.

#### A.4.4 Decision rule

Paired differences per rotation, `NO_QUESTIONS` − `FULL`, on the primary; percentile bootstrap,
10,000 replicates, resampling rotations; **95%** interval, because there is one primary measure.

| condition on the interval, with floor `f` | label |
|---|---|
| lower bound `> f` | `BELIEFS_RISE` |
| upper bound `< −f` | `BELIEFS_FALL` |
| interval inside `[−f, f]` | `BOOKKEEPING` |
| anything else | `INCONCLUSIVE` |

#### A.4.5 What each label licenses

- **`BOOKKEEPING`.** The P3 reversal is a property of the composite measure. The next change is
  a versioned measure change — count beliefs, not the sum — and no architecture change follows.
- **`BELIEFS_RISE`.** Removing the layer adds beliefs. The next step is a mechanism test on the
  experiment-result feedback channel, not a capability claim: which part of the added belief
  supply comes from the added `experiment_result` events?
- **`BELIEFS_FALL`.** The layer protects the belief population. The same mechanism test follows,
  with the opposite sign, and the layer is not retired on the strength of the composite.
- **`INCONCLUSIVE` or `VOID`.** No decision. The remedy is a wider rotation axis or a second
  stimulus, in a new preregistration, not a re-reading of this block.

#### A.4.6 Artifacts and checks

- `benchmarks/p3_belief_replication.py` — the harness (`--measure`, `--finish`, `--render`,
  `--check`).
- `docs/p3_belief_replication.json` — the result artifact, stamped per cell.
- `docs/P3-BELIEF-REPLICATION.md` — the page, rendered from the artifact.
- `tests/test_p3_belief_replication.py` — checks the artifact's label against its own cells and
  floor, the gates, the arithmetic identity, and that the page restates the artifact; the
  checker is shown to fail when a number is mutated.
- This addendum is checked against `docs/phase_k_results.json` and `docs/discovery.json` by
  `tests/test_question_generation_prereg.py`.

#### A.4.7 Limits

- **One stimulus, one family.** `lattice_L1`, three triangles on one hub, a repeating experience
  of period 9 cycles. A repertoire cannot grow in a world that does not change, so the horizon
  is not the constraint on the count; the stimulus is.
- **Rotation is phase, not worlds.** Eight offsets of one stream. The result transfers to other
  stimuli only by a new preregistration.
- **In-process ablation.** `NO_QUESTIONS` is a subclass, not a shipped build (rule 31).
- **One horizon.** 3000 cycles. Dreams and experiments in the `NO_QUESTIONS` arm were still
  growing at the end of the v0.7.0 campaign, so the downstream categories are measured at one
  point on a rising curve and are reported as such.
- **The belief count is still a count.** It says how many beliefs the organism formed, not
  whether they are right. No held-out score is computed here; the external half is S1.

