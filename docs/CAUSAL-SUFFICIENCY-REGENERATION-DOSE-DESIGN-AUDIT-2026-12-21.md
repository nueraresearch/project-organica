# Design Audit — CAUSAL-SUFFICIENCY-REGENERATION-DOSE

**Dated:** 2026-12-21.

**Status:** audit record only. The proposal remains **PROPOSAL — NOT APPROVED, NOT FROZEN, NOT RUN**. No cell ran. No harness, artifact, part, grant or freeze record was created. No engine file, version, pin, tag or frozen governance document changed.

**Proposal:** [`CAUSAL-SUFFICIENCY-REGENERATION-DOSE-PREREGISTRATION-2026-12-21.md`](CAUSAL-SUFFICIENCY-REGENERATION-DOSE-PREREGISTRATION-2026-12-21.md).

- **SHA-256 before audit:** `046664a1b15182d3d13cc9d9df63d610d20db80d725c8fa7bb2399fd674c6827`
- **SHA-256 after audit corrections:** `ff186742f29ec6790615a83da5acb83b8995b01e19e3feb2130b544b316084c9`

The digest changed because the proposal is a draft. No grant or frozen record names the draft digest. This audit does not approve or freeze it.

## Method

Static review only. The audit read the proposal, the frozen regeneration-source proposal, harness, artifact and parts, the engine pin and stamp code, the temporal-edge removal code, the compositional world generator, and the git history of the `0.18.0` build. It generated no world and ran no cell.

The source block's five primary seeds had `102`–`122` held-cell to flip-P events each in cycles 110–199 (`docs/causal_sufficiency_regeneration_source.json`). The audit used those committed counts and did not infer new-seed counts.

## Findings and verdicts

| Item | First audit outcome | Final outcome after corrections |
|---|---|---|
| **(a) First-only versus full asymmetry and outcome wording** | **FAIL — overclaim.** The single arms take only the first matching event, while the normal arms take all matching events. The old reading said a positive contrast meant “predictive repair needs repeated presentations.” The design cannot separate that from decay of the one early event. | **PASS — corrected.** The question, hypothesis, primary endpoint, labels, readings and limits now name the first presentation alone and state both possible accounts, including early-event decay. |
| **(b) Every gate can fail** | **PASS — no vacuous gate.** All ten gates have a reachable failure condition. Two gate descriptions were tightened to state their failure conditions explicitly. | **PASS.** No gate condition was weakened or removed. |
| **(c) Arms isolate exposure amount** | **FAIL — overclaim.** The arms isolate the exposure schedule, not amount independently of timing. They also do not all share one residual state. | **PASS — corrected.** The text now says the single versus normal contrast adds the later matching events; amount and time of those added events are not separated. The response paragraphs share one residual state, and the no-removal paragraphs share another. |
| **(d) Claim status, cost and build reference** | **FAIL on the build commit; PASS on status and cost.** The proposal called `f6f435…` the `0.18.0` commit. That commit is `0.16.1`; the `0.18.0` bytes and pin landed in `8842ae1…`. | **PASS — corrected.** The proposal and dossier now name `8842ae1…` and explain the stale pin-head field. The proposal remains not approved, not frozen and not run. Cost is 30 primary + 6 replicate cells. |

### (a) First-only versus full asymmetry — FAIL, corrected

The two schedules share the generated world, the first matching event and every other trainable event. The `single` arms then ingest no later matching event; the `normal` arms ingest every later matching event. The old title, hypothesis and reading treated the contrast as a test of whether one presentation is enough and said a positive result means repair needs repeated presentations.

The design can support that narrower statement: under this first-event timing and horizon, the first presentation alone does not match normal continuation. It cannot separate a need for later presentations from decay of the early single presentation before cycle 200. The proposal now states both accounts in §1, §2, §8, §9 and §11, and renames the outcome labels and primary endpoint from `SINGLE…` to `FIRST_ONLY…`. No outcome was re-scored; none exists.

### (b) Gates — PASS, with explicit failure conditions

All ten gates can fail. The failure witnesses are:

- **G1 `shipped_build_identity`:** engine version or pin digest mismatch, pinned file change, wrong harness digest or runner label, or a subclass cell.
- **G2 `removal_fired`:** no outgoing row before removal, a removal arm keeps rows, or `edges_removed` differs from the pre-removal count; a no-removal arm changes its row count.
- **G3 `same_world_and_pre_continuation`:** world metadata, vocabulary, target, pre-removal row count, cycle-110 log loss or world observation rows differ across arms as specified.
- **G4 `exposure_schedule_fired`:** zero matching continuation events, wrong ingested or skipped counts, or the single arms ingest different events or a non-first event.
- **G5 `initial_effect_present`:** cycle-110 removal effect is at or below the floor, or fewer than 4 of 5 seeds are positive.
- **G6 `normal_regeneration_live`:** a seed has zero target outgoing rows at cycle 200, or the cycle-200 mean effect is not less than half the cycle-110 mean effect.
- **G7 `masked_deficit_present`:** mean masked deficit is at or below the floor, or fewer than 4 of 5 seeds are positive.
- **G8 `floor_measurable`:** a replicate part is missing, the replicate process identifier equals the primary process identifier, or a required log loss or derived contrast is missing.
- **G9 `endpoint_is_the_claim`:** the endpoint name or primary cycle is missing or wrong, a required transfer log loss is missing, or a structural count enters the primary contrast.
- **G10 `seed_axis_live`:** fewer than five seeds, or fewer than two distinct values on the world-digest, cycle-200 no-removal log-loss or cycle-110 normal removal-effect axis.

