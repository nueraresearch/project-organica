# Stage B — seed-allocation record for the 0.16.1 build

**Re-pinned 2026-12-10; the file keeps its `0.16.0` name.** It was drafted against the 0.16.0 build,
and the path is the one the runner reads and every other document links (`§7`), so renaming it would
break those pointers for a version string. The block is named by the engine version the tree under it
reports — `build_identity()` in `benchmarks/stage_b_runner.py` sets `block` from
`engine_stamp.engine_version()` — so a block that runs on 0.16.1 is **the 0.16.1 block**. The history
of the header and the reason for the re-pin are in the dated note before §7.1.

**Status: DRAFT — HELD, NOT PUT FORWARD FOR SIGNATURE WHILE §7.2 STANDS. NOTHING IS ALLOCATED, NO
CELL HAS RUN, AND NO SEED HAS BEEN DRAWN BY THIS DOCUMENT.**

**The resolution-rule preflight does not pass, on either design band.** On Phase L's **twelve**
design-block cells (2026-11-29) the within-configuration onset SD is **0.47–1.25** cycles against
the protocol's **3.0**-cycle floor, while the same rule passes on the 0.9.0 block's realised onsets.
A second band of three fresh seeds, reserved and run on **2026-12-03** before anything was signed,
leaves it failing: the pooled SD over all **24** cells is **0.76–1.57**, and every band-2 SD falls
inside the **0.47–1.25** interval band 1 spans — the compression is the build's, not three seeds'.
That is a protocol-level finding for the owner (§7.1, §7.2), not a parameter of this record: no
threshold, seed, build or prior verdict was changed, and no Stage B seed was spent.

**Dated:** 2026-11-24. **Prepared by:** the agent, at the owner's request. **The decision is the
owner's; the wording of this record is not.** This is the record the owner signs; the machine file a
runner reads is a separate dated artifact (see §7).

**Build under allocation:** engine **0.16.1**, commit `61237950781c1206373b8cb256e4b99014c39e3f`,
engine SHA-256 `429f7f7506d5a48ea1b6bf08b1078d145908fa15b1502010b448fad7dc67437c`. This is the build
`docs/stage_b_protocol.json` and `docs/engine_pin.json` already name; the header said 0.16.0 until
2026-12-10, and the note before §7.1 records the change and its evidence. A different engine byte or
commit voids this allocation and needs a new signature.

---

## 1. What is being allocated, and what the block's status actually is

The reserved block is **724 integers, `700000001`–`700000724`** — chosen as one plain block before
any Stage B world, so that no value reads as a calendar date.

| range | count | status on 2026-11-24 |
| --- | --- | --- |
| `700000001`–`700000180` | 180 | **spent** — `2:1`, 2026-11-04 block |
| `700000181`–`700000360` | 180 | **spent** — `3:1`, 2026-11-04 block |
| `700000361`–`700000540` | 180 | **spent** — `4:1`, 2026-11-04 block |
| `700000541`–`700000720` | 180 | **spent** — `6:1`, 2026-11-04 block |
| `700000721`–`700000724` | 4 | **never drawn** — spares, reserved |

**The 720 pre-assigned seeds are not fresh.** They were allocated on **2026-11-03**
(`docs/stage_b_allocation.json`) and spent by the block that ran on **2026-11-04**: 720 cells, **587
scored**, verdict **`NOT SUPPORTED`** in all four configurations (`docs/stage_b_results.md`). The
owner's decision of 2026-11-04 (`DECISION-STAGE-B-SEQUENCE.md` §D14) records that all 720 remain
spent and that a repeat on the same clock is not authorised.

So this record asks for something specific and narrow: **a second use of integers already spent, on
a different instrument.** Signing it is what authorises that re-use. Three consequences are part of
the record and not of the fine print:

1. **The 0.9.0 block stands.** Its allocation, its cells, its verdict and its result page are not
   re-scored, rescored, merged, replaced or withdrawn. `docs/stage_b_allocation.json` is **not
   overwritten**: the signed 0.16.0 record is written to its own path (§7).
