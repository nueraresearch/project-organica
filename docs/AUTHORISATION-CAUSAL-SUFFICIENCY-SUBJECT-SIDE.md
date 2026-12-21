# Authorisation — CAUSAL-SUFFICIENCY-SUBJECT-SIDE

Dated 2026-12-18. The owner's words, quoted verbatim:

> Subject Side Causal Sufficiency block run authorization granted.

This is the dated grant required by
`docs/CAUSAL-SUFFICIENCY-SUBJECT-SIDE-PREREGISTRATION.md` §16 before the first
cell. It authorises the collection, the frozen gates G1–G7, the contrast C
decision rule and the time-course classification, and the result artifact and
page, for the block frozen in that pre-registration:

- **Seeds:** `20261100`, `20261101`, `20261102`, `20261103`, `20261104`
  (5 primary seeds).
- **Arms:** Control, Intervention, Sham — 3 arms per seed.
- **Cycles:** 200 per arm (formation cycles 0–109, removal at the cycle-110
  boundary, continuation cycles 110–199).
- **Determinism rerun:** seed `20261100` run twice in separate processes, in
  every arm.
- **Removal:** the target tag's outgoing temporal edges from the organism's
  stored state at the cycle-110 boundary; sham removal uses the fixed
  diagonally-opposite-cell tag. Selection is by world metadata, per §6.
- **Endpoint:** transfer-split log loss (cycles 150–199) with the calibrated
  back-off `alpha = 256.0` and the tuned-bigram baseline, per §7.
- **Artifacts:** `docs/causal_sufficiency_subject_side.json`, per-cell parts
  under `docs/causal_sufficiency_subject_side/parts/`, and
  `docs/CAUSAL-SUFFICIENCY-SUBJECT-SIDE.md`, per §15.

This grant does not authorise an engine edit, a different seed, cycle count,
arm, target/sham rule, gate, contrast or removal point; an extra cell; reuse of
another block's seed, part or row; or any capability, causal, retention or
general engine claim. The block is subject-side only; the predictor-side arm is
not re-run here. Any positive result is an in-process direction, not a claim
about the shipped organism (pre-registration §14).
