# External-outcome design brief — the one test Papers 03 and 04 both need

**Status: DESIGN — NOT FROZEN, NOT RUN, NO SEED ALLOCATED, NO GRANT.**

A design brief, not a preregistration and not a result: it fixes what the test would be, what
each outcome licenses and what it costs, so a protocol can be written and frozen from it.
Nothing here allocates a seed, freezes a block, authorizes a cell or records a result; a
preregistration built from it is a separate act, and permission to run is a separate dated
decision. Every number is read from an artifact named in §10 or derived by the arithmetic
shown.

## 1. The question

**Does the motivational layer buy an advantage on an outcome the engine does not compute?**
The outcome is a held-out behavioral score — predictions about structure the organism was not
trained on — not the engine's inventory of discovered structures.

Three narrowings are part of the question, not limitations added later. **Not a transfer
claim:** nothing here measures whether knowledge from one world improves a score on another
family, and the acquisition study's stop before measuring transfer is untouched. **Not an
intelligence claim:** three synthetic task families cannot support a wider claim, and the
design says so before the run. **Not a claim about the mechanisms in general:** a result is
about these mechanisms, in this engine, on this stimulus, at this scale.

## 2. Why one test serves both papers

Papers 03 and 04 make separate claims whose shared, load-bearing claim is the one above: Paper
03 states it for contradiction, question generation and expected information gain; Paper 04
for dream-generated candidates. Both report the internal direction as measured and opposite
the proposal (Paper 07 §4's Tier-1 matrix) and both state that the internal result is silent
on the external question. One external test with matched ablations answers both, because the
ablation each paper needs sits in the same block. Neither claim is a demonstrated efficacy
claim, so none is required: the publishable outcome is the decision the result licenses, and
**NO DETECTABLE EFFECT is a result**, not a failure of the design.

| Paper | What it needs | What would falsify its claim |
|---|---|---|
| **03** | an external advantage attributable to a measured mechanism, with a mechanism-off control | a pre-committed **REVERSED** primary result: the direction would be opposite the proposal externally as well as internally. **NO DETECTABLE EFFECT does not falsify it** — it narrows it, which the claim already concedes |
| **04** | the same advantage, plus whether candidate **content** matters against candidate **count** | `NO_DREAMS` scoring better than `FULL`, or a matched random-candidate control that reproduces `FULL`'s advantage: the layer would not be load-bearing here, or its products would be indistinguishable from ungrounded candidates |

## 3. The task: a partially observable probe world

A **probe world**: each cycle offers candidate cues, only some visible by default, and the
organism may spend a **probe budget of at most 3 cues per cycle** to reveal the rest.

- **Scored.** Primary: held-out **next-event log loss** (lower is better) on transitions
  observable only through probing. Secondary: held-out **branch accuracy** on the same pairs.
- **Why questions become load-bearing.** The world has **more independent branch points than
  the belief layer can hold:** the layer is capped at `MAX_HYPOTHESES = 15`
  (`organica/sleep.py:96`; Paper 07 §6), so a cycle exceeding the cap forces a choice of which
  branches to pursue. Choosing is question generation; the probe budget is how choosing is
  spent. A world inside the cap cannot make the layer load-bearing, because the cap does not
  bind.
- **The one manipulated variable** is the budget **allocation rule** — which cues are probed —
  not its size. Every arm spends 3 per cycle except the probe-blind control, which spends 0 by
  construction, so question generation changes *where* the budget goes and a budget-size
  effect cannot pass for a mechanism effect.
- **Not** another admission variant, not a family picked after results, and not a Phase K
  re-scoring. Phase K's tasks are ones the organism loses by a wide margin (K1 0.5923 against
  0.9360, K2 0.4111 against 0.9846, K3 0.0000 against 0.8578; Paper 07 §4.6), and that margin
  masks a mechanism effect.

### 3.1 The calibration band

Phase K cannot attribute anything because the organism is out of reach there. So this design
requires a calibration band, demonstrated *before* the confirmatory block, and **the block
does not run if it fails:** the tuned baseline (§5) must land **between 0.50 and 0.80 on the
primary outcome** (held-out accuracy-equivalent, 0–1) — below 0.50 the task is too easy for a
mechanism effect to show, above 0.80 the organism is out of reach and the block is Phase K
again. At least one arm must sit strictly inside the band, so a degenerate task cannot satisfy
it; the band is calibrated on design cells with their own seeds, never on confirmatory seeds,
and those seeds are spent and recorded. The band is a design requirement, not a criterion:
**failing it means the task was not built, not that a hypothesis was rejected.**

## 4. Arms, controls and the gates that validate them

Six arms, one variable each, on the same engine, stimulus and seeds:

| Arm | Intervention | Exactly what it changes |
|---|---|---|
| `FULL` | none | reference; question generation allocates the budget by expected information gain |
| `NO_QUESTIONS` | question-generation layer absent | no selection: the budget is spent in default order. **Not** a budget of zero |
| `NO_CONTRADICTIONS` | contradiction **de-weighted in the confidence formula** | the raw count is unchanged; the arm does not remove contradictions and is named for de-weighting (Paper 07 §2) |
| `NO_DREAMS` | dream generation removed | the beliefs dreams would have built from are absent too, so the loss exceeds the dream count (Paper 07 §4.5) |
| `RANDOM_PROBE` | budget of 3, allocated uniformly at random | separates **which cues** are probed from **how many**; the matched random-candidate control Paper 04 §3 records as missing |
| `PROBE_BLIND` | budget of 0 | the layer is present and cannot act: existence versus use |

**Controls, each able to fail:**

- **K0 — the known-loss control.** The Phase H held-out next-event task reruns through this
  harness, where Organica's loss is known: **0.412605 against 0.504039**
  (`docs/PHASE-K-PREREGISTRATION.md` §5). An Organica **win** on K0 means the harness is
  broken and the campaign **does not run**; K0 is excluded from the multiplicity adjustment
  and from every claim.
- **The ceiling check.** A synthetic perfect model must score 0 held-out log loss and 1.0
  branch accuracy; a metric a perfect model cannot reach is broken.
- **The perturbation-actually-varied gate**, checked before any cell: question duty cycle > 0
  in `FULL` and exactly 0 in `NO_QUESTIONS`; probe-spend fraction equal in `FULL` and
  `RANDOM_PROBE`; contradiction survival different in `FULL` and `NO_CONTRADICTIONS`; zero
  probes in `PROBE_BLIND`. A failure means the intervention did not happen, so the run is
  unrun, not null.
- **The denominator gate.** Every arm needs a non-zero held-out pair set; **a zero-denominator
  ratio is NOT MEASURABLE and is excluded — never reported as 0.0** (rule 13(b)).
- **The live-axis check.** Identical scores at every budget are a measurement defect, not a
  null (rule 13(c)).
- **Observer neutrality.** If instrumentation captures allocation, observer-on and
  observer-off are compared on identical presence, windows and assertions; a difference is
  `OBSERVER NOT NEUTRAL` and no conversion claim follows (rule 17(c)).

## 5. The tuned strongest simple baseline

The comparator is a **probe-blind co-occurrence counter**: it counts within-cycle cue
co-occurrence over the visible stream, spends its budget uniformly at random, and predicts the
next event from those counts. It has no belief layer, questions, contradiction or dreams.

**It receives the tuning advantage (rule 11)**, swept over a declared grid with its **best**
configuration per seed used:

| Baseline parameter | Declared grid |
|---|---|
| trailing window (cycles) | `{all, 300, 150, 75, 30}` |
| `min_count` | `{3, 5, 10}` |
| decay (half-life, cycles) | `{none, 600, 300}` |

That is **15 window × count configurations × 3 decay settings = 45 per seed** — a superset of
Phase K's 15 co-occurrence configurations (5 windows × 3 counts) and 9 temporal-graph
configurations (3 lookbacks × 3 counts), 24 per seed, because the decay axis is added
(`docs/phase_k_results.md`). The statistic is `Organica − best simple baseline` per seed,
against the **better** of the probe-blind co-occurrence counter and a temporal-transition
counter. **Selection uses a tuning split disjoint from evaluation**, by the baseline's own log
loss. **The 98.33% paired interval's lower bound must clear zero for ADVANTAGE**, not the
point estimate (§6). **A benchmark's headroom is not a learner's margin:** the
ceiling-to-baseline gap is not a capability result and is not reported as one (rule 25(b)).

## 6. Pre-committed outcomes and the decisions they license