2. **This is not a replication.** `DECISION-STAGE-B-SEQUENCE.md` §D15 already rules that a later
   engine may not be used to produce "the same" block: a different engine is a different measurement
   instrument and needs its own pre-registration. The 0.16.1 block is named *the 0.16.1 block*; its
   result may be compared to the 0.9.0 result and may not be presented as reproducing it.
3. **The four spares do not make this a fresh block.** Four seeds cannot carry a 180-per-
   configuration conjunction. This record does not draw them, and substitution remains closed: a
   censored world releases its seed to no one.

## 2. Cost, restated before anything is allocated

### 2.1 Plan arithmetic

| quantity | value | source |
| --- | --- | --- |
| worlds | **720** (180 per configuration) | `docs/stage_b_protocol.json` → `sample_size` |
| median horizon by configuration | `2:1` **649**, `3:1` **514**, `4:1` **472**, `6:1` **439** cycles | `stage_b_protocol.json` → `clock.median_horizon_by_config_cycles` |
| total cycles at those horizons | **373,320** | `stage_b_protocol.json` → `cost.cycles_total` |
| bound if every world ran 600 cycles | **144,000** | `stage_b_protocol.json` → `cost.cycles_if_every_world_ran_600` |
| relative to Phase L | **2.5925×** | `stage_b_protocol.json` → `cost.relative_to_phase_l` |

### 2.2 Measured rate on 0.16.0

`docs/stage_b_cost_estimate_0.16.0.json` re-times the **same 10 design-block cells** on the shipped
build, run with `--no-cache` and one cell at a time: **0.054242–0.074053 s/cycle**, mean
**0.063806**, which is **4.49× faster** than the 0.9.x rate below. The cells are consumed design
seeds (`20261023`–`20261025`), not Stage B seeds; nothing was allocated and no confirmatory world
ran. The measurement is stamped `engine_version 0.16.0`, `engine_commit 716da31`.
That commit is the 0.16.0 pin's checkout, not the commit that holds the hashed bytes: the measured
byte set is the 0.16.0 file map first committed at `3e2412f`, whose digest is `25843ded…`, and
`docs/stage_b_cost_estimate_0.16.0.json` carries the dated `stamp_provenance` note that records it
(2026-12-10). The note corrects the reading of the commit field; it changes no rate, hour or cell
on this page.

| total cycles | where it comes from | 0.9.x at 0.286542 s/cycle | 0.16.0 at 0.063806 s/cycle |
| --- | --- | --- | --- |
| **366,120** | the estimate's per-world counts, 639/504/462/429 | **29.14 serial h** (23.94–32.37) | **6.49 serial h** (5.52–7.53) |
| **373,320** | the protocol's median horizons, 649/514/472/439 | **29.71 serial h** | **6.62 serial h** (5.62–7.68) |
| the 7,200-cycle difference | 720 worlds × 10 cycles | 0.57 h | **0.13 h** |

At the same two-worker efficiency of 0.994 the 0.16.0 rate gives **1.63 wall hours on four workers**
at 366,120 cycles and **1.66** at 373,320. Per configuration at the protocol's horizons: `2:1`
**2.07 h**, `3:1` **1.64 h**, `4:1` **1.51 h**, `6:1` **1.40 h**.

**The 7,200-cycle difference is not a re-measurement.** It is the horizon set: the protocol
multiplies its median horizons by 180, and the cost estimate multiplies the per-world counts it was
built from (horizon − 1, because the last test cycle is scored from the window it opens) by 180. This
record still does not choose one: 6.49 and 6.62 are the same measurement applied to both totals.

The 0.9.x artifacts (`docs/stage_b_cost_estimate.json`, `docs/stage_b_rate_check.json`) are left
exactly as committed, because they are the record of what that build cost. The 0.16.0 measurement is
written beside them as `docs/stage_b_cost_estimate_0.16.0.json` and
`docs/stage_b_rate_check_0.16.0.json`, and neither replaces the other.

### 2.3 What the cost is not

