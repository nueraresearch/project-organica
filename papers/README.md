# Manuscript status

**Inventory: eight manuscript files; three published.** The manifesto lists four original agenda papers (files 01–04). File 00 is the philosophical framing; files 05–06 are later manuscript concepts; file 07 is the empirical follow-up to the mechanism proposals in 03–04. Drafted does not mean peer reviewed, submitted, or publication-ready.

The manifesto's original agenda names four papers. `00` is a philosophical framing; `05` and `06` are later manuscript concepts. The four agenda manuscripts have been revised as evidence-aligned working drafts on 2026-10-27, and the two active manuscripts were brought to academic grade on 2026-10-30: **Paper 01 received its figures and its citations**, and **Paper 02 received both its citations and its figures**. Both citation sets were verified against primary records on 2026-10-30; see each paper's row below.

| Manuscript | Current status | Publication gate |
|---|---|---|
| [01 Developmental structure formation](01_developmental_structure_formation.md) | Empirical working draft — revised to academic grade 2026-10-29; **figures and citations supplied 2026-10-30** | **Narrow core question** ("can developmental structure emerge in Organica 1?") with the negative external-task results included as the boundaries of the answer; methods and results reconciled to the committed record. **Supplied 2026-10-30:** five figures, generated from the committed artifacts by `benchmarks/figure_papers.py`, each asserting its own values against its source; and citations — §4.1's curriculum-sensitivity framing and §5.4's four methodological lessons now carry inline `(Author, year)` markers and a **References** section with **seven** sources, each read against a primary record on 2026-10-30. One of the four lessons is this project's own rule and carries no external citation by design. **Result added 2026-11-02:** §4.10 reports the confirmed capacity-1,000 test — no improvement detected on held-out prediction (98.33% interval crossing zero), a withheld-relation advantage that the preregistered measure cannot attribute, and no transfer claim in either direction; figures read from `docs/functional_structure_confirmatory.json`. **Submission package built and checked 2026-11-02; rebuilt 2026-12-04:** the manuscript renders to a **26-page PDF** with **0** LaTeX errors and **0** overfull boxes, all five figures are vector PDF, every number is checked by `tests/test_paper_numbers.py`, and every artifact it cites is present in the archived software tree — `python benchmarks/deposit_bundle.py --check` prints the count and fails on a missing artifact, which is why no count is repeated by hand here. Its checksums, manifests and reproduction bundle (archived commit, environment, commands, three PDFs) are **generated** into `.scratch/deposit/`, a gitignored scratch directory, so a reader confirms the package by rebuilding it rather than by looking for it: `python benchmarks/render_papers.py` (prerequisites are pandoc and a LaTeX toolchain, and it exits non-zero when pandoc is absent rather than writing nothing) then `python benchmarks/deposit_bundle.py`, and `pytest tests/test_deposit_bundle.py` rebuilds all five bundles from the rendered PDFs and verifies every manifest, checksum and cited artifact. **Revised again 2026-11-02 after a reviewer's report** (journal §129): §4.10 now describes the tuning split as the code implements it — fits for selection exclude it, the winning configuration is then refit on all 110 cycles, and the preregistration's §3 wording is disclosed as superseded by its §11.1; §4.4 states that the 3:1 crossing is a grid-level location (3:1 is the first sampled point above parity, the crossing lies between 2:1 and 3:1); §3.5 records Phase L's pre-outcome amendment to a 99% interval and labels the seed-exchangeability audit as post-outcome; §4.1 and §4.6 carry the compact study tables the review asked for; and all eight figure PDFs were regenerated, because Figure 1's went to press with six of its eight sweep points and three labels were clipped at the right edge. **Published 2026-12-04; canonical record `10.5281/zenodo.24836569`** (https://zenodo.org/records/24836569, v1.0.1) — the `10.5281/zenodo.24835964` v1.0.0 record is superseded, not withdrawn. |
| [02 Structural provenance](02_persistent_structural_provenance.md) | Audit working draft — revised to academic grade 2026-10-29; **citations and figures supplied 2026-10-30** | Methods, results, populations and controls added; the stale A5/A6 passage resolved. **Supplied 2026-10-30:** §2 (Positioning) now carries inline citations and a five-source References section, every source read against a primary source and one candidate citation dropped as unverifiable; three figures generated from the committed artifacts. **Submission package built and checked 2026-11-02; rebuilt 2026-12-04:** it renders to a **16-page PDF** with **0** LaTeX errors and **0** overfull boxes — the wide audit tables are set a size down in portrait rather than rotated onto landscape pages, which had cost an orphaned heading and two almost blank sheets — and it is bundled with its three vector figures, checksums and manifest. **Published 2026-12-04; canonical record `10.5281/zenodo.24836579`** (https://zenodo.org/records/24836579, v1.0.1) — the `10.5281/zenodo.24835982` v1.0.0 record is superseded, not withdrawn. |
| [07 Architecture predictions reversed](07_architecture_predictions_reversed.md) — empirical draft, 2026-11-06; **three of five predictions reversed in the developmental direction** | Does the architecture's own motivational layer drive development? Each mechanism is disabled in its own colony and the verdict is scored on the predicted direction, not on movement. P1 (retention) and P4 (dreams) supported; P2 (contradiction's weight), P3 (question generation) and P5 (EIG) reversed; Phase K's matched ablations all contain zero. | Draft: not submitted for peer review. **Citations supplied 2026-12-04:** §9's "no external citations yet" paragraph is replaced by six sources — Nosek et al. for commitment before the run, Oudeyer & Kaplan for the mechanism family, Meyes et al. for the ablation method, Chaloner & Verdinelli for EIG as a design utility, Bland & Altman for the 98.33% interval, Fanelli for the growth of positive support — **four read in full and two in abstract only**, with a References section. **Submission package built and checked 2026-12-04:** it renders to a **9-page PDF** with **0** overfull and **0** underfull boxes and is added to the deposit as a third paper record; `.scratch/deposit/` and `zenodo-upload/` carry it beside Papers 01 and 02. **Published 2026-12-04; canonical record `10.5281/zenodo.24836589`** (https://zenodo.org/records/24836589, v1.0.1) — the `10.5281/zenodo.24836000` v1.0.0 record is superseded, not withdrawn. The archive pin (`fadece4`) carries this edition's source, its record and the renderer that produced the PDF. Tables checked by `tests/test_reversals_paper_numbers.py`. |
| [03 Curiosity through contradiction](03_curiosity_through_contradiction.md) | Hypothesis/evidence review — **revised 2026-11-06 to cite Paper 07's mechanism ablation** | The controlled internal intervention now exists: three of five preregistered predictions reversed, including contradiction's weight and question generation. Still missing: an **external** outcome, and intervals over independent worlds. No causal efficacy claim is established. |
| [04 Dream-driven exploration](04_dream_driven_structural_exploration.md) | Descriptive framework — **revised 2026-11-06 to cite Paper 07's no-dream arm** | The matched no-dream comparison now exists on an internal measure (development -1.000 per 100 cycles). Still missing: an external outcome, a matched random-candidate control, and the per-claim provenance split. |
| [00 Intelligence through structural descent](00_intelligence_through_structural_descent.md) | Philosophical framing — **audited against the code 2026-10-29** | **Audit complete:** two of the six architectural laws are contradicted by the implementation, one is untested on its own terms, one is contradicted in direction, and the manuscript's own factual errors are corrected. **Still open:** the recast into a position paper with literature engagement — an owner decision — and the Law II wording question. **Law II, owner ruling 2026-10-30:** keep the discrepancy disclosed and **defer the amendment** until it is settled whether the law is a design requirement or a description of V1's actual behavior; rewriting it to match the frozen engine would erase the distinction that makes the discrepancy meaningful. |
| [05 Cognitive isolation principle](05_cognitive_isolation_principle.md) | Historical hypothesis manuscript | Verify the incident and isolation claims against primary artifacts; remove unproved infinite-horizon guarantees. |
| [06 Ecology of beliefs](06_the_ecology_of_beliefs.md) | Historical hypothesis manuscript | Reconcile lifecycle and decay claims to the frozen engine and results; do not present unverified constants as findings. |

**Papers 01, 02 and 07 have completed submission packages; the other five drafts do not.** Every draft intentionally narrows its claims; none adds experiments or changes a preregistration. For 01, 02 and 07 the package is built and checked — rendered, numbers guarded, every cited artifact present — and the only open item is the owner's upload. Papers 00, 03, 04, 05 and 06 still stand behind the gates in the table above.

**Papers 01, 02 and 07 are published on Zenodo, each in two editions** (both 2026-12-04). **The v1.0.1 records are canonical** — they carry the corrected files, and the software record's `isDocumentedBy` links point at their concept DOIs. Cite these:

- Paper 01 — `10.5281/zenodo.24836569` — https://zenodo.org/records/24836569 (v1.0.1, canonical)
- Paper 02 — `10.5281/zenodo.24836579` — https://zenodo.org/records/24836579 (v1.0.1, canonical)
- Paper 07 — `10.5281/zenodo.24836589` — https://zenodo.org/records/24836589 (v1.0.1, canonical)

**The v1.0.0 records are superseded, not withdrawn:**

- Paper 01 — `10.5281/zenodo.24835964` — https://zenodo.org/records/24835964 (v1.0.0, superseded)
- Paper 02 — `10.5281/zenodo.24835982` — https://zenodo.org/records/24835982 (v1.0.0, superseded)
- Paper 07 — `10.5281/zenodo.24836000` — https://zenodo.org/records/24836000 (v1.0.0, superseded)

**Why six records and not two versions of three.** The v1.0.1 deposit was made about 24 minutes after the v1.0.0 one, before `benchmarks/zenodo_deposit.py` supported Zenodo's `actions/newversion`, so it created three fresh depositions instead of three new versions and each paper ended up in **two concept chains** rather than one chain of two versions. A published DOI cannot be un-minted or deleted, and both editions hold real, different content (v1.0.1 is the patch-level correction set: engine-version reconciliation, candidate-death narrowing, conclusion scoping, M5 rename, curriculum-claim tightening), so **the duplication is declared in the records rather than removed**: the v1.0.0 records carry `version: v1.0.0` and an `isObsoletedBy` relation to the v1.0.1 record, and the v1.0.1 records carry `version: v1.0.1` and the inverse `obsoletes` relation. `python -m benchmarks.zenodo_deposit --verify` asserts both. Each chain's `/versions` still reports one record: that residue is not repairable through metadata, and only a deposit made through `actions/newversion` keeps a single chain, which is what `--new-version` now does.

Each of the six records carries both its paper bundle and the reproduction bundle (REPRODUCE.md, ENVIRONMENT.json, all three paper PDFs, SHA256SUMS + SHA256SUMS.repro). The software record (v0.16.0) is `10.5281/zenodo.24815247` (concept DOI `10.5281/zenodo.24815245`). The inventory now reads eight manuscript files and **three published**.

## Building the deposit from a fresh workspace

The PDFs and bundles are disposable — `papers/build/` and `.scratch/deposit/` are gitignored — and neither pandoc nor pdfLaTeX is part of this repository. One command re-creates all of it:

```bash
python -m benchmarks.paper_build            # pinned toolchain, three PDFs, five bundles, manifest
python -m benchmarks.paper_build --check    # exit 1 if anything is absent or its checksum moved
python -m benchmarks.zenodo_upload          # the upload payload, in one place, with the checklist
```

`benchmarks/paper_toolchain.py` installs **pandoc 3.14** and **TinyTeX 2026.12** from pinned, SHA-256-verified archives under `$ORGANICA_PAPER_TOOLS` (default `~/.cache/organica-paper-tools`), outside the repository because `.scratch/` is discarded by a restore. The template's required styles are checked after installation, so a missing style fails at setup rather than mid-paper.

`python -m benchmarks.zenodo_upload` assembles the upload payload into `zenodo-upload/`: the three paper bundles, the software archive, the reproduction files and the four metadata records, with a `MANIFEST.json` of every file's checksum and a generated checklist naming the files and the order to publish them in — the software record first, then the papers, whose DOIs are added to the record's metadata afterwards. It is gitignored; `--check` recomputes every checksum.

## Two maps, kept side by side

**Research-program structure is not publication structure.** The layer map below orients a reader; it does not decide what gets published, and **not every item in the empirical layer is itself a paper**.

**Map 1 — the research program.** What the project contains, regardless of whether it is publishable:

| Layer | Content | Nature |
|---|---|---|
| **Theory** | the structural-descent framing and its alternative to the oracle metaphor (Paper 00); the engine's six architectural laws | position paper — not an empirical contribution |
| **Proposed mechanisms** | curiosity through contradiction (03), dream-driven exploration (04), the Gate 13 failure characterization (capacity, provenance separation, relation-level ranking) | hypotheses and analyses whose external efficacy is **not** established |
| **Empirical record** | Paper 01, Paper 02 — and, as **evidence sources rather than manuscripts**, the longitudinal study, Phase L, the audit-trace artifacts, the acquisition audits and the mechanism probes | the strongest evidence currently lives here |

**Map 2 — the publication map.** Which specific manuscript can make a coherent, evidence-backed contribution now:

1. **Paper 01**, revised as the empirical V1 account. **Core question: can developmental structure emerge in Organica 1?** Include the negative findings, the failed expectations and the boundaries. **Do not** fit the audit trace, Phase L, the capacity probes, the acquisition audits and every historical idea into one manuscript — give readers one question and answer it rigorously.
2. **Paper 02**, as a separate auditability paper. **Core question: can developmental decisions be reconstructed externally?** The answer is *partially, yes* — surviving state, **not** complete history and **not** unrestricted reconstruction. That nuance is what gives the paper its credibility.
3. **A theory/position paper from 00**, if one is wanted, after recasting it: original theory → predictions → what V1 supported → what V1 did not support → open questions. That version is much stronger than the original form.
4. **Keep 03 and 04 as hypotheses or reviews** until controlled mechanism-specific experiments test whether those mechanisms improve an external outcome. The current repository state does not support publishing them as empirical claims.
5. **Keep 05 and 06 out of the active submission queue** until they are substantially rewritten against the current engine and findings. **No claim in either is currently strengthened by recent work, and none should be described as if it were.** Specifically: **Paper 05's** strong isolation claim conflicts with the measured sleep-sourced relations in the temporal substrate (disclosed as D2; quantified in `docs/GATE13-RELATION-SEPARATION.md`), and **Paper 06's** major lifecycle, stability and lineage claims remain unverified against the current evidence. Paper 05 might instead become a paper about the **limits or failure** of cognitive isolation in Organica V1 — but that would be a **different paper**, not a revision.

## Claim-status vocabulary

Every claim is placed in one of **four** categories, not two. A claim that was **not established** is not a claim that was **refuted**, and **reversed** is a stronger statement than merely unsupported. **The scope is part of the status**: where the evidence splits, a compound status is required rather than a single word.

| Status | Meaning |
|---|---|
| **Supported within the tested scope** | evidence exists for the conditions tested |
| **Mixed / context-limited** | evidence varies by condition or interpretation; the restriction is part of the finding |
| **Reversed** | evidence points opposite the original prediction — and this does not establish that the opposite phenomenon never occurs |
| **Not established / not measured** | no valid conclusion yet; **this is not evidence of absence** |

Worked examples, in the wording the project uses:

| Claim | Status |
|---|---|
| Developmental structure forms and varies with experience | **Supported within the tested scope** |
| Phase L structural displacement occurs | **Measured; the protocol verdict `H3-L` remains inconclusive** |
| Organica performs belief revision better than simple baselines | **Reversed in Phase K's tested task**; this does not establish that no updating occurs |
| A continuous coherence–plasticity tradeoff | **Not established**; the preregistered Phase L verdict was inconclusive |
| Transfer | **No positive transfer demonstrated**; one measured cross-domain result was negative, while other forms remain untested |
| An advantage on held-out prediction at capacity 1,000 | **Not established**; the pooled margin crossed zero (no improvement detected), 15 confirmatory seeds, one run (Paper 01 §4.10) |
| Transfer on relations withheld from formation | **Not established**; the score improved and the preregistered provenance measure returned *not attributable*, so no transfer claim is made either way (Paper 01 §4.10) |
| Human-like learning | **Not established** |
| Complete historical reconstruction | **Not demonstrated**; the trace is bounded to surviving state |

## What is *not* a manuscript here

The Phase L characterization, the V1 synthesis, the audit-trace artifacts and the Gate 13 investigation are **research records**. They may support future manuscripts, but they are not manuscripts in this directory, and the inventory above stays **eight files, three published** (Papers 01, 02 and 07).

Two facts constrain what those records can be made to say:

- The Phase L preregistered verdict remains **`H3-L — INCONCLUSIVE`**. The Phase L *characterization* is a separate artifact and does not re-score the verdict.
- The acquisition study **stopped before measuring transfer**. Transfer was reported as *not measurable*; it is **not** a transfer failure, and it is **not** a transfer success.

## House style

- **American English** (`behavior`, `program`, `analyze`, `center`).
- Claims are never wider than the check behind them, every rate is reported against a named population, and every claim carries one of the four statuses above with its scope named.
- "Independently auditable" means independently **reconstructed from the engine's state**, never independently **replicated** by another laboratory.