G8 and G9 now state their failure conditions explicitly. No other gate condition changed in substance.

### (c) Arm isolation — FAIL, corrected

Within each removal status, the arms hold the build, seed, world, generated event order, formation, removal boundary, evaluation split and all non-matching events fixed. They differ only in whether the matching held-cell to flip-P events are skipped, first-only or all ingested.

That isolates an **exposure schedule**. It does not isolate exposure amount: the full schedule adds events that occur later, so amount and the time of the added events move together. The proposal has no late-single arm. The audit removed the claim that the design measures “how much” evidence is needed or that the arms isolate amount independently. The title, §1, §2, §4, §9 and §11 now say first-only versus full.

The audit also found that the proposal said every arm had the same residual state. That is false across removal status: removal arms have zero target outgoing rows after the boundary, while no-removal arms retain theirs. §4 and §5 now say the three removal arms share one residual state and the three no-removal arms share another. G2 and G3 check that difference.

### (d) Claim status, cost and build reference — build reference FAIL, corrected

- **Claim status — PASS.** The proposal says **PROPOSAL — NOT APPROVED, NOT FROZEN, NOT RUN**. No `benchmarks/causal_sufficiency_regeneration_dose.py` exists. No regeneration-dose artifact, part, grant or freeze record exists. The seeds `20520001`–`20520006` appear only in the proposal, this audit record and the manual description.
- **Cost — PASS.** Six arms × five primary seeds = 30 primary cells. A second-process replicate of seed `20520001` in all six arms = 6 cells. Total = 36 cells. The bootstrap seed `20520006` is not a cell. This matches §6 and §10.
- **Build version and digest — PASS.** The package is `0.18.0`; `engine_pin --check` reports 14 files at `0.18.0`; `engine_stamp.engine_sha256()` is `430db60b2d82a13f98fe3cf5648638e30aa394a70991c19b927d7f00cf0131c8`, matching the proposal.
- **Build commit — FAIL, corrected.** The proposal called `f6f435df515f550873c9ac9dac38bac66bf4dcce` the `0.18.0` commit. Git shows that commit is `0.16.1` and is the parent of `8842ae136231a9fad5931050594f9bb4012aca9e`, where the `0.18.0` engine files and pin landed. The pin's `head_at_pin` field and `engine_stamp`'s `engine_commit` field read `f6f435…` because the pin was computed before the `0.18.0` commit existed. That field is pin-head provenance, not the source commit of the bytes. The proposal and dossier now state this. Gate G1 checks the version and digest derived from the pin, not the commit field, so no gate is weakened.

No `v0.18.0` tag exists. The proposal now says the build is unreleased. The frozen result pages and artifacts still carry the old `f6f435…` field; the audit left them unchanged to preserve their hashes.

## Corrections applied

- `docs/CAUSAL-SUFFICIENCY-REGENERATION-DOSE-PREREGISTRATION-2026-12-21.md`: retitled; narrowed hypothesis, endpoint, labels, readings and limits; added the schedule-isolation and residual-state corrections; corrected the build provenance; stated G8 and G9 failure conditions; linked this audit.
- `docs/ACADEMIC-ASSESSMENT-DOSSIER.md`: narrowed the next-question wording, linked this audit, and corrected the engine commit reference.
- `docs/USER-MANUAL.md`: updated the current proposal status paragraph and appended a revision-log row. The earlier historical row is unchanged.

## Verification

Verification ran after all edits and ran no cell.