- **It is measured on one machine, one serial run per cell, and one build.** The ten cells above ran
  one at a time on a **4-CPU** VM; the 0.9.x artifact recorded **8 CPUs**, and its cells did not record
  how many workers shared the machine, so the wall-hour columns are not like-for-like across machines.
  Only the seconds-per-cycle figures are compared here. The parallel efficiency of 0.994 is carried
  from the 0.9.x two-worker smoke and was **not** re-measured on this build, so 1.63 wall hours is a
  projection from a serial measurement, not a parallel one.
- **The rate is not the only thing that changed between the builds.** In the same ten smoke cells the
  onsets on 0.16.0 are **110–162 cycles**, against 219–530 on the design block, and the `2:1` seed
  `20261023` that was **censored** there confirms at 161. That is a design difference seen in smoke,
  **not a Stage B result**: it does not re-score 0.9.0, it is not a measurement of onset, and the
  horizons in §2.1 are still the 0.9.x medians. It is why precondition 2 exists.
- **It is planning-only and wall-clock only.** No monetary cost is claimed, no cluster is named, and
  the estimate assumes the per-cycle rate transfers across configurations through the cycle count.
  `docs/stage_b_rate_check_0.16.0.json` still returns `proportional_within_measured_range: false`,
  exactly as the 0.9.x check did, so that assumption remains untested by this measurement.
- **It has to be re-run if the machine or the build changes.** 0.063806 s/cycle is a property of this
  build on this hardware: a campaign on other hardware, or on a later build, re-runs `--rate-check`
  and `--estimate` rather than quoting it.

## 3. The reliability assumption, restated

**Reliability is not measured.** The engine is deterministic per seed, so re-running a world is not a
replication and no test-retest estimate exists (`stage_b_protocol.json` →
`sample_size.reliability_measured: false`). The block is sized at a **declared planning assumption of
ρ = 0.50**, and `planning_assumption_is_established_lower_bound` is **false**.

| assumed reliability ρ | observed effect (Spearman) | worlds per configuration (ladder) |
| --- | --- | --- |
| 1.00 | 0.500 | 48 |
| 0.90 | 0.474 | 54 |
| 0.80 | 0.446 | 62 |
| 0.70 | 0.417 | 72 |
| 0.60 | 0.386 | 85 |
| **0.50 (declared)** | **0.352** | **104** |
| 0.40 | 0.314 | 131 |
| 0.30 | 0.272 | 177 |

**The block is 180, not 104, and the difference is the conjunction.** The claim is that the relation
holds in **every** claimed configuration, so the block is the smallest tested size whose lower 95 %
Monte-Carlo bound on the four-configuration conjunction clears the 0.90 bar:

| size | per configuration | conjunction | lower bound | clears |
| --- | --- | --- | --- | --- |
| 150 | 0.9750 | 0.9037 | 0.8470 | no |
| 160 | 0.9775 | 0.9130 | 0.8588 | no |
| **180** | **0.9975** | **0.9900** | **0.9706** | **yes — smallest tested** |
| 200 | 0.9950 | 0.9801 | 0.9531 | yes |

Three limits are stated rather than left implicit:

- **ρ = 0.50 is the worst instrument the claim could survive, not a measured floor.** At ρ < 0.50 the
  conjunction is weaker than 0.9706 and **is not re-derived here**. The ladder's 177 worlds at ρ = 0.30
  fits inside 180, but that is a per-configuration count, not the conjunction gate.
- **A null result under a lower true reliability is not evidence of absence.** If the relation is
  absent on 0.16.0, the reading is bounded by this assumption, not licensed past it.
- **200 is not smaller and its bound is lower than 180's** — Monte Carlo, not a monotone curve. 180 is
  selected by the pre-declared rule, not by preferring a round number.

## 4. What this record does not restate, because it is the protocol's