Four buckets, committed before the block, each with the **different** decision it licenses
(rule 30). Intervals are **98.33% paired percentile intervals** (Bonferroni across three
families — questions, contradiction, dreams: α = 0.05 / 3 = 0.016667 two-sided, so 1 −
0.016667 = 98.33%; Phase K's construction, `docs/PHASE-K-PREREGISTRATION.md` §4), 10,000
paired bootstrap replicates over 12 per-seed differences.

| Outcome | Exact criterion | The decision it licenses |
|---|---|---|
| **ADVANTAGE** | the 98.33% interval for `Organica − best simple baseline` lies **wholly above zero** (better held-out log loss) **and** one mechanism ablation's interval excludes zero in the predicted direction | preregister a fresh confirmation at larger n on new worlds; the only bucket licensing a mechanism claim, and only for the mechanism whose ablation interval excluded zero |
| **NO DETECTABLE EFFECT** | the interval contains zero and is narrow enough to exclude the pre-committed minimum effect δ (fixed in the protocol, not after the run) | retire the external-advantage claim for these mechanisms **on this task** and publish the null as a result; **do not design V2**; no confirmation is launched |
| **REVERSED** | the interval lies **wholly below zero** | raise the measure question, not a mechanism tweak: re-score the same cells on a breadth-controlled measure (Paper 07 §5, Reading B) before any engine change |
| **NOT MEASURABLE** | any gate in §4 failed: baseline outside 0.50–0.80, a zero held-out denominator, an identical score at every budget, an observer that changed behavior, or K0 not reproducing the known loss | fix the instrument and register a new block; **no claim in either direction** — a zero-denominator ratio is excluded, not reported as 0.0 |

## 7. Seeds, noise floor and reliability

- **12 fresh seeds per arm**, paired across arms, on a declared block this brief does **not**
  reserve; the reservation is the preregistration's. Twelve is the confirmatory size because
  the interval, not the point estimate, is the claim.
- **The noise floor is measured on this build (0.16.0) before the block**, not assumed:
  exactly **0.00** within a process for every metric, and a cross-process floor measured in
  the design band as Phase K measured its own (a 0.033 rate spread on M5 at 3,000 cycles). **A
  delta counts as moved only if it exceeds the floor for its metric**, and a floor from
  another build is not this build's floor (rule 31(a)).
- **No re-scoring after the run:** the primary outcome, buckets, band, δ and interval are
  fixed before the first confirmatory cell; a change is a dated, disclosed amendment, never
  silent.

## 8. Compute cost

Cost is priced from two measured facts, arithmetic shown: **0.063806 s/cycle mean** (min
**0.054242**, max **0.074053**) on 0.16.0 across ten design-block cells on a 4-CPU VM
(`docs/stage_b_cost_estimate_0.16.0.json`); and **two-worker parallel efficiency 0.994** from
the same artifact's method, **not re-measured for this design**, so wall hours are an estimate
at that constant and only seconds per cycle are a measurement.

| Block | Cells | Cycles | Serial hours | Wall hours at 4 workers |
|---|---:|---:|---:|---:|
| Design / calibration band (4 configurations × 6 design seeds) | 24 | 72,000 | 1.28 | 0.32 |
| Confirmatory (6 arms × 12 seeds) | 72 | 216,000 | 3.83 | 0.96 |
| **Total** | **96** | **288,000** | **5.10** | **1.28** |

Checkable: 24 × 3,000 = 72,000 and 72 × 3,000 = 216,000 cycles; 288,000 × 0.063806 s = 18,376
s = 5.104 h; wall hours divide by 4 × 0.994 = 3.976, so 5.104 / 3.976 = 1.284 h. At the rate's
measured minimum and maximum the total spans **4.34–5.92 serial hours** and **1.09–1.49 wall
hours**. **The baseline fits are negligible and not measured here:** the 45 configurations per
seed per family are integer counts over the same streams, not simulations. **Not priced:**
money — no monetary cost, machine or cluster is claimed.

## 9. What this would not establish

- **Not attribution alone.** ADVANTAGE licenses a confirmation, not a mechanism claim, which
  also needs the ablation interval to exclude zero in the predicted direction and the
  confirmation to reproduce it.
- **Not generalization beyond these worlds.** Four-tag synthetic worlds with a probe budget of
  3 do not stand for natural environments; a result is about this task family.
- **Not a content claim from a count claim.** If `FULL` beats `PROBE_BLIND` while
  `RANDOM_PROBE` matches `FULL`, the result is about the budget, not about which candidates
  the questions or dreams produced.
- **Not transfer, intelligence or human-like learning.** None is measured and none is implied
  by a positive result.
- **Not a reason to design V2.** V2 stays reserved for a mechanism-driven architectural
  redesign (ROADMAP decision, 2026-11-14); no outcome here licenses one.
- **A null is not a refutation.** `NO DETECTABLE EFFECT` narrows the hypothesis to this task
  and scale; it is not evidence of absence.
- **What a positive result would still need.** Before it is believed: the interval's lower bound
  clears zero on fresh worlds, the perturbation gate fired, and K0 reproduced the known loss.

## 10. Provenance

- The internal direction and its disclosures: `papers/07_architecture_predictions_reversed.md`
  §2, §4.5, §4.6, §5 and §6.
- The claims under test: `papers/03_curiosity_through_contradiction.md` §2 (*what the
  current evidence permits*) and §3 (*falsifiable next test*), and
  `papers/04_dream_driven_structural_exploration.md` §2 (*evidence status*) and §3
  (*evaluation needed*).
- The acquisition study's stop before measuring transfer: `papers/01` §4.10.
- The baseline grid and configuration counts, the interval and K0: `docs/PHASE-K-PREREGISTRATION.md`
  §3 (the two baseline grids), §4 (Bonferroni, 98.33%) and §5 (K0, 0.412605 vs 0.504039);
  the measured result is `docs/phase_k_results.md`.
- The belief cap: `organica/sleep.py:96` (`MAX_HYPOTHESES = 15`), named in Paper 07 §6.
- The measured cost and efficiency: `docs/stage_b_cost_estimate_0.16.0.json`.
- The rules followed: `AGENTS.md` rules 11, 13(b), 13(c), 17(c), 19, 25, 30 and 31(a).

