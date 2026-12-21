# Academic Assessment Dossier — Project Organica

**Dated:** 2026-12-21

**Status:** navigation and summary. This document adds no new evidence. The cited artifacts and pre-registrations are authoritative. If this page disagrees with an artifact, the artifact wins.

## 1. Purpose

This page is the entry point for an academic reviewer who wants to assess the theory, the empirical record and the reproducibility of Project Organica. It separates what the repository claims, what it measures, what it does not claim, and where each record lives.

## 2. Theory in brief

Project Organica is a research codebase for a developmental machine intelligence. A program grows cognitive structures from an event stream through repeated sleep and consolidation cycles. It does not load pretrained weights. The built-in machinery is specified; the domain knowledge is not.

The objective is explainable AI, not general intelligence. The project tests whether three layers can be inspectable:

1. **Decisions:** the record shows what was available and what chose among it.
2. **Knowledge:** each structure carries a lineage back to evidence, and the lineage can be checked.
3. **Cognition:** development is recorded, so a change in the system is a difference in the record.

The theory is a bet about architectural structure, not a claim that the system is generally intelligent. The repository records negative results and limits beside positive ones. See the framing paper [`papers/00_intelligence_through_structural_descent.md`](../papers/00_intelligence_through_structural_descent.md), the design laws [`docs/DESIGN_LAWS.md`](DESIGN_LAWS.md), the V1 synthesis [`docs/V1-SYNTHESIS.md`](V1-SYNTHESIS.md), and the manuscript map [`papers/README.md`](../papers/README.md).

## 3. Current mechanism evidence chain (2026-12-21)

These three completed blocks form the current causal-sufficiency chain on the shipped `0.18.0` build. Each block was pre-registered, hashed and checked before or with its result. Each uses the same compositional world family and transfer-split log-loss readout.

| block | question | result | key numbers | record |
|---|---|---|---|---|
| **Subject-side causal sufficiency V2** | Is removal of the subject-side structure sufficient for the cycle-110 change? | Label `SUBJECT_SIDE_SUFFICIENT`; time-course class `REGENERATED` | cycle-110 contrast C mean `0.000724`, 95% bootstrap `[0.000311, 0.001112]`, floor `1e-6`; mean causal delta `0.001315` at cycle 110 and `0.0` at cycle 200 | [`CAUSAL-SUFFICIENCY-SUBJECT-SIDE-V2.md`](CAUSAL-SUFFICIENCY-SUBJECT-SIDE-V2.md), [`causal_sufficiency_subject_side_v2.json`](causal_sufficiency_subject_side_v2.json) |
| **Durable-removal regeneration** | Is store-time re-creation necessary for the removed structure to return? | Label `RECREATION_REQUIRED`; class `PERSISTS` | cycle-200 difference mean `0.001571`, 95% bootstrap `[0.001453, 0.001688]`, floor `1e-6`; tombstoned target rows stayed `0` through cycles 111–200 while the control returned to `15` | [`CAUSAL-SUFFICIENCY-REGENERATION.md`](CAUSAL-SUFFICIENCY-REGENERATION.md), [`causal_sufficiency_regeneration.json`](causal_sufficiency_regeneration.json) |
| **Regeneration source** | Does re-creation need new presentations of the held-cell to flip-P transitions during continuation? | Label `NEW_EVIDENCE_REQUIRED`; class `MASKING_INCREASES_EFFECT` | difference-in-differences values `[0.001750, 0.001454, 0.001321, 0.001274, 0.001943]`, mean `0.001548`, 95% bootstrap `[0.001329, 0.001780]`, floor `1e-6`; normal cycle-200 removal effect `0.0` in every seed; masked arms still returned to `14`–`15` target rows | [`CAUSAL-SUFFICIENCY-REGENERATION-SOURCE.md`](CAUSAL-SUFFICIENCY-REGENERATION-SOURCE.md), [`causal_sufficiency_regeneration_source.json`](causal_sufficiency_regeneration_source.json) |

**Next mechanism question, proposed only:** [`docs/CAUSAL-SUFFICIENCY-REGENERATION-DOSE-PREREGISTRATION-2026-12-21.md`](CAUSAL-SUFFICIENCY-REGENERATION-DOSE-PREREGISTRATION-2026-12-21.md). It asks whether the first new presentation of the held-cell to flip-P transition alone restores predictive regeneration, or whether later matching presentations are needed. The first-only versus full contrast does not separate exposure amount from early-event decay. The [design audit](CAUSAL-SUFFICIENCY-REGENERATION-DOSE-DESIGN-AUDIT-2026-12-21.md) corrected the proposal before approval. It is **not approved, not frozen and not run**.

## 4. What the current evidence supports, and what it does not

**Supported within the tested scope:** on the shipped `0.18.0` engine, the compositional world family, the declared seeds and the transfer-split readout, removal of the target's outgoing temporal rows causes a cycle-110 prediction loss; store-time re-creation is needed for the structure to return; normal continuation restores prediction; and withholding held-cell to flip-P presentations during continuation keeps prediction worse even when the target's outgoing row count returns.