The hypothesis, the predictor (confirmed onset of `DI`), the endpoint (`revision_held_out`), the
eligibility rule (`onset + 101 ≤ horizon`), the falsifiers, the outcomes table and the analysis are
frozen in `docs/STAGE-B-PROTOCOL.md` and `docs/stage_b_protocol.json`. This record changes **no**
parameter in them. Two inherited facts the owner should have in view:

- **The `2:1` shortfall is a property of the 0.9.0 clock and build.** That block scored 47 of 180
  `2:1` worlds; a repeat on the same clock reproduced that fraction by construction (§D14). The
  0.16.0 onset distribution is now measured on twelve design-block cells and does **not** carry the
  0.9.x spread (§7.1), but the scoreable fraction of each arm on this build is still unknown until
  the block runs — it is not carried over from the 0.9.0 block.
- **The 0.05-nat effect gap is a model, not an identity** (linear in standardised units, across-world
  SD 0.05). Authorising the block does not make it an identity.

## 5. What the signature authorises

Signing this record — §8, which is **held, not withdrawn** (§7.2) — authorises **only**:

1. The **720 pre-assigned seeds** `700000001`–`700000720`, 180 per configuration, to be spent by a
   Stage B block on the **0.16.1 build named above** — as a second use of spent integers, named the
   **0.16.1 block**.
2. That block's cells to be run against the frozen protocol's predictor, endpoint, eligibility rule
   and analysis, unchanged.
3. The four spares `700000721`–`700000724` to stay **undrawn**, with substitution **closed**.

It authorises **no cell by itself**: allocation is permission, and the first cell remains a separate
deliberate invocation of the runner.

## 6. What the signature does not do

- It does not run anything, generate a world, or spend a seed.
- It does not re-score, replace, merge with, or replicate the 0.9.0 block, and it does not reopen its
  `NOT SUPPORTED` verdict.
- It does not answer eligibility for any configuration, does not make ρ = 0.50 an established lower
  bound, and does not make the 0.05-nat gap an identity.
- It does not authorise a second block, a re-centred clock, a new endpoint, an engine change or a
  version bump. A re-centred clock is a new pre-registration with its own allocation (§D14).
- It does not authorise the four spares under any circumstance in this record.

## 7. What must be true before the first cell — build, not number

These are preconditions, not parameters, and none of them is satisfied by signing:

1. **The machine record exists at its own path, and names this block and build.** The signed
   document is written as `docs/stage_b_allocation_0.16.0.json`, and the 0.9.0
   `docs/stage_b_allocation.json` is left untouched. The runner now reads **only** the
   `docs/stage_b_allocation_0.16.0.json` path, and it refuses any record that does not carry an
   `identity` naming **this** block and **this** build — `{"block": "0.16.1", "engine_version":
   "0.16.1", "engine_commit": …,
   "engine_sha256": …}`, the block and the three build fields this record's header now names —
   alongside `allocated: true` and the 720 seeds. **With the header re-pinned to 0.16.1 this identity
   is accepted on this tree; it was refused while the header said 0.16.0.**

   That check is not a formality. The 720 integers are the ones the 0.9.0 block spent, and its
   record allocates every one of them with `allocated: true`; read by content alone it would
   authorise a 0.16.1 cell. `--self-test` reads that committed file and proves it is refused, and
   refuses in the same way a record naming another block, another commit, or no identity at all.
   What remains is the signature and the file: the agent writes neither.
2. **A preflight on this build — done 2026-12-10, on the tree's 0.16.1 build; see the note below.**
   `benchmarks.stage_b_runner --self-test` returned **17 of 17** checks true, including the two
   that refuse the committed 0.9.0 record and a record naming no block or build, and one consumed
   design-block cell (`6:1`, seed `20261023`) ran the whole path: onset **111**, eligible, **32**
   withheld-pair occurrences and mean held-out loss **0.148651**. A design-block cell is smoke, not
   a Stage B cell.
