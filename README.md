# Project Organica

> ### What this project is doing now — 2026-12-04
>
> **Version 0.16.0 is the published record** (`v0.16.0`, tagged 2026-12-04; Zenodo
> version DOI `10.5281/zenodo.24815247`, concept DOI `10.5281/zenodo.24815245`). The
> package version in this tree is **0.18.0**, unreleased work on top of it;
> `CITATION.cff` names that tree version, per
> [`docs/CITATION-VERSION-POLICY.md`](docs/CITATION-VERSION-POLICY.md).
>
> **Current mechanism record (2026-12-21):** V2 subject-side causal sufficiency
> (`SUBJECT_SIDE_SUFFICIENT`), durable-removal regeneration
> (`RECREATION_REQUIRED`), and regeneration source (`NEW_EVIDENCE_REQUIRED`).
> See the [academic assessment dossier](docs/ACADEMIC-ASSESSMENT-DOSSIER.md) and
> the [next pre-registration proposal](docs/CAUSAL-SUFFICIENCY-REGENERATION-DOSE-PREREGISTRATION-2026-12-21.md)
> (proposal only, not approved and not run).
>
> **The live study is PAUSED** at 5,396 sleep cycles and stays paused. **V2 is not
> cut**, and **V2–V5 are not run**.
>
> **The acquisition campaign is COMPLETE — it stopped at its own gate (2026-10-28),
> and its first diagnosis is superseded.** Its endpoint was audited — seven defects, all confirmed
> against the code — and the benchmark was rebuilt around a **compositional task**
> whose gate passes (+0.1035 nats over the strongest simple baseline, 99 % interval
> [+0.0996, +0.1074], 30 independent worlds). The frozen engine then **failed the
> preregistered acquisition gate on every inspected seed**: it asserted **0–3 of 112**
> world edges while its raw memory held **112 / 112**. The first reading blamed the
> `MAX_PREDICTIONS = 20` cap — but that is **not the deepest cause**: the shipped
> cap is now **112**, and the project's own record states the failure is a
> **precision limit, not a capacity limit** (`CHANGELOG.md`, 2026-10-28; Gate 13:
> precision never exceeds **0.3438** at any budget under either allocation rule).
> **Transfer was not measured, and it is not a transfer failure.** Pre-registration
> (Revision 3, Amendment 3):
> [`docs/ACQUISITION-EXPERIMENT-PREREGISTRATION.md`](docs/ACQUISITION-EXPERIMENT-PREREGISTRATION.md);
> audit record: [`docs/ACQUISITION-ENDPOINT-AUDIT.md`](docs/ACQUISITION-ENDPOINT-AUDIT.md).
>
> **The audit build is FINISHED, TAGGED and FROZEN (2026-10-28).** A1–A7 are all
> met, the three probe arms are regenerated, and the instrumentation is tagged
> **`audit-trace-v1`**. **The freeze holds the criteria, not the implementation:** no
> criterion was added or relaxed after the tag, but the instrumentation may still be
> *fixed* if it is found wrong, and it has been — a diagnostic dimension was added in
> `bcd7c7e` (2026-11-24). The package version was left untagged at that freeze and was
> released later as **`v0.10.0`** — `audit-trace-v1` marks the instrumentation, not a
> release.
>
> **Superseded readings.** The V1 synthesis's forward look toward a plasticity study is
> **superseded (2026-10-26)** by the acquisition experiment as the center of the project. The
> Phase L characterization stands as written. `ROADMAP.md` describes the project's earlier
> structure and is superseded for planning purposes by this banner and by the pre-registration
> above.

> **Where the project stands, in one paragraph (2026-10-26).**
>
> *Organica demonstrably changes its internal structure as experience and curriculum change.
> Under one tested pressure axis, later structures can abruptly displace earlier ones. The
> project has built a strong instrument for auditing surviving state and implemented decisions.
> It has not yet shown that these structures yield useful knowledge or positive transfer; the
> acquisition benchmark's first run did not change that — on a compositional task with a
> genuine generalization gap, the frozen engine asserted almost none of the world's relations
> and lost to simple transition counting. The benchmark is sound, the obstacle is measured rather than
> hypothesised — a precision limit, not a capacity limit — and the organism is not yet
> able to use it.*

> **A developmental-structure engine.**
> Growing intelligence from memory, structure, sleep, curiosity, and experimentation rather than pre-trained weights.

```bash
git clone https://github.com/nueraresearch/project-organica.git
cd project-organica
python build.py          # builds an organism from nothing -- ~30 seconds
```

**No dependencies. No GPU. No API keys. Python 3.11+ is the only requirement.**

