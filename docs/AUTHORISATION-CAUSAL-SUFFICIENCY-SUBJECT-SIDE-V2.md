# Authorisation — CAUSAL-SUFFICIENCY-SUBJECT-SIDE-V2

Dated 2026-12-19. The owner's words, quoted verbatim:

> I approve the drafted V2 grant text as written.

This is the dated grant required by
`docs/CAUSAL-SUFFICIENCY-SUBJECT-SIDE-PREREGISTRATION-V2.md` §16 before the
first cell. It names that pre-registration and its SHA-256:

- **Pre-registration:** `docs/CAUSAL-SUFFICIENCY-SUBJECT-SIDE-PREREGISTRATION-V2.md`
- **SHA-256:** `1541017a5389d79b1df4caf0bbcee156f82c9b763af3af582ab48d0a9a39779d`

No qualification cell and no primary cell runs before the owner approves this
grant.

After approval, this grant authorises only the V2 block frozen in that
pre-registration:

- **Qualification stage (G0):** five cells on `L1_hub1_t3_disjoint`, seeds
  `20350106`–`20350110`, rotations 0–4, 200 cycles per cell.
- **Primary seeds:** `20350101`–`20350105` (5 seeds).
- **Arms:** Control, Intervention, Sham — 3 arms per seed.
- **Cycles:** 200 per arm. Formation is cycles 0–109. Removal is at the
  cycle-110 boundary. Continuation is cycles 110–199.
- **Primary endpoint:** transfer-split log loss of the retained cycle-110
  predictor on cycles 150–199. Cycle 200 is the late time-course point only.
- **Removal:** the target tag's outgoing temporal edges from stored state at
  the cycle-110 boundary. Sham removal uses the fixed diagonally-opposite-cell
  tag. Selection is by world metadata, per §6.
- **Determinism rerun:** primary seed `20350101` run twice in separate
  processes, in every arm.
- **Gates, contrast and time course:** frozen G0–G7, contrast C, bootstrap
  rule and time-course classification in the pre-registration.
- **Artifacts:** `docs/causal_sufficiency_subject_side_v2.json`, parts under
  `docs/causal_sufficiency_subject_side_v2/parts/`, and
  `docs/CAUSAL-SUFFICIENCY-SUBJECT-SIDE-V2.md`.

If G0 fails, no primary cell runs. The failure is recorded as a qualification
failure, not as a causal `VOID` block.

This grant does not authorise an engine edit, a different seed, cycle count,
arm, target/sham rule, gate, contrast or removal point; an extra cell; reuse of
a V1 or other block's seed, part or row; or any capability, causal, retention or
general engine claim. V1 remains frozen `VOID` and is not re-read, re-scored or
reused.