3. **A measured cost on this build — done 2026-11-27.** `--rate-check` and `--estimate` were re-run
   on 0.16.0 over the ten design-block cells and written to `stage_b_cost_estimate_0.16.0.json` and
   `stage_b_rate_check_0.16.0.json`: **0.063806 s/cycle**, **6.49 serial hours** at the estimate's
   366,120 cycles and **6.62** at the protocol's 373,320. What remains open is not the measurement but
   its scope — one 4-CPU machine, one serial run per cell, and a parallel efficiency carried from the
   0.9.x smoke (§2.3). Re-run it if the campaign runs on different hardware or a later build.
4. **The protocol's status block stops saying "NOT RUN" — done 2026-11-27.** `docs/stage_b_protocol.json`
   now scopes `seeds_allocated: 0` and `worlds_run: 0` to the 0.16.1 block and records the 0.9.0 block
   under `status.prior_block`: 720 worlds, 587 eligible and scored, `NOT SUPPORTED`, `re_scored: false`,
   `is_a_replication: false`. `docs/STAGE-B-PROTOCOL.md`'s header, its "no relation has been computed"
   paragraph, §11 and the review-sequencing line were restated to match, with a dated correction note in
   §11. No parameter, horizon, seed, criterion or verdict changed — a status correction owed whether or
   not this allocation is signed.

5. **The resolution rule does not hold on this build — preflight 2026-11-29, second band 2026-12-03.**
   `python -m benchmarks.stage_b_resolution_preflight` applies the protocol's own criterion —
   within-configuration onset SD of at least **3.0** cycles, reported with the IQR, range and
   distinct-value count — to every design-block cell on 0.16.0: **twelve** on Phase L's seeds (§7.1),
   **twenty-four** once a second band of three fresh seeds was run (§7.2). Every configuration fails
   it on both. The one build action the memo named — more design-block cells — has now been taken and
   did not move the spread; no threshold was moved either, because the bar is read from
   `docs/di_transition_construct.json` and it is the number the 0.9.x calibrations passed. The
   decision it leaves with the owner is narrowed in §7.2.

**Note, 2026-12-10 — the preflight passes on this tree's 0.16.1 build, and the header was re-pinned to
match it.** The two preflight runs above were made in this working tree, whose
`organica/__init__.py` says **0.16.1**, so `engine_stamp` stamped them `0.16.1` / `6123795` /
`429f7f75…`, and `docs/stage_b_runner_self_test.json` now carries that stamp. Handing
`stage_b_runner.check_identity` a record with the header identity this section carried before the
re-pin (`block` `0.16.0`, commit `716da31`, sha `25843ded…`) was **refused**: "the allocation record
names block '0.16.0', not '0.16.1'" — so a signature written against the header as it stood could not
authorise a cell on this tree. Git history bounds the difference: after the 0.16.0 build (`3e2412f`)
the only commit touching `organica/` is `383ac35`, which changes one line of `organica/__init__.py` —
the version string — so the behaviour exercised is the 0.16.0 engine. That is a statement about
behaviour, and neither the pin nor the guard is about behaviour: they name bytes, which is why the
header had to move rather than the guard.

**The re-pin itself, 2026-12-10.** At the owner's direction the header now names engine **0.16.1** at
`6123795` with sha `429f7f75…` — the identity `docs/engine_pin.json` and `docs/stage_b_protocol.json`
already carried, so this record catches up with them rather than moving ahead of them. The decision it
records is narrow: **the version string is not a new instrument here.** The evidence is the history
above (one commit, one line, `organica/__init__.py`), and it is evidence for behaviour only; the
record still names bytes, and those bytes are now the tree's. Nothing else moved: no threshold, seed,
cell, criterion, verdict or cost figure changed, §7.1 and §7.2 still report cells stamped 0.16.0
because that is the build they ran on, and §8 is still **held** under §7.2. What remains is the
signature and the machine record at `docs/stage_b_allocation_0.16.0.json`, and both are the owner's.

### 7.1 Resolution-rule preflight on 0.16.0 — does not pass (2026-11-29)