**Not established:**

- any capability, transfer, retention or general engine claim;
- any claim outside the compositional world family, the `0.18.0` build, the five-seed blocks and the recorded horizons;
- natural-world performance, human-like cognition or general intelligence;
- independent replication by another laboratory;
- that the new mechanism chain is already written into a manuscript.

The new mechanism results are repository artifacts and a next pre-registration proposal. They are not yet part of Papers 01, 02 or 07. The manuscript status map is in [`papers/README.md`](../papers/README.md).

## 5. Integrity and reproducibility

- **Engine:** `0.18.0`, engine SHA-256 `430db60b2d82a13f98fe3cf5648638e30aa394a70991c19b927d7f00cf0131c8`. The `0.18.0` engine bytes and pin landed in commit `8842ae136231a9fad5931050594f9bb4012aca9e` (unreleased; no `v0.18.0` tag). The pin's `head_at_pin` field and the artifact `engine_commit` field read `f6f435df515f550873c9ac9dac38bac66bf4dcce`, the parent commit at which the pin was computed before the `0.18.0` files were committed. That field is pin-head provenance, not the commit that contains the `0.18.0` bytes.
- **Frozen regeneration-source proposal:** SHA-256 `e4abe043bdb1f9f8572e90c19cb589fccc314a10808484e08d3b21836d5d3d75`; **frozen harness:** `benchmarks/causal_sufficiency_regeneration_source.py`, SHA-256 `c75814f4133e78ed8256349868c1f478df0290ec963b55c8fac07e4b05d120dc`.
- **Frozen regeneration pre-registration:** SHA-256 `cd120138ff0d4b9709a4f6b78e205b4672be3fc6d5dec6f973ff40cb47797f66`; **frozen harness:** `benchmarks/causal_sufficiency_regeneration.py`, SHA-256 `b3f385db818119245070f5df5c14d8d2bc3f394bea17a0ca53a0eb8fc621769e`.
- **Artifacts:** every part records its pre-registration hash, its harness hash, its engine stamp and its process identifier; the result artifact records the same provenance and the canonical runner label.
- **Checks:** the focused suite includes placeholder safety, synthetic harness tests and the frozen regeneration tests. The checks below pass from a clean checkout after installing the test runner.

```bash
python -m pytest tests/test_doc_placeholders.py tests/test_causal_sufficiency_regeneration_source.py tests/test_causal_sufficiency_regeneration.py -q
python -m benchmarks.causal_sufficiency_regeneration_source --check
python -m benchmarks.causal_sufficiency_regeneration --check
python -m benchmarks.engine_pin --check
python -m benchmarks.engine_stamp --check
```

## 6. Where to read

- **Theory and framing:** [`papers/00_intelligence_through_structural_descent.md`](../papers/00_intelligence_through_structural_descent.md), [`docs/DESIGN_LAWS.md`](DESIGN_LAWS.md), [`docs/V1-SYNTHESIS.md`](V1-SYNTHESIS.md).
- **Empirical manuscripts and publication map:** [`papers/README.md`](../papers/README.md), Papers 01, 02 and 07.
- **Current mechanism pages:** [`CAUSAL-SUFFICIENCY-SUBJECT-SIDE-V2.md`](CAUSAL-SUFFICIENCY-SUBJECT-SIDE-V2.md), [`CAUSAL-SUFFICIENCY-REGENERATION.md`](CAUSAL-SUFFICIENCY-REGENERATION.md), [`CAUSAL-SUFFICIENCY-REGENERATION-SOURCE.md`](CAUSAL-SUFFICIENCY-REGENERATION-SOURCE.md).
- **Next proposal:** [`CAUSAL-SUFFICIENCY-REGENERATION-DOSE-PREREGISTRATION-2026-12-21.md`](CAUSAL-SUFFICIENCY-REGENERATION-DOSE-PREREGISTRATION-2026-12-21.md); **design audit:** [`CAUSAL-SUFFICIENCY-REGENERATION-DOSE-DESIGN-AUDIT-2026-12-21.md`](CAUSAL-SUFFICIENCY-REGENERATION-DOSE-DESIGN-AUDIT-2026-12-21.md).
- **Operating record:** [`docs/USER-MANUAL.md`](USER-MANUAL.md), including the dated decisions and revision log.
- **Frozen engine and provenance:** [`docs/V1-FREEZE.md`](V1-FREEZE.md), [`docs/engine_pin.json`](engine_pin.json), [`docs/FACTS-SHEET.md`](FACTS-SHEET.md).

## 7. Assessment limits

The evidence is from controlled synthetic worlds on one engine family. The blocks are mechanism probes with five primary seeds and one replicate seed each. They test whether a specific relation reappears and whether prediction recovers. They do not test external tasks, broad transfer, natural language, general intelligence or independent replication. A reader should use the claim statuses and scope statements in the cited artifacts, not this summary, as the final authority.