- **Proposal state:** the status line is still **PROPOSAL — NOT APPROVED, NOT FROZEN, NOT RUN**. Its SHA-256 is `ff186742f29ec6790615a83da5acb83b8995b01e19e3feb2130b544b316084c9`, matching the value above.
- **No dose run material:** `benchmarks/causal_sufficiency_regeneration_dose.py` is absent. No regeneration-dose artifact, part, grant or freeze record is present. The dose seeds occur only in the proposal, this audit record and the manual.
- **Frozen hashes unchanged:**
  - regeneration-source pre-registration: `e4abe043bdb1f9f8572e90c19cb589fccc314a10808484e08d3b21836d5d3d75`
  - regeneration-source harness: `c75814f4133e78ed8256349868c1f478df0290ec963b55c8fac07e4b05d120dc`
  - regeneration pre-registration: `cd120138ff0d4b9709a4f6b78e205b4672be3fc6d5dec6f973ff40cb47797f66`
  - regeneration harness: `b3f385db818119245070f5df5c14d8d2bc3f394bea17a0ca53a0eb8fc621769e`
  - `docs/engine_pin.json`: `f0f76f60242a0b7e7d3db10c16542de1f84424a416a8272c70ca1eb63410d284`
  - `docs/governance_ops.json`: `86c790a9ba460a6453bdb2f3d362e597256414a92d975d6a8b9e6e48d5e25321`
  - source and regeneration authorisation files: `0881ed2cc3bb0ea6242b8a39799928403d4821b4b995df5826e8c182e1cbf0de` and `f38ec11cc9fd0fc2a6a932eb9b1fcba40390e34305828b642682729a6a420c01`
- **Focused tests:** `python -m pytest tests/test_doc_placeholders.py tests/test_causal_sufficiency_regeneration_source.py tests/test_causal_sufficiency_regeneration.py tests/test_engine_pin.py -q` returned `45 passed`; `tests/test_versioning.py -q` returned `12 passed`.
- **Frozen block checks:** `python -m benchmarks.causal_sufficiency_regeneration_source --check` and `python -m benchmarks.causal_sufficiency_regeneration --check` both returned `ok`.
- **Build and stamp checks:** `python -m benchmarks.engine_pin --check` returned `14 files at version 0.18.0`; `python -m benchmarks.engine_stamp --check` returned `241 artifact writer(s) checked, 17 historical artifact(s) grandfathered`.
- **Links:** every relative Markdown link in the proposal, this audit record and the dossier resolves.
- **Governance ops:** `tests/test_governance_ops.py` returns `1 failed, 25 passed` on both the clean base commit and the audited tree. The failure is pre-existing and unrelated to these edits; the evidence is below.

## Governance ops test attribution — pre-existing, unrelated

The `tests/test_governance_ops.py` failure is present on base commit `848a209fb691bdb41bdf6006c3de969639862be4` without the audit edits. The audit edits did not cause it.

- **Clean base copy:** `git archive HEAD | tar -x -C .scratch/base-audit-848a209` was taken from `HEAD` before the audit edits. That copy does not contain this audit record. `tests/test_governance_ops.py`, `benchmarks/governance_ops.py`, `docs/governance_ops.json`, `docs/engine_pin.json`, `organica/__init__.py`, `organica/memory.py` and `CHANGELOG.md` are byte-identical in that copy and in the working tree.
- **Same test result:** on the base copy, `python -m pytest tests/test_governance_ops.py -q` returned `1 failed, 25 passed` with exit 1. On the audited working tree, the same command returned the same `1 failed, 25 passed` with exit 1.
- **Same four findings in both copies:**
  1. `engine-changed` on `engine`: the pinned engine changed; every measured claim and decision needs review.
  2. `needs-review` on `decision:DECISION-0X-ENGINEERING-CHARTER`: depends on a changed artifact, `CHANGELOG.md`.
  3. `needs-review` on `decision:DECISION-G1-WITNESS`: depends on a changed artifact, `docs/engine_pin.json`.
  4. `needs-review` on `decision:DECISION-V2-RUNTIME-FAILURE`: depends on a changed artifact, `CHANGELOG.md`.
- **Same command output:** `python -m benchmarks.governance_ops --check` printed those four findings and `governance findings: 4`, and exited 1 in both copies.
- **Why it is unrelated:** the audit edits touch only `docs/ACADEMIC-ASSESSMENT-DOSSIER.md`, the dose proposal, this audit record and `docs/USER-MANUAL.md`. None is named in the four findings. The governance baseline records an older engine digest and older hashes for `docs/engine_pin.json` and `CHANGELOG.md`; those files already differ from the baseline on the clean base commit. The base commit is unchanged, and neither the engine, pin, `CHANGELOG.md` nor `docs/governance_ops.json` was edited here.
- **Disposition:** no document-only fix applies. `docs/governance_ops.json` stays unchanged at SHA-256 `86c790a9ba460a6453bdb2f3d362e597256414a92d975d6a8b9e6e48d5e25321`. Refreshing the governance baseline is outside this audit and was not done.

## What this audit does not do

- It does not approve, freeze, grant or run the dose block.
- It does not change the proposal's status, seeds, arms, endpoint formula, gates, floor, bootstrap, decision thresholds or cost.
- It does not change the frozen regeneration-source or regeneration proposals, harnesses, artifacts, parts, grants or pages.
- It does not change `docs/engine_pin.json`, the engine, the package version or any tag.
- It does not establish that the first-only versus full contrast separates amount from decay. A late-single arm or a graded-dose design needs a new pre-registration and a new approval.