The protocol states the criterion in `docs/stage_b_protocol.json` →
`eligibility.resolution_rule`. `benchmarks/stage_b_resolution_preflight.py` applies it with the
construct record's own distribution function and its own bar to the twelve design-block cells (four
configurations × seeds `20261023`–`20261025`), and writes
`docs/stage_b_resolution_preflight.json` stamped `engine_version 0.16.0`, `engine_commit 716da31`.
That commit is the 0.16.0 pin's checkout, not the commit that holds the hashed bytes: the cells' byte
set is the 0.16.0 file map first committed at `3e2412f`, and the artifact's dated `stamp_provenance`
note records it (2026-12-10).
All twelve cells are uncensored and eligible, so this is not censoring: onset is defined everywhere
and it lands in a one-to-three-cycle band.

| configuration | onsets (cycles) | SD | IQR | range | distinct | SD as a share of the bar | pass |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `2:1` | 161, 160, 162 | **0.816** | 1.0 | 160–162 | 3 | 0.27 | **no** |
| `3:1` | 126, 128, 128 | **0.943** | 1.0 | 126–128 | 2 | 0.31 | **no** |
| `4:1` | 118, 116, 119 | **1.247** | 1.5 | 116–119 | 3 | 0.42 | **no** |
| `6:1` | 111, 111, 110 | **0.471** | 0.5 | 110–111 | 2 | 0.16 | **no** |

The same rule applied to the **0.9.0** block's realised onsets passes in every configuration — SD
**16.03** (`2:1`, n = 47), **20.15**, **13.08**, **10.18** (n = 180) — and the construct record's
0.9.x calibration passes at SD **12.4–27.3**. Those onsets span 200–538 cycles; the 0.16.0 cells
span 110–162. The change is the build, not the rule.

Three readings, kept apart:

- **What is measured.** The design block does not demonstrate the criterion. That is all the twelve
  cells say, and it is said with the protocol's own definition rather than a new one.
- **What it implies for the block.** Under a normal sample model, a 180-world block whose true SD
  were the design-block value would need its realised variance to be **5.8–40.5×** that estimate to
  clear 3.0. The bar would come within three standard errors of its sampling distribution only if
  the twelve cells understated the true SD by **2.1–5.6×**. The preflight does not decide the
  confirmatory block's realisation; it says the design block is not a demonstration, and a pass
  would need a spread these cells do not show.
- **What it does not do.** It does not re-score the 0.9.0 verdict, does not move the 3.0-cycle bar,
  does not declare the block void, and does not choose between the owner's options. It runs no
  engine and allocates no seed. It also does not turn the earlier "110–162 in smoke" observation
  into a result: three cells per configuration rest on two degrees of freedom, which is why the
  artifact reports the reachability arithmetic and states it as arithmetic.

**The decision this leaves to the owner, not the agent:** whether to sign an allocation whose
predictor has not demonstrated its own resolution criterion on this build; to re-centre the clock or
redesign the world so onset varies again; or to amend the criterion in the protocol — a dated
amendment with its own pre-registration, not an edit to this record. Signing resolves none of the
three. **§7.2 takes the check the memo put before all three — more design-block cells — and narrows
the choice.**

### 7.2 The enlargement: twelve more design-block cells (2026-12-03)

The memo that accompanied this record ended on a check that precedes all three options: more
design-block cells, which consume no Stage B seed, need no signature and cost minutes per cell. On
**2026-12-03** the owner took that path, and the cells were run before anything was signed. Three
fresh design seeds — `20261501`–`20261503`, reserved for this on the same date, disjoint from the
724-integer block and from every block the census records — were added to the design block, which now
holds **six** seeds and **24** cells. `benchmarks/stage_b_stream_withholding.py` names the two bands
(`DESIGN_BAND_1`, `DESIGN_BAND_2`); `benchmarks/stage_b_resolution_preflight.py` reports the pooled
figure and the split beside it, and refuses any subset of the block. The block is also checked
before it is read: `design_seed_problems` requires the two bands to be disjoint and every design
seed to lie outside `700000001`–`700000724`, spares included, and the preflight refuses a block
that fails it — the runner treats any seed in `DESIGN_SEEDS` as smoke before it consults the block,
so a mistyped one would be spent rather than exercised. No threshold, seed, build or verdict
changed, and no Stage B seed was drawn.

