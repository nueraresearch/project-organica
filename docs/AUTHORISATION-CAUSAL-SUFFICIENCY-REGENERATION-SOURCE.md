# Authorisation — CAUSAL-SUFFICIENCY-REGENERATION-SOURCE

Dated 2026-12-21. The owner's instruction, quoted verbatim:

> Execute the pre-registered regeneration-source block defined in docs/CAUSAL-SUFFICIENCY-REGENERATION-SOURCE-PREREGISTRATION-2026-12-21.md against the shipped 0.18.0 build, and produce its result record.
>
> The block must follow the frozen proposal exactly: the 2x2 design (removal vs no removal, normal vs masked continuation from cycle 110), primary seeds 20510001–20510005, replicate 20510001, bootstrap seed 20510006, cycle-200 difference-in-differences endpoint, and the five labels NEW_EVIDENCE_REQUIRED, ORDINARY_REPETITION_SUFFICIENT, NEW_EVIDENCE_OPPOSED, INCONCLUSIVE, VOID. Do not change the engine, the frozen regeneration pre-registration, or the frozen regeneration harness. Freeze/record the new harness hash before running any cells, and keep the proposal document and its SHA-256 unchanged; if you must create the harness as a new file, record its hash in the result doc and log it in USER-MANUAL.md.

This is the dated grant required by
`docs/CAUSAL-SUFFICIENCY-REGENERATION-SOURCE-PREREGISTRATION-2026-12-21.md`
§10 before any harness build or cell. It names that pre-registration and its
SHA-256:

- **Pre-registration:** `docs/CAUSAL-SUFFICIENCY-REGENERATION-SOURCE-PREREGISTRATION-2026-12-21.md`
- **SHA-256:** `e4abe043bdb1f9f8572e90c19cb589fccc314a10808484e08d3b21836d5d3d75`

This grant authorises only the block frozen in that pre-registration:

- **Build:** none. Use the shipped `0.18.0` build unchanged.
- **Primary seeds:** `20510001`–`20510005` (5 fresh seeds).
- **Arms:** `no_removal_normal`, `removal_normal`, `no_removal_masked` and
  `removal_masked` — 4 arms per seed. Both removal arms use `durable=False`.
- **Cycles:** 200 per arm. Formation is cycles 0–109. Removal is at the
  cycle-110 boundary. Masked continuation skips held-cell to flip-P events in
  cycles 110–199.
- **Primary endpoint:**
  `late_transfer_split_log_loss_difference_in_differences_cycle_200`.
- **Determinism replicate:** primary seed `20510001` run in a second process
  in all four arms.
- **Bootstrap:** 10,000 replicates, seed `20510006`, 95% percentile interval
  of the mean `P_s`.
- **Gates, floor and decision mapping:** frozen G1–G9, floor, bootstrap and
  decision classes in §§6–9 of the pre-registration.
- **Artifacts:** `docs/causal_sufficiency_regeneration_source.json`, parts
  under `docs/causal_sufficiency_regeneration_source/parts/`, and
  `docs/CAUSAL-SUFFICIENCY-REGENERATION-SOURCE.md`.
- **Harness:** `benchmarks/causal_sufficiency_regeneration_source.py`, whose
  SHA-256 is fixed and recorded before any cell runs.

This grant does not authorise any engine change, version bump, pin change,
tag or promotion, any other seed, arm, cycle count, removal point, endpoint,
gate, threshold, contrast or post-hoc re-reading, or any change to the
regeneration pre-registration, grant, artifact, parts or page.