📘 **[Getting Started](GETTING-STARTED.md)** — the guide for a first-time reader
🧬 **[V1 Synthesis](docs/V1-SYNTHESIS.md)** — what Organica 1 established, what it did not, and the question it leaves open
📕 **[Owner's Manual](docs/USER-MANUAL.md)** — operating the organism and research campaigns
🔬 **[The Organica Challenge](CHALLENGE.md)** — the replication protocol
⚖️ [Apache 2.0](LICENSE) · 📌 [Cite this](CITATION.cff)

---

## What this project is for

**The objective is explainable AI. It is not a general-intelligence claim, and
it is not an AI that competes with the systems it critiques.**

Most of what is sold as explainable AI explains a decision *after* the fact: a
saliency map over a prediction, a feature attribution, a transcript of reasoning
that another opaque process produced. Those are descriptions of a decision
that has already been made. The problem this project is for sits one level
down: **an AI whose decisions are explainable because the decision-making is
inspectable** — where the reason is a thing you can read, check and disagree
with, rather than a thing reconstructed for you afterwards.

That means explainability in **three layers**, and a project that cannot hold
all three is not finished:

| Layer | The question | What it takes |
|---|---|---|
| **Decisions** | Why did it do that? | The decision is a recorded object, not a summary of one — what it took in, what else was available, and the bound that chose among them. |
| **Knowledge** | What does it believe, and where did that come from? | Every belief carries a lineage back to the evidence that produced it, and the lineage is checkable rather than asserted. |
| **Cognition** | How does it change? | Development is a recorded process, so a change in the mind is a difference you can point to in the record, not a claim about what "learned". |

**The architecture is the bet, not the claim.** A developmental machine
intelligence that grows its structures from memory, structure, sleep, curiosity
and experimentation rather than pre-trained weights is one way of building
those three layers. It is testable, because every mechanism it relies on is
specified in advance and the record of whether it works lives in this
repository's artifacts. It is **not** a claim to be a generally intelligent
system, and this repository does not make one.

**How the project answers its own objective.** It is built to be audited from
the outside. The frozen engine records what it did and why; every claim here
is checked by an instrument that can fail it; and where the evidence does not
carry a claim, the record says *not established* rather than leaving the claim
standing. A project that wanted explainable AI and could not explain its own
results would be making the problem worse.

---

## The idea

Most modern AI architectures follow a top-down paradigm:

$$\text{Foundation Model (Trillions of parameters)} \longrightarrow \text{Fine-Tuning} \longrightarrow \text{Tools / Memory bolted on}$$

**Project Organica reverses this order:**

$$\text{Memory First} \longrightarrow \text{Experience} \longrightarrow \text{Sleep} \longrightarrow \text{Structural Synthesis} \longrightarrow \text{Emergent Epistemology}$$

Organica contains **zero pretrained neural networks and no hand-coded grammar or domain model**. Its lexical atom and stopword list are explicit English-specific priors, alongside its other developmental machinery. It is designed like a digital infant: an organism whose cognitive capabilities emerge through repeated cycles of waking experience, graph consolidation during sleep, hypothesis formation, structural curiosity, and active experimentation.

**What is built in, stated precisely.** The developmental machinery is specified in advance — the ladder itself, the lexical atom (words of four or more characters, minus a stopword list), co-occurrence and temporal edge construction, the extinction threshold, the Expected-Information-Gain attention rule, the dream categories. None of that is learned. What is *not* built in is any knowledge: no grammar, no vocabulary, no domain content, no pretrained weights. The claim is **"no pretrained knowledge and no domain-specific cognitive content; the mechanisms of development are specified, and knowledge structures emerge within them."** It is the same position developmental psychology takes about human infants: enormous built-in machinery, and essentially all of the *content* learned.

The honest limits of that claim are documented, measured, and kept current in [`docs/EMERGENCE-CRITERIA.md`](docs/EMERGENCE-CRITERIA.md) — including the one place where the organism currently needs help.

---

## Core principles

1. **Every Generation Emerges from Previous Generations**
   New cognitive capabilities are never manually hardcoded. Every higher-order structure ($N+1$) is synthesized strictly from structures produced by layer $N$.
2. **Sleep Never Explains — It Only Creates Structures**
   Sleep is not an LLM summarizer or chat prompt. It is a graph transformation and natural selection process that emits discrete, typed candidate nodes with explicit numeric provenance.
3. **Native Genealogical Lineage**
   Every abstract workflow, hypothesis, question, and dream maintains a 100% verified **structural** lineage — an unbroken, deterministic DAG of `parent_ids` back to the **Layer-1** structures it was built from. **No parent link points at a raw event**: the structure→event link is a *count* (support, contradiction), not a pointer, and the two are different kinds of link. See the audit-trace specification §3.2.
4. **Natural Selection & Falsifiability**
   Candidates must earn their survival. Confirmed structures strengthen; unreinforced structures decay; refuted structures go extinct.
5. **The Attention Economy**
   Importance is not confidence. Importance is **Expected Information Gain (EIG)**. The organism prioritizes its curiosity toward resolving maximal uncertainty.

The six inviolable laws are in [`docs/DESIGN_LAWS.md`](docs/DESIGN_LAWS.md).

---

## The developmental ladder

```
[Gen 0] Events (Experience Stream)
  ↓
[Gen 1] Concepts, Predictions & Loops
  ↓
[Gen 2] Process Candidates & Meta-Concepts
  ↓
[Gen 3] Workflow Concepts
  ↓
[Gen 4] Hypothesis Candidates
  ↓
[Gen 5] Theory & Question Candidates
  ↓
[Gen 6] Categorized Dreams
  ↓
[Gen 7] Investigation Candidates
  ↓
[Gen 8] Experiments
  ↓
[Gen 9] Self-Modeling            ← reserved; requires its own evidence and review
```

**Generation 5 is the pivot.** It requires the organism to hold *two contradictory beliefs about the same subject*. The Shannon entropy of that contradiction becomes a Question, and the system spends its attention there. A run that never reaches G5 is not a healthy run — it is an inert one, and the telemetry will look fine while it happens.

---

## What to run

### See it build itself

```bash
python build.py                     # from an empty substrate, layer by layer
python build.py --all               # in all four reproduction worlds
python examples/domains/01_developer_workflow.py
```

### Run the 90-day longitudinal study

**Paused as of 2026-10-23:** the live daemon stopped after continuous-run
cycle 1032 (global sleep cycle 5396) pending a stable V1.0.0 build and review.
Do not restart it until that review; the current database and append-only log
are preserved.

```bash
start_organica.bat                  # Windows
python run_continuous.py            # macOS / Linux

python benchmarks/study_health.py   # is it alive? is the counter monotonic?
```

### Verify the claims

| Claim | Command |
|---|---|
| Lineage really resolves to Generation 0 | `python benchmarks/lineage_audit.py` |
| The stream can reach Generation 5 | `python benchmarks/g5_gap_diagnostic.py --cycles 10` |
| The substrate stays bounded | `python benchmarks/substrate_probe.py` |
| Growth benchmarks hold | `python benchmarks/benchmark_suite.py` |
| The four domains reproduce | `python benchmarks/cross_domain_validation.py` |
| The code is correct | `python -m pytest tests -q` |
| A fresh clone works | `python benchmarks/clone_check.py` |

Every one of these writes a machine-readable report into `docs/`.

### Reproduce the research

```bash
# The V1 ablation study, and its re-run on the fixed substrate
python benchmarks/ablation_study.py --cycles 300 --out docs/ablation_study.json
python benchmarks/ablation_study.py --cycles 300 --out docs/ablation_study_postfix.json

# V1 before vs after, including the RETRACTED interpretations
python benchmarks/v1_impact.py

# The Tier-1 matrix: 6 colonies x 3,000 cycles
python benchmarks/run_matrix.py --cycles 3000 --out docs/force_matrix.json

# Which metrics can discriminate at all, and the measured noise floor
python benchmarks/metric_sensitivity.py --matrix docs/force_matrix.json
python benchmarks/process_noise.py --sweep --cycles 3000

# The pre-registered predictions, bucketed
python benchmarks/verdicts.py

# The discovery curve -- what was found, and when
python benchmarks/discovery_report.py

# Frozen held-out prediction pilot: Organica vs simple baselines
$env:PYTHONHASHSEED='0'; python benchmarks/heldout_prediction.py

# Known-cause structure recovery pilot
$env:PYTHONHASHSEED='0'; python benchmarks/ground_truth_recovery.py

# Phase H: ten-seed prediction and three-level structure-recovery league
$env:PYTHONHASHSEED='0'; python benchmarks/phase_h_campaign.py --seeds 10

# Phase J: gradual post-shift adaptation (pre-registered; writes 80 worlds)
$env:PYTHONHASHSEED='0'; python benchmarks/post_shift_adaptation.py --workers 3

# Phase K: the comparative-advantage search (pre-registered; resumable)
$env:PYTHONHASHSEED='0'; python benchmarks/phase_k_campaign.py --families K1 K2 K3 --seeds 10 --workers 12 --resume

# the K3 root cause: per-cycle, under-read, and the arrival-order x strength 2x2
python benchmarks/phase_k_diagnose.py --scale 4 --seeds 5
```

The campaign is **pre-registered**: the metric definitions, the gate
definitions, the sensitivity audit and the noise floor were all fixed and
committed *before* the run. → [`docs/FORCE-MATRIX-PREREGISTRATION.md`](docs/FORCE-MATRIX-PREREGISTRATION.md)

**Phase K searched three candidate task families** — incremental world
modeling, belief revision, and longitudinal knowledge integration — against the
strongest simple baseline that could plausibly solve each, with a matched
within-architecture ablation per family. **All three came back REVERSED:**
Organica 0.5923 vs 0.9360, 0.4111 vs 0.9846, and 0.0000 vs 0.8578. Every
98.33% decision interval lies wholly below zero, and every verdict survives
eight bootstrap seeds and both leave-one-out checks. The pre-committed
terminal outcome **H2** fired: three more families are ruled out, the
negative-results map grows, and **no V2 is designed**. → [`docs/phase_k_results.md`](docs/phase_k_results.md), [journal §33](research-journal/phase_g_findings_20261021.md)

**Phase H completed ten-seed evaluation** without changing the cognitive
engine. Markov (known-tag F1 0.504) and recency-decayed association (0.485)
outscored Organica (0.413) on the held-out task, but its deterministic stream
was identical across seeds; the degenerate intervals do not estimate
input-world uncertainty. In the structure league, same-event co-occurrence
outscored Organica in clean, overlapping, and stress worlds (F1 0.800, 0.764,
0.796 vs 0.704, 0.547, 0.109). Organica beat the temporal graph in clean and
overlapping worlds but lost in stress. Its relative recovery position
worsened as difficulty increased. These controlled synthetic results do not
establish natural-world or causal-intervention performance. See the frozen
protocol and full per-seed intervals in
[`docs/PHASE-H-PREREGISTRATION.md`](docs/PHASE-H-PREREGISTRATION.md),
[`docs/phase_h_results.json`](docs/phase_h_results.json), and journal §28.

**Phase I then tested online regime-shift detection** on 20 seed-paired shifted
and stationary worlds in each of two generator families. The primary success
rule was not met: Organica's advantage over both baselines was inconclusive in
the cause-mixture family, while the Markov and decayed baselines exceeded the
10% stationary-control false-alarm limit in the mapping-swap family. The
mapping-swap delay comparison therefore does not count as a valid baseline
win. The full protocol and per-world results are in
[`docs/REGIME-SHIFT-PREREGISTRATION.md`](docs/REGIME-SHIFT-PREREGISTRATION.md)
and [`docs/regime_shift_results.json`](docs/regime_shift_results.json); the
live study remains paused pending stable V1.0.0.

**Phase J tested gradual post-shift adaptation** across 20 paired seeds in
each of two synthetic families (80 shifted/control worlds total), with the
protocol frozen before implementation and outcome generation. Organica did
not meet either its adaptation-cost criterion or its final-stable
non-inferiority guard in either family. Its mean NLL was substantially higher
than both first-order Markov and 20-cycle decayed association during the
transition and final stable period. This is evidence about these two
synthetic generators and this scoring setup; it does not establish that the
architecture cannot help on other tasks. See
[`docs/PHASE-J-ADAPTATION-PREREGISTRATION.md`](docs/PHASE-J-ADAPTATION-PREREGISTRATION.md),
[`docs/post_shift_adaptation_results.json`](docs/post_shift_adaptation_results.json),
and journal §30. The live study remains paused.

### Explore it interactively

```bash
pip install -r requirements-ui.txt
streamlit run dashboard_ui.py

pip install -r requirements-api.txt
python inception_api.py             # POST /inception to perturb a live organism
```

---

## Repository structure

```
project-organica/
├── organica/
│   ├── memory.py       # SQLite substrate: events, co-occurrence, temporal graphs
│   ├── sleep.py        # the eight-layer sleep transformation service
│   ├── streams.py      # the experience streams the organism can be run against
│   ├── branch_streams.py  # branch-structured stimuli (the unit of competing expectation)
│   ├── scale_streams.py   # worlds of increasing information content (the H24 ladder)
│   ├── ground_truth_worlds.py  # synthetic causes, regime changes, and noise with hidden labels
│   └── paths.py        # canonical paths; disposable scratch space
├── build.py            # build an organism from scratch
├── run_continuous.py   # the study daemon
├── metrics.py          # log parsing and metric aggregation
├── observation/        # time-window snapshots and the structural event journal
├── benchmarks/         # the audits, benchmarks and campaigns above
├── examples/           # one script per generation + the four domains
├── tests/              # the test suite
├── papers/             # research manuscripts
├── research-journal/   # the full development record, including the failures
└── docs/               # architecture, design laws, failure history, reports
```

---

---

## What the research has found

The project keeps a full development record in
[`research-journal/phase_g_findings_20261021.md`](research-journal/phase_g_findings_20261021.md),
including the failures. The findings that changed the plan:

**A measurement defect was suppressing the organism's own structure.** The
tag-frequency counter that normalises every Layer-1 edge strength was
maintained over *all* stored events, including the organism's own sleep
payloads, while the graph it normalises was built from world events only.
The numerator and the denominator of the same ratio were measuring different
populations, and the survival filter discarded the world's own edges.
Measured on the study stream: 4 surviving edges, 0 processes, 0 workflows, 0
beliefs. Fixed, and a regression test now asserts the two populations match.
→ [journal §21](research-journal/phase_g_findings_20261021.md), [manual §8.4](docs/USER-MANUAL.md)

**That fix reversed a V1 conclusion.** "No Falsification freezes the organism"
is **withdrawn**. Pre-fix it produced nothing; post-fix it is the
best-supplied condition in the study — 18 beliefs, every subject competing,
MBSD 1.000 — and it is the only V1 condition that clears the launch gates.
Across the twelve comparable scalars, 21 deltas **reversed**, 36 changed
magnitude, 14 survived. Three *interpretations* were retracted outright.
→ [journal §22](research-journal/phase_g_findings_20261021.md), [`docs/v1_impact.json`](docs/v1_impact.json)

**The Tier-1 matrix ran: 6 colonies × 3,000 cycles = 18,000 colony-cycles.**
Every arm reaches its complete structural configuration — 18 pre-retention
beliefs, 7 competing subjects, 15 retained beliefs — **on cycle 1**, and
essentially holds it for 2,999 cycles while mean support grows **+10,776%**.
Structure flat, evidence growing by three orders of magnitude.

> *Corrected 2026-10-24 ([journal §31](research-journal/phase_g_findings_20261021.md)).*
> The retained belief count is exactly 15 in every cycle of every colony, but
> the pre-retention pool is modal rather than constant: it dips to 16 beliefs
> over 6 subjects and returns, in 98.1–99.5% of cycles for five arms and in
> only 75.9% for `NO_QUESTIONS`. No launch gate is affected.

The five pre-registered predictions came back **2 SUPPORTED and 3 REVERSED**:

| # | Prediction | Verdict |
|---|---|---|
| P1 | Retention policy affects development | **SUPPORTED** (M7: 212 vs 2,990 cycles) |
| P2 | Contradiction is developmental fuel | **REVERSED** — removing it *raises* development |
| P3 | Curiosity needs explicit questions | **REVERSED** — removing questions *raises* development |
| P4 | Dreams contribute to trajectory | **SUPPORTED** — removing them lowers it |
| P5 | EIG is orthogonal to development | **REVERSED** — lowest-EIG develops *more* than highest-EIG |

The verdicts are **direction-aware**. A naive "did the metric move?" test
would have scored all five as confirmed and reported a clean sweep of
confirmations. → [`docs/FORCE-MATRIX-RESULTS.md`](docs/FORCE-MATRIX-RESULTS.md), [`docs/verdicts.json`](docs/verdicts.json)

**And the campaign measured something other than what it was named.** M5,
"development velocity", is `new items ÷ run length`. The reference arm
discovered **74** items over 300 cycles and **74** over 3,000 — the rate fell
from 24.667 to 2.467 because the *numerator stopped growing*. The stimulus
**repeats every 9 cycles**: 9 distinct events, seen 333 times. A repertoire
cannot grow in a world that does not change, so the plateau is consistent
with *the organism exhausted the environment* — which is not the same
statement as *the organism cannot develop*.

That produced the project's current hypothesis, **H24**:

> Organica's apparent developmental plateau is primarily constrained by
> **environmental information content** rather than by architectural inability
> to reorganise.

H24 is stated with its evidence and falsification criteria. Uniformly larger
worlds reduced inventory; scaffolded and reinforced novelty raised it. The
exploratory 1,200-cycle burst horizon reached 128 items against a 91-item core
baseline, but discovery slowed to two items in the final 100 cycles. This
supports curriculum-dependent structure formation, while the longer-term
ceiling remains unresolved. The ten-seed usefulness campaign found Markov
leading Organica on known-tag F1 (0.504 vs 0.413), although every prediction
score repeated on the same deterministic curriculum. Across three
known-cause worlds, same-event co-occurrence led Organica in F1 (0.800, 0.764,
0.796 vs 0.704, 0.547, 0.109), while Organica beat the temporal graph only in
the clean and overlapping worlds. Its relative recovery position worsened in
the harder worlds. These controlled results do not establish natural-world
performance. →
[world-scale record](docs/WORLD-SCALE-PREREGISTRATION.md),
[prediction results](docs/heldout_prediction.json),
[Phase H results](docs/phase_h_results.json),
[journal §§24–28](research-journal/phase_g_findings_20261021.md)

**Phase K searched three candidate task families, and all three came back
REVERSED.** Incremental world modeling, belief revision, and longitudinal
knowledge integration — each derived from a mechanism the project had
measured, each scored against the strongest simple baseline that could
plausibly solve it, each with a matched within-architecture ablation so a win
could be attributed rather than merely seen.

| Family | Organica | Best simple baseline | 98.33% interval | Verdict |
|---|---|---|---|---|
| K1 — incremental world modeling | 0.5923 | 0.9360 | [−0.3773, −0.3123] | **REVERSED** |
| K2 — belief revision | 0.4111 | 0.9846 | [−0.6162, −0.5309] | **REVERSED** |
| K3 — longitudinal integration | 0.0000 | 0.8578 | [−0.8598, −0.8571] | **REVERSED** |

The baselines were handed the tuning advantage on purpose: each was swept over
a declared grid of 24 configurations and its **best** score used, so a
strawman cannot manufacture a win. Every verdict survives eight different
bootstrap seeds and both leave-one-out checks.

**The ablations came back empty**, which is the more interesting half.
`NO_QUESTIONS` −0.0095 [−0.0328, +0.0140]; `NO_FALSIFICATION` +0.0241
[−0.0048, +0.0495]; `NO_DREAMS` +0.0000. All three intervals contain zero,
so the mechanisms these families were built around are **not load-bearing** for
the tasks they were meant to carry. That is a negative attribution within one
implementation on synthetic worlds; a mechanism cannot show an effect on a task
the organism was already losing by a wide margin.

**The K3 zero was root-caused rather than reported as a number.** Organica
scored exactly 0.000 on late incorporation on all ten seeds, which looks like a
bug until you check it. Three artifacts could have faked it, and each got a
check that could fail: the late structure appears in **zero of 150 cycles**
(so it is not a snapshot artifact); every candidate type except `anomaly`
mentions **zero of 12** late tags (so nothing was left unread); and a 2×2
control across five seeds shows the late group is incorporated **only when it
is strictly stronger** than the group that arrived first. So the exclusion is
a salience/priority competition under a bounded belief pool — precisely the
risk §6 of the preregistration named before the run.

The pre-committed terminal outcome fired: **no confirmed family means no V2.**
→ [`docs/phase_k_results.md`](docs/phase_k_results.md),
[journal §33](research-journal/phase_g_findings_20261021.md),
[facts sheet §T](docs/FACTS-SHEET.md)

---

## Current state

**Release 0.16.0 is the published record**: tag `v0.16.0` at `ea2a1d5`, GitHub release 2026-12-04, Zenodo software record version DOI [`10.5281/zenodo.24815247`](https://doi.org/10.5281/zenodo.24815247) (concept DOI [`10.5281/zenodo.24815245`](https://doi.org/10.5281/zenodo.24815245)), with the three paper records (Papers 01, 02 and 07) published on Zenodo the same day: [Developmental Structure Formation in Organica 1](https://nueraresearch.com/papers/organica-1-developmental-structure-formation/) ([DOI](https://doi.org/10.5281/zenodo.24836569)), [Reconstructing Evidence and Selection from Organica's Surviving State](https://nueraresearch.com/papers/organica-1-reconstructing-evidence-and-selection/) ([DOI](https://doi.org/10.5281/zenodo.24836579)), and [When the Architecture's Own Theory Fails](https://nueraresearch.com/papers/organica-1-when-the-architectures-own-theory-fails/) ([DOI](https://doi.org/10.5281/zenodo.24836589)). **The package version in this working tree is 0.18.0** (Semantic Versioning 2.0.0 — the project is pre-1.0, so the public API is not declared stable): unreleased work on top of 0.16.0, with no tag and no version DOI of its own. The **architecture generation is Organica 1**, frozen. The **research campaign is Phase K**, now complete.

Phases A–E covered the architecture, reproduction pack, growth benchmarks, research-paper drafts, and community infrastructure. The `papers/` directory contains eight manuscript files: four from the original agenda, one philosophical framing, two later concepts, and one empirical follow-up to the mechanism proposals; Papers 01, 02 and 07 are published on Zenodo and the lab website, and the other five remain drafts. See [`papers/README.md`](papers/README.md) for their current evidence and publication status. Phase F (cross-domain validation) passes. Phase G (endurance) is complete and the live study is **paused after 5,396 sleep cycles** pending a stable V1.0.0 build and review. Phase H found no overall advantage over simple baselines on its tested tasks. Phase I's preregistered regime-shift campaign did not meet its success rule. Phase J found substantially higher Organica NLL than Markov and decayed association in both gradual-transition families; neither primary gate passed. Phase K searched three candidate task families against the strongest simple baseline that could plausibly solve each, and **all three came back REVERSED**. See [`research-journal/phase_g_findings_20261021.md`](research-journal/phase_g_findings_20261021.md) §§27–33.

**The use-path forensic milestone (2026-10-31).** The D0 reproduction audit returned AUDIT REQUIRED on eight seeds, and the cause is now measured rather than hypothesised: **the eight failing seeds are a hash-order artifact.** The engine is byte-identical to the campaign-era state, and under the committed code the campaign's own candidate population is reproduced exactly on all eight seeds once `PYTHONHASHSEED` is varied — the campaign ran with ten worker processes and therefore ten hash seeds, and the audit pinned one. Across the eight seeds **252** candidate IDs are the campaign's and not ours and **288** are ours and not the campaign's, and the two populations part company at sleep cycles 2–11. The sleep window the engine reads back covers only its last two or three cycles, so that instrument bounds what it can see rather than explaining the divergence — which is what the instrument below was built for. → [`docs/CANDIDATE-MEMBERSHIP-AUDIT.md`](docs/CANDIDATE-MEMBERSHIP-AUDIT.md); [`research-journal/phase_g_findings_20261021.md`](research-journal/phase_g_findings_20261021.md) §71.
**The divergence-cycle capture (2026-10-31).** The next instrument captures the engine's sleep window *at* the cycle where the two populations part company, and its position is proved rather than assumed: the engine stores one `sleep:meta` event per cycle, so the newest marker in the i-th window must carry cycle *i*, and a window that cannot show this is refused rather than reported — **16 of 16** captured window pairs are addressed by their own marker. A pool is a sequence, not a set: across the 16 arm-pairs the two sides hold the **same set** of candidate IDs at the divergence cycle in **11** and the **same order** in only **3**; in **8** the candidates are identical and the order is not. For **T2/20261118, T2/20261123, T2/20261130** the pool is identical in set *and* order and the admitted stream still differs, which puts the divergence inside the cycle rather than in the pool. **Corrected 2026-11-01:** every figure in this paragraph is a measurement one cycle **before** the divergence, because the audit stores `first_cycle` as a zero-based index; re-measured at the divergence cycle itself the two sides hold the **same set** in **0 of 16** arm-pairs and the **same order** in **0 of 16**, so membership differs everywhere and the "inside the cycle" reading does not survive. **Corrected 2026-11-01:** every figure in this paragraph is a measurement one cycle **before** the divergence, because the audit stores `first_cycle` as a zero-based index; re-measured at the divergence cycle itself the two sides hold the **same set** in **0 of 16** arm-pairs and the **same order** in **0 of 16**, so membership differs everywhere and the "inside the cycle" reading does not survive. The candidate list is assembled from sets of strings (`organica/sleep.py:1201`, `:1223`) and the window is read back by timestamp with no rowid tiebreak (`organica/memory.py:390`), so the order is part of what the organism receives. → [`docs/DIVERGENCE-CYCLE-CAPTURE.md`](docs/DIVERGENCE-CYCLE-CAPTURE.md); [`research-journal/phase_g_findings_20261021.md](research-journal/phase_g_findings_20261021.md) §72.

> **Which "v1"?** This repository uses three separate version namespaces, and they are deliberately distinct: the **package version** (`0.18.0`, SemVer 2), the **architecture generation** (*Organica 1*, *Organica 2*), and the **research campaigns** (*Ablation Study 1*, *Ablation Study 2*, *Phase H/I/J/K*). The table is in [`CHANGELOG.md`](CHANGELOG.md).

**The project is not at "v1" or "v2" as a release.** It is at 0.18.0, pre-1.0 — unreleased work on top of the released 0.16.0 — and **0.16.0 is the latest cut version and the latest published release**; v0.12.0 and v0.10.0 were cut before it, and **the v0.9.0 tag remains the archival reference for the frozen Organica 1 engine**. Under v0.10.0 the engine was byte-identical to v0.9.0 apart from the package version string, but the tree advanced: v0.11.0 was never cut, and the engine under 0.12.0 and later differs from v0.9.0 (the sleep path was rewritten and Amendment 1 landed; see `docs/V1-FREEZE.md` §6). **Organica 1 is frozen as a reference object**: the tag does not move, and the measurements in the papers belong to the builds recorded with their artifacts, not to this tree. **The engine's identity is enforced by hash, not by the tag:** `docs/engine_pin.json` pins every module under `organica/` and the suite fails when one moves without a version bump. See [`docs/V1-FREEZE.md`](docs/V1-FREEZE.md).

**Generation 9 is not available yet, deliberately.** The project exists to earn it.

### Phase L: measuring the coherence–plasticity trade-off

Phase K closed. **Phase L opens as a measurement phase, not another
benchmark hunt.** Every previous phase asked *"can Organica do X?"*
— prediction, recovery, regime shifts, adaptation, world modeling, belief
revision, integration — and all of them came back negative. Phase L asks a
different question:

> **How much pressure is required for new structure to displace old
> structure?**

That question comes out of the strongest measured phenomenon in V1. The K3
2×2 control showed the late group **is** incorporated when it is strictly
stronger than the group that arrived first, so Organica 1 is not incapable of
**structural displacement** — it is **priority-ordered**. A priority rule is a
variable, and variables can be measured and manipulated.

> **What this finding is called (2026-10-26).** The Phase L result is
> **structural displacement**: later *structure* displacing earlier *structure*,
> measured by a structure-retention index. It is **not** a measurement of
> whether a *belief* was corrected against ground truth. Belief revision remains
> a separate capability question, and on Phase K's belief-revision task
> Organica scored **0.4111** against the best simple baseline's **0.9846**
> (difference **−0.5735**, 98.33% interval **[−0.6162, −0.5309]**,
> **REVERSED**). The two must not be read as the same capability.

| | |
|---|---|
| **Displacement Index (DI)** | `late_structure_retained / late_structure_available` |
| **Preservation Index (PI)** | `early_structure_retained / early_structure_original` |
| **Revision Threshold (RT)** | the pressure at which DI crosses PI — the headline quantity |
| **Success criterion** | a **reproducible displacement curve**, not a win |

The protocol is frozen in
[`docs/PHASE-L-PLASTICITY-COHERENCE-PREREGISTRATION.md`](docs/PHASE-L-PLASTICITY-COHERENCE-PREREGISTRATION.md),
committed before any outcome exists.

**One thing worth knowing about the harness, because it is the kind of bug
this project is built to catch.** The reduced-scale pilot initially returned
`DI = 0.000` at every point of the sweep — a clean-looking negative result
that was in fact an artifact, because the late group arrived after the run
had ended and the late structure was never available to measure. Four harness
defects were behind it, and the lesson has been kept as **AGENTS.md rule 13**:

> *An identical value at every point of a sweep is a measurement defect until
> proven otherwise.*

The two original audits had both **passed** on that broken world, because they
checked the *metric* and the metric was fine — the *design* was dead. A third
audit, the **degeneracy audit**, now checks the design itself, and an
unmeasurable quantity is reported as not measurable and **excluded, never
zeroed**. Recorded as **Amendment 1** in the preregistration, made before any
Phase L outcome existed.

#### The primary axis has been measured — verdict: `H3-L — INCONCLUSIVE`

The V1 sweep ran to completion at **n = 30** (240 cells; the original 80
reused, not recomputed), with all four instrument audits passing on the live
run and **no unmeasurable cells**.

| Label | DI | PI | Seeds reaching DI > 0.5 |
|---|---|---|---|
| 1:4 – 1:1 | 0.000 | 0.72 – 0.75 | 0/30 |
| 2:1 | 0.204 | 0.606 | 0/30 |
| **3:1** | **0.706** | **0.039** | **30/30** |
| 4:1 | 0.722 | 0.000 | 30/30 |
| 6:1 | 0.715 | 0.000 | 30/30 |

**The Revision Threshold is the most stable thing in the phase.** It did not
move when n tripled: the crossing is at **3:1**, a 10,000-replicate paired
bootstrap puts it at **[5.0, 5.0]** with **10,000 of 10,000** replicates
finding it, eight alternative bootstrap seeds all return `INTERIOR`, and
leave-one-seed-out leaves it at 3:1 in **30 of 30** folds.

> **What that robustness is, and is not (2026-10-26).** The 3:1 crossing is
> robust **within this defined experiment** — this engine, this world family,
> this support-ratio axis. The eight alternative bootstrap seeds test
> **resampling stability, not new worlds**: they re-draw from the same measured
> seeds. **3:1 is not a general threshold for Organica**, and nothing in this
> repository should be read as turning it into one.

**Two of the four pre-committed criteria are not met**, and the verdict is
therefore **`H3-L — INCONCLUSIVE`**: *raise n; conclude nothing.* **No V2 is
authorised** by it, and the secondary arms were deliberately not run.

The reason the criteria fail is now visible, and it is the more interesting
result. **The displacement curve is a step function, not a ramp** — DI is
exactly 0.000 across 1:4–1:1 for every seed, PI is exactly 0.000 at 4:1 and
6:1, and there are two sharp transitions in between. Both failing criteria
are sign tests on steps whose 99% paired interval contains zero, while every
step whose interval excludes zero is a real transition. And resampling the
30 measured seeds shows the two stable criteria hold in **100%** of random
subsets while the two monotone ones hold in **7–19%** — so *strict
monotonicity is not a property this organism's displacement curve has*, and
more seeds cannot turn a plateau into a ramp.

The full write-up is [`docs/phase_l_results.md`](docs/phase_l_results.md).

#### The characterization — what the shape actually is

The verdict and the characterization are **separate artifacts**, and the
characterization does not re-score the verdict. The verdict stands as
`H3-L — INCONCLUSIVE`; the shape of what was measured is unambiguous, and it
is this:

> *Organica 1 does not appear to exhibit a continuous coherence–plasticity
> trade-off. It appears to exhibit regime behavior separated by a
> reproducible transition region.*

What survived increasing n: the preservation plateau (DI **exactly 0.000** for
all 30 seeds across 1:4–1:1), the transition region, the crossing at **3:1**,
the reproducible RT (**[5.0, 5.0]**, 10,000/10,000 replicates, leave-one-seed-out
3:1 in **30 of 30**), and the abrupt latency shift (**0/30 → 30/30** seeds
reaching DI > 0.5 between 2:1 and 3:1). What did not survive: strict
monotonicity — which got *weaker* as n grew, exactly as expected if it was
never a property of the organism.

**Why n is not raised again.** The reason to raise n was to separate two worlds:
the tiny PI reversal being *noise around an otherwise monotone curve*, or the
curve being *genuinely step-shaped*. n=30 distinguished them — the low-end
steps are each consistent with zero, the plateaus are exact across all 30
seeds, and the monotonicity criteria fail *more* firmly. The campaign was not
failing for want of precision; it was failing because the curve is not the
curve the protocol expected. **V2–V5 remain unrun**; the secondary axes are now
a more specific question than the one Phase L was written to ask: not *which
variable moves a smooth boundary*, but **why is the curve step-shaped**.

**A stable threshold is not a boundary.** A threshold divides a continuum only
if the trade-off is a continuum, and here the curve is flat on both sides of
the crossing. The crossing is stable because the organism *switches regimes* —
a real property, and not the property the protocol asked for. And "regime"
describes the shape of a displacement index, a preservation index and a
latency on synthetic worlds: it is **not** a claim about intelligence.

The full characterization is
[`docs/PHASE-L-SYNTHESIS.md`](docs/PHASE-L-SYNTHESIS.md).

---

#### Next: a trace an investigator can check

Phase L answered *can development occur?* The next question is narrower and
harder — **does what Organica develops become usable in a new situation?** — and
one limb of it cannot be measured with the tools that exist today: *trace*.

So the trace was specified first, against the frozen engine's actual report
fields and persistence limits
([`docs/AUDIT-TRACE-SPEC.md`](docs/AUDIT-TRACE-SPEC.md)). The question it
answers:

> **Could an investigator reconstruct the reason — what evidence was used, how
> the claim was formed, what the competing candidates were — without asking the
> system?**

Three levels: **provenance** (available — parent links exist), **evidence**
(available, with one correction — support counts are temporal transitions, and
"contradiction" is competing flow), and **selection** (available without
instrumenting the engine — the whole contest is reconstructible from what the
engine already exposes and what the substrate already persists).

Two rules came out of writing it: **a count must be named as what it counts**,
and **a trace is not a counterfactual** — *"candidate B would have survived
without A"* is a replay, run separately, never a field of the record.

**And the load-bearing claim was tested rather than asserted.** An instrument
probe runs the frozen engine and, at every cycle, rebuilds the selection contest
from the report and the substrate: **120 cycles, 1,412 beliefs checked, the
aggregate evidence reconciliation and the selection reconstruction both exact on
every cycle**, plus a stress arm that tightens the belief budget so candidates
actually *lose*, which the default configuration never does. So the contest is
reconstructible **without a hook inside the engine** — assembly, not
instrumentation.

The probe was then **reviewed, and its headline was ahead of what it
verified**: reconciling an aggregate against an aggregate shows the *counts*,
not the experiences behind them. Event-level attribution is now its own check,
and it passes — **1,412 beliefs and 244 aggregate edges reconciling exactly** — via a passive
store-time observer that provably changes nothing. It also produced the first
real number behind D2, after its denominator was pinned down:
**17.9% of the distinct evidence behind Organica's reported beliefs is
self-sourced** — the prior event being the organism's own sleep payload. On a
wider surface the number is much larger: 43.2% of *all* the distinct transitions it
recorded are self-sourced. That figure is measured, **not** shown to be
consequential — and it is not a per-claim number, which is why the
pre-committed disqualifier is written against a claim's *own* support, with
its world/self split reported for that claim and a threshold fixed in advance —
the reference rate frozen from calibration data, never recomputed on the run
being judged.
A forced-tie arm confirms the observer reproduces the engine's choice even when
the lookback window is genuinely ambiguous.

**The acquisition experiment is pre-registered, and its campaign stopped at the gate**
([`docs/ACQUISITION-EXPERIMENT-PREREGISTRATION.md`](docs/ACQUISITION-EXPERIMENT-PREREGISTRATION.md),
Revision 3 with Amendment 3; audit record in
[`docs/ACQUISITION-ENDPOINT-AUDIT.md`](docs/ACQUISITION-ENDPOINT-AUDIT.md)).
It asks whether experience can create a structure that remains useful after
the originating experience is gone — and whether the organism carries
structure forward or reconstructs it from evidence. Two diagnostics, run
before the design was written, showed the lineage is **re-derived rather than
carried** (**87 %** of lineage links point at structures re-derived in that
same cycle) and that the engine's survival rule is **asymmetric across
layers**: Layer 1 survives only if experience keeps re-producing its content
key, while the layers above persist as rows with re-derived edges. The
decisive control is a **replay learner** — perfect recall with no
re-derivation — because if continuity is reconstruction rather than recall,
perfect recall is the harder baseline.

**And the endpoint turned out to be measuring the wrong thing.** A review found
seven defects, all confirmed against the code, and the benchmark was rebuilt
around a **compositional task** that withholds a *combination* of familiar
elements. Its gate passes: the Bayes ceiling beats the **strongest** simple
baseline by **+0.1035 nats** (99 % interval [+0.0996, +0.1074]) across 30
independent worlds, and the gap on the withheld combination is **4.6×** the
gap elsewhere — so the benchmark has genuine generalization headroom. The
**first run of the frozen engine against it failed the preregistered
acquisition gate on every inspected seed**: the organism asserted **0–3 of 112**
world edges while its raw memory held **112 / 112**. The **first reading blamed the
`MAX_PREDICTIONS = 20` cap**, and raising only that cap restores 98.2–100 %
— but the project's own Gate 13 analysis measured that as the **proximate** bound,
not the deepest cause: the shipped cap is **112**, and precision never exceeds
**0.3438** at any budget under either allocation rule, so the obstacle is a
**precision limit**, not a capacity limit.
Organica's readout scored **0.453018** against a replay learner's **0.347521**.
**Transfer was not measured, and it is not a transfer failure.**

**And the lineage measurement turned out to say something uncomfortable.**
An ancestry auditor walks each cycle's structures' parent chains against the
engine's own window: **lineage reachability 1.000** (every reported structure
resolves back to Layer 1 within depth 7) and **evidence linkage 1.000** (every
claim resolves to event ids with a world/self split), with zero honesty errors.
But it also corrected the specification's own reasoning — the window is *not*
the binding constraint on lineage depth, because surviving candidates are
re-stored every cycle; what bounds a lineage is the **death of an ancestor**.
And the measurement of how much history Organica keeps is the real result:
**the engine's cognition window *is* its memory.** An investigator can
reconstruct the lineage of everything the organism still holds, exactly — and
cannot see further back than Organica remembers, because the organism does not
remember it either.

And the rule that keeps it from becoming its own project: the next
protocol's success criteria must contain at least one **trace-derived
diagnostic**, and a result that fails it fails the protocol **even if the
headline behavior is correct**. The first instance is pre-committed —
*a predicted-correct result whose supporting evidence is self-sourced is not
a transfer result* — which turns the trace's own disclosed defect into a
live instrument that can defeat a claim.

> **What "auditable" means here, and what it does not (2026-10-28).**
> **Independently auditable** means **independently reconstructed from the
> engine's state** — an outside reader, given the report and the substrate, can
> rebuild the developmental decision and check it. It does **not** mean
> **independently replicated by another lab**: no second laboratory has
> reproduced this work, and nothing here is a replication result. One limit
> stands alongside it: the trace concerns the organism's **surviving,
> current** structures and does not reconstruct their full past.
>
> **The audit layer is FINISHED (2026-10-28).** A1–A7 are all met, the three
> probe arms are regenerated, and the instrumentation is **tagged and frozen**
> at **`audit-trace-v1`**. **The freeze holds the criteria, not the
> implementation:** no criterion was added or relaxed after the tag, and no
> feature may be added — but the instrumentation may still be *fixed* if found
> wrong, and it has been, in `bcd7c7e` (2026-11-24), which added a diagnostic
> dimension without changing a criterion. The package version was
> left untagged at that freeze and was released later as **`v0.10.0`** — the tag
> marks the instrumentation, not a release.

### Six task families, six negatives — and what the project does with them

This is the most important thing to know about the repository. The external-validity arc is a **coherent negative result**, not a string of unrelated failures:

| Phase | Task | Outcome |
|---|---|---|
| H | next-event prediction | Markov 0.504, decayed 0.485, **Organica 0.413** |
| H | latent-structure recovery | same-event co-occurrence 0.800 / 0.764 / 0.796 vs **Organica 0.704 / 0.547 / 0.109** |
| I | regime-shift detection | preregistered success rule **not met** |
| J | post-shift adaptation | **neither primary gate passed** |
| K1 | incremental world modeling | **REVERSED** — 0.5923 vs 0.9360 |
| K2 | belief revision | **REVERSED** — 0.4111 vs 0.9846 |
| K3 | longitudinal integration | **REVERSED** — 0.0000 vs 0.8578 |

Six task families are negative. **That is not a verdict on the architecture** — it is six tasks that did not favor Organica 1. The project's question changed accordingly, from *can we make a developmental architecture?* to *what class of problems benefits from one?* The preregistered terminal outcome for Phase K was written down before the run: **no confirmed family means no V2**. It fired. **No V2 is being designed.**

### What is not established, and is not claimed

That the organism is developmental in the strong sense, or that its structures improve prediction or recover latent structure better than simple alternatives. Tier-1's repeating stimulus saturates quickly; richer curricula increase inventory, but simple baselines lead on the tested prediction, structure-recovery, gradual-adaptation, world-modeling, belief-revision and longitudinal-integration tasks. Phase I did not demonstrate a winner under its preregistered detection rule. These are controlled synthetic tasks; the prediction task still needs input-world replication, and the recovery task does not measure causal intervention knowledge.

**On transfer, the careful summary is a specific one: no positive transfer has been demonstrated, and the measured cross-domain result was negative.** Cross-domain transfer is **−0.486** across **12 domain pairs**, with a mean shared vocabulary of **0.17 tags** — the organism's substrate is lexical co-occurrence, so there is no representation above the tag that could cross a vocabulary boundary. **Other forms of transfer remain untested**, so this is a measured negative on one axis, not a general claim that Organica cannot transfer.

### What *is* established

That development can emerge from experience-driven accumulation; that it is
path-dependent; that curriculum matters enormously; that novelty assimilation
matters; and that developmental trajectories are not fixed.
Internal epistemic structures — contradictory beliefs, questions, theories —
emerge without pretrained domain knowledge.

> **What "path-dependent" means here (2026-10-26).** The curriculum and history
> results show that developmental outcomes vary with the experience *schedule*.
> **Strict order dependence is not tested.** To claim that *the same information
> in a different order* produces a different state, the comparison must hold
> the **event multiset fixed** and change **only the order** — and that
> comparison has not been run. The curriculum experiments vary the schedule's
> multiset **and** its order together, so they cannot separate the two. What is
> supported is schedule dependence; what is not yet supported is order
> dependence as an isolated effect.

One of these is a negative finding about the project's own design, and it is
the one that most redirects the work: **the internal developmental machinery
is not what drives development.** The Tier-1 matrix found that removing
contradiction, removing question creation, and selecting the lowest-EIG
candidate each *raise* development (P2, P3, P5 — all REVERSED), and the
Phase K ablations agree independently on a different task family and
substrate. What moved development, consistently, was the **curriculum and the
structure of the stimulus** — not the curiosity, contradiction and attention
machinery that was designed to be the active ingredient.

**The full synthesis is in [`docs/V1-SYNTHESIS.md`](docs/V1-SYNTHESIS.md).** It
states what V1 established, what it did not, the danger of reading six
negative task families as a verdict rather than a map, and the question the
evidence leaves open: *what properties must a developmental intelligence have
to remain adaptable without losing coherence?*

---

## Contributing

Read [`AGENTS.md`](AGENTS.md) first — it states the rules that keep the architecture honest, including which parts are frozen and what may not change while a study run is live. Then see [`CONTRIBUTING.md`](CONTRIBUTING.md).

## License

Apache 2.0 — see [LICENSE](LICENSE).