| configuration | band 1 onsets (cycles) | SD | band 2 onsets (cycles) | SD | pooled onsets (cycles) | pooled SD | IQR | range | distinct | SD ÷ bar |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `2:1` | 161, 160, 162 | 0.816 | 165, 162, 163 | 1.247 | 161, 160, 162, 165, 162, 163 | **1.572** | 1.5 | 160–165 | 5 | 0.52 |
| `3:1` | 126, 128, 128 | 0.943 | 128, 127, 128 | 0.471 | 126, 128, 128, 128, 127, 128 | **0.764** | 0.75 | 126–128 | 3 | 0.25 |
| `4:1` | 118, 116, 119 | 1.247 | 117, 118, 117 | 0.471 | 118, 116, 119, 117, 118, 117 | **0.957** | 1.0 | 116–119 | 4 | 0.32 |
| `6:1` | 111, 111, 110 | 0.471 | 110, 109, 109 | 0.471 | 111, 111, 110, 110, 109, 109 | **0.816** | 1.5 | 109–111 | 3 | 0.27 |

All twenty-four cells are uncensored and eligible. **The second band is not a different build and it
is not a different bar**: the same onsets on a one-cycle grid, one to three cycles apart, and every
band-2 SD falls inside the 0.47–1.25 interval band 1 spans.

**What the enlargement settles.** The memo said a climb toward 3.0 would materially improve Option A's
case, and that persistence would leave A a near-certain out-of-scope spend. It persisted, and A's case
did not improve: the pooled variance would now have to be **3.6–15.4×** what these 24 cells show for a
180-world block to clear 3.0, a χ² of **652–2,417** against a χ²(179) whose mean is 179 and whose SD
is 18.9 — **25–137 SD** above what sampling produces. As a sampling question, the true SD would have
to be **1.7–3.4×** the pooled estimate before the bar came within three standard errors of the
confirmatory block's realisation. This is §7.1's arithmetic on six cells per configuration instead of
three, so it rests on five degrees of freedom rather than two.

**What it does not settle.** Six cells per configuration can separate "near 1" from "near 3"; it
cannot resolve a truth near 2, and it says nothing about the memo's other flip condition for
re-centring — that the compression is a **clock or world parameter** rather than 0.16.0's DI dynamics.
Re-centring costs ≈ **7.5 serial hours** and re-enters the same 3.0-cycle bar, so its case rests on a
single-variable world or clock arm, not on persistence alone.

