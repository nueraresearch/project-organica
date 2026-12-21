# Authorisation — CAUSAL-SUFFICIENCY-REGENERATION

Dated 2026-12-21. The owner's words, quoted verbatim:

> I approve the new regeneration proposal at docs/CAUSAL-SUFFICIENCY-REGENERATION-PREREGISTRATION-2026-12-21.md with SHA-256 cd120138ff0d4b9709a4f6b78e205b4672be3fc6d5dec6f973ff40cb47797f66. Implement the one-rule 0.18.0 build and run the pre-registered three-arm block exactly as written.

This is the dated grant required by
`docs/CAUSAL-SUFFICIENCY-REGENERATION-PREREGISTRATION-2026-12-21.md` §10
before any build change or cell. It names that pre-registration and its
SHA-256:

- **Pre-registration:** `docs/CAUSAL-SUFFICIENCY-REGENERATION-PREREGISTRATION-2026-12-21.md`
- **SHA-256:** `cd120138ff0d4b9709a4f6b78e205b4672be3fc6d5dec6f973ff40cb47797f66`

After approval, this grant authorises only the block frozen in that
pre-registration:

- **Build:** the one-rule `0.18.0` build in §3 (durable removal), with its
  version bump, engine pin and tests.
- **Primary seeds:** `20500101`–`20500105` (5 fresh seeds).
- **Arms:** `no_removal`, `removal_control` (`durable=False`) and
  `durable_removal` (`durable=True`) — 3 arms per seed.
- **Cycles:** 200 per arm. Formation is cycles 0–109. Removal is at the
  cycle-110 boundary. Continuation is cycles 110–199.
- **Primary endpoint:** `late_transfer_split_log_loss_difference_cycle_200`,
  `durable_removal` minus `removal_control` at cycle 200, paired over the
  five primary seeds.
- **Determinism replicate:** primary seed `20500101` run in a second process
  in all three arms.
- **Gates, floor, bootstrap and decision mapping:** frozen G1–G8, floor,
  bootstrap and decision classes in §§6–9 of the pre-registration.
- **Artifacts:** `docs/causal_sufficiency_regeneration.json`, parts under
  `docs/causal_sufficiency_regeneration/parts/`, and
  `docs/CAUSAL-SUFFICIENCY-REGENERATION.md`.

This grant does not authorise any other engine change, seed, arm, cycle
count, removal point, endpoint, gate, threshold, contrast, tag, promotion or
post-hoc re-reading. V1 and V2 remain frozen and unchanged.