**The choice this leaves with the owner** is narrower than §7.1's three. Signing as drafted (§7.1's
first option) no longer has a premise to stand on: the block would be spent to report four
configurations out of scope. Amending the rule (§7.1's third) still has the defect the memo named — a
value chosen after seeing 0.47–1.57 is computed from the cells it judges (AGENTS rule 19) — and an
amendment is defensible only if it changes the bar's unit or purpose and is re-derived on data it does
not judge. Re-centring the clock (§7.1's second) is the only one of the three still open, and these cells do
not validate it: it needs a new pre-registration, its own allocation and a world/clock arm under
§D14, carrying the 3.0 bar and the construct unchanged. **That arm is now set up and frozen, not
run:** `docs/STAGE-B-WORLD-CLOCK-ARM.md` and `docs/stage_b_world_clock_arm.json` vary the late
entities' arrival cycle by one fixed offset per design seed and hold every other variable constant,
because the baseline arrival is a deterministic `0.25 × horizon` and a level shift cannot move the
spread. It allocates no Stage B seed, runs no cell as part of this record, and does not validate
re-centring in advance. **What the 24 cells establish is that
Option A lost — not that Option B wins.** They remove the seeds explanation; they do not show that
the compression originates in the world or clock choices, which is the arm's own question, and the
six seeds were drawn from the same world family at the same horizons. That choice is the owner's,
and this record authorises none of the three. **§8 is restated to match:** it stays the instrument for
Option A and is marked held, not withdrawn, so no clause of this record now presents signing as its
next step.

## 8. Signature

**Held, not withdrawn — and it is the instrument for one option only.** This clause signs the block
**as drafted**: the 720 seeds, the frozen predictor, endpoint, eligibility rule and analysis, unchanged.
§7.2 records that this option's premise is gone, so signing is not this record's next step and this
record does not present it as one: a signature now spends the block to report four configurations out
of scope, and it says nothing about Option B. The clause stays here, unsigned, because the decision is
the owner's and signing is still the only way to take that route — but it may be taken only as a
**dated decision recorded in this record that supersedes §7.2**, never as an unremarked continuation
of the draft. Neither of the other two routes is signed here: a re-centred clock is a new
pre-registration with its own allocation under §D14 (§6, §7.2), and an amended criterion is a dated
amendment re-derived on data it does not judge (AGENTS rule 19). Signing below authorises §5 and
nothing wider, including nothing about Option B.

I allocate the 720 pre-assigned seeds `700000001`–`700000720` to the Stage B **0.16.1** block, 180
per configuration, at the restated cost in §2 and under the reliability assumption in §3, with the
four spares `700000721`–`700000724` undrawn and substitution closed. I have read §1: this is a second
use of seeds the 2026-11-04 block spent, on a different engine, and it is not a replication of that
block.

**Signed:** ______________________________  **Date:** ________________

**Repository owner**

---

## Appendix — provenance of every number restated here

| claim | artifact |
| --- | --- |
| block shape, pre-assignment, spares, substitution | `docs/stage_b_protocol.json` → `seeds` |
| 0.9.0 allocation and its date | `docs/stage_b_allocation.json` |
| 720 cells, 587 scored, `NOT SUPPORTED` | `docs/stage_b_runner.json`; `docs/stage_b_results.md` |
| 720 remain spent; repeat not authorised | `docs/DECISION-STAGE-B-SEQUENCE.md` §D14 |
| later engine is a different instrument | `docs/DECISION-STAGE-B-SEQUENCE.md` §D15 |
| horizons, 373,320 cycles, 2.5925× | `docs/stage_b_protocol.json` → `clock`, `cost` |
| 366,120 cycles, 0.286542 s/cycle, 29.14 h (**0.9.x**, historical) | `docs/stage_b_cost_estimate.json` |
| 0.9.x rate ranges and non-proportionality | `docs/stage_b_rate_check.json` |
| 0.16.0 rate, 6.49 / 6.62 h, engine stamp | `docs/stage_b_cost_estimate_0.16.0.json` |
| 0.16.0 per-configuration rates, non-proportionality | `docs/stage_b_rate_check_0.16.0.json` |
| reliability 0.50, ladder, conjunction rows | `docs/stage_b_protocol.json` → `sample_size` |
| 0.16.0 onset SD, IQR, range, distinct values, reachability | `docs/stage_b_resolution_preflight.json` |
| the two design bands, band-2 seeds and the pooled/split spread | `docs/stage_b_resolution_preflight.json` → `design_block.design_bands`, `by_band_comparison`; `benchmarks/stage_b_stream_withholding.py` → `DESIGN_BAND_2` |
| the 3.0-cycle bar and its 0.9.x calibration | `docs/di_transition_construct.json` → `stage_b_measurement_criteria` |
| the rule as the protocol states it | `docs/stage_b_protocol.json` → `eligibility.resolution_rule` |
| 0.9.0 realised onset SD by configuration | `docs/stage_b_runner.json` → `cells` |
| frozen hypothesis, endpoint, eligibility | `docs/STAGE-B-PROTOCOL.md` §§1–4 |
| build identity | `docs/stage_b_protocol.json` → `engine_version`, `engine_commit`, `engine_sha256`; `docs/engine_pin.json` → `version`, `head_at_pin` |
| the header's re-pin from 0.16.0 to 0.16.1 (2026-12-10) | `docs/engine_pin.json`; `383ac35`, the only commit touching `organica/` after the 0.16.0 build `3e2412f` |
